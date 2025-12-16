#!/usr/bin/env python3
from typing import List, Dict, Optional, Mapping, Union, Any
import oci
import pytz
from tqdm import tqdm

from utils.config_loader import ConfigLoader
from core.logger import get_logger
from core.reporter import Reporter

logger = get_logger(__name__)
LOCAL_TZ = pytz.timezone("America/Mexico_City")


class DbSystemReporter(Reporter):
    def __init__(self, config: Optional[Mapping[str, str]] = None) -> None:
        super().__init__()

        # Configuración OCI
        self.config = config or oci.config.from_file()
        self.db_client = oci.database.DatabaseClient(self.config)
        self.identity_client = oci.identity.IdentityClient(self.config)
        self.network_client = oci.core.VirtualNetworkClient(self.config)

        self.compartment_cache: Dict[str, str] = {}

    def headers(self) -> List[str]:
        """Columnas del Excel para DB Systems enriquecidas con detalles de Database."""
        return [
            # Contexto
            "compartment_name",
            "region",

            # Identidad de DB System y DB Home/Database
            "dbsystem_name",
            "db_home_name",
            "database_name",
            "db_unique_name",
            "oracle_sid_prefix",

            # Database specifics
            "is_cdb",
            "character_set",
            "ncharacter_set",

            # Connection strings (database)
            "connection_string_easy",
            "connection_string_long",

            # Backup config (database)
            "automatic_backup_enabled",
            "backup_destination",
            "backup_retention_period_days",
            "auto_full_backup_day",
            "last_completed_backup",
            "last_failed_backup",

            # DB System details
            "cluster_name",
            "database_edition",
            "license_model",
            "listener_port",
            "node_count",
            "db_version",
            "memory_size_in_gbs",
            "shape",
            "cpu_core_count",
            "data_storage_size_in_gbs",
            "hostname",
            "lifecycle_state",
            "time_created",

            # Network (resuelto vía VCN)
            "node_details",
            "scan_ips",
            "vip_ips",

            # Extras de DB System
            "scan_dns_name",
            "data_storage_percentage",
        ]
    def _get_compartment_name(self, comp_id: str) -> str:
        """Cachea y devuelve el nombre del compartimento por su OCID."""
        if comp_id in self.compartment_cache:
            return self.compartment_cache[comp_id]
        try:
            resp = self.identity_client.get_compartment(comp_id)
            name = resp.data.name if resp and resp.data else "UNKNOWN"
        except Exception:
            name = "UNKNOWN"
        self.compartment_cache[comp_id] = name
        return name

    def _format_datetime(self, oci_datetime: Any) -> str:
        """Convierte datetime de OCI a string local; si falla, devuelve str crudo."""
        if oci_datetime:
            try:
                return oci_datetime.astimezone(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                return str(oci_datetime)
        return ""

    def fetch(self, scope: str, target: str) -> List[Dict[str, str]]:
        """
        Obtiene los DB Systems según el scope y target:
        - ids: usa resources.ini -> sección con lista de ocids de DB Systems
        - compartment: usa compartments.ini -> lista de compartimentos y consulta sus DB Systems
        - tenancy: recorre todos los compartimentos accesibles de la tenancy y consulta sus DB Systems
        """
        loader = ConfigLoader()
        rows: List[Dict[str, str]] = []
        ids: List[str] = []

        if scope == "ids":
            raw_ids: Union[str, List[str]] = loader.list_resources(target)["ids"]
            ids = raw_ids if isinstance(raw_ids, list) else [raw_ids]
        elif scope == "compartment":
            comp_ids = loader.list_compartments(target)["ids"]
            for comp_id in comp_ids:
                dbsystems = self.db_client.list_db_systems(compartment_id=comp_id).data or []
                ids.extend([dbs.id for dbs in dbsystems])
        elif scope == "tenancy":
            tenancy_id = self.config["tenancy"]
            compartments = oci.pagination.list_call_get_all_results(
                self.identity_client.list_compartments,
                tenancy_id,
                compartment_id_in_subtree=True,
                access_level="ACCESSIBLE",
            ).data or []
            for comp in compartments:
                dbsystems = self.db_client.list_db_systems(compartment_id=comp.id).data or []
                ids.extend([dbs.id for dbs in dbsystems])
        else:
            raise ValueError(f"Scope desconocido: {scope}")

        total = len(ids)
        logger.info(f"Se encontraron {total} DB Systems para procesar.")

        for idx, dbsystem_id in enumerate(tqdm(ids, desc="Procesando DB Systems", unit="dbsystem"), start=1):
            logger.info(f"Procesando DB System {idx}/{total} (ID={dbsystem_id})...")
            rows.extend(self._process_dbsystem(dbsystem_id))

        return rows

    def _get_network_details(self, dbsystem_id: str, dbsystem) -> Dict[str, str]:
        """
        Obtiene detalles de red (SCAN/VIP y nodos) via VirtualNetworkClient.
        - Resuelve OCIDs de PrivateIP (SCAN/VIP) a direcciones y nombres.
        - Obtiene detalles de VNIC para IPs privadas/públicas por nodo.
        """
        formatted_text_scan = ""
        formatted_text_vip = ""
        formatted_text_nodes = ""
        compartment_id = dbsystem.compartment_id

        # SCAN IPs
        scan_ip_details: List[str] = []
        for scan_ip_id in getattr(dbsystem, "scan_ip_ids", []) or []:
            try:
                private_ip_data = self.network_client.get_private_ip(scan_ip_id).data
                scan_ip_details.append(f"{private_ip_data.ip_address} - {private_ip_data.display_name}")
            except oci.exceptions.ServiceError as e:
                logger.warning(f"Error obteniendo SCAN IP ({scan_ip_id}): {e.message}")
                scan_ip_details.append(f"Error: {scan_ip_id}")
        formatted_text_scan = ", ".join(scan_ip_details)

        # VIP IPs
        vip_details: List[str] = []
        for vip_id in getattr(dbsystem, "vip_ids", []) or []:
            try:
                private_ip_data = self.network_client.get_private_ip(vip_id).data
                vip_details.append(f"{private_ip_data.ip_address} - {private_ip_data.display_name}")
            except oci.exceptions.ServiceError as e:
                logger.warning(f"Error obteniendo VIP IP ({vip_id}): {e.message}")
                vip_details.append(f"Error: {vip_id}")
        formatted_text_vip = ", ".join(vip_details)

        # Nodos (VNIC -> hostname, private/public IP, lifecycle)
        node_details_list: List[str] = []
        try:
            nodes = self.db_client.list_db_nodes(
                compartment_id=compartment_id,
                db_system_id=dbsystem_id
            ).data or []

            for node in nodes:
                vnic_id = getattr(node, "vnic_id", None)
                if not vnic_id:
                    continue
                try:
                    vnic = self.network_client.get_vnic(vnic_id).data
                    node_details_list.append(
                        f"{(vnic.hostname_label or node.hostname) or ''} - "
                        f"{(vnic.private_ip or node.ip_address) or ''} - "
                        f"{(vnic.public_ip or 'N/A')} - "
                        f"{vnic.lifecycle_state}"
                    )
                except oci.exceptions.ServiceError as e:
                    logger.warning(f"Error obteniendo VNIC para nodo {getattr(node, 'hostname', '')}: {e.message}")
                    node_details_list.append(f"{getattr(node, 'hostname', '')} - Error al obtener VNIC")

            formatted_text_nodes = "\n".join(node_details_list)

        except oci.exceptions.ServiceError as e:
            logger.error(f"Error al listar nodos para DB System {dbsystem_id}: {e.message}")
            formatted_text_nodes = "ERROR"

        return {
            "node_details": formatted_text_nodes,
            "scan_ips": formatted_text_scan,
            "vip_ips": formatted_text_vip,
        }
    def _process_dbsystem(self, dbsystem_id: str) -> List[Dict[str, str]]:
        """Procesa un DB System y sus Databases para generar filas completas."""
        rows: List[Dict[str, str]] = []
        self.stats["processed"] += 1
        try:
            resp = self.db_client.get_db_system(dbsystem_id)
            if not resp or not resp.data:
                raise RuntimeError("DB System no encontrado")
            dbsystem = resp.data
            compartment_id = dbsystem.compartment_id or ""
            compartment_name = self._get_compartment_name(compartment_id)

            # Resolver detalles de red
            network_info = self._get_network_details(dbsystem_id, dbsystem)

            # DB Homes
            db_homes = self.db_client.list_db_homes(
                compartment_id=compartment_id, db_system_id=dbsystem_id
            ).data or []

            if not db_homes:
                self.stats["warnings"] += 1
                logger.warning(f"DB System '{dbsystem.display_name}' no tiene DB Homes.")
                rows.append(self._row_from_dbsystem(dbsystem, compartment_name, None, None, network_info))
                return rows

            for db_home in db_homes:
                databases = self.db_client.list_databases(
                    compartment_id=compartment_id, db_home_id=db_home.id
                ).data or []
                if not databases:
                    self.stats["warnings"] += 1
                    rows.append(self._row_from_dbsystem(dbsystem, compartment_name, db_home, None, network_info))
                for db in databases:
                    rows.append(self._row_from_dbsystem(dbsystem, compartment_name, db_home, db, network_info))
                    self.stats["success"] += 1

        except Exception as e:
            logger.error(f"Error procesando DB System {dbsystem_id}: {e}")
            self.stats["errors"] += 1
            rows.append({h: "ERROR" if h in ["compartment_name", "dbsystem_name"] else "" for h in self.headers()})
        return rows

    def _row_from_dbsystem(
        self,
        dbsystem,
        compartment_name: str,
        db_home: Any = None,
        db: Any = None,
        network_info: Dict[str, str] = {},
    ) -> Dict[str, str]:
        """Planchado de campos combinando DB System + Database + detalles de red."""
        def s(v) -> str: return "" if v is None else str(v)

        # Campos de Database/Home
        db_home_name = s(getattr(db_home, "display_name", "")) if db_home else ""
        db_name = s(getattr(db, "db_name", "")) if db else ""
        db_unique_name = s(getattr(db, "db_unique_name", "")) if db else ""
        sid_prefix = s(getattr(db, "sid_prefix", "")) if db else ""
        is_cdb = s(getattr(db, "is_cdb", "")) if db else ""
        character_set = s(getattr(db, "character_set", "")) if db else ""
        ncharacter_set = s(getattr(db, "ncharacter_set", "")) if db else ""

        # Connection strings
        easy_str, long_str = "", ""
        if db:
            conn_obj = getattr(db, "connection_strings", None)
            if conn_obj:
                all_conns = getattr(conn_obj, "all_connection_strings", {}) or {}
                easy_str = s(all_conns.get("cdbDefault", "")) or s(getattr(conn_obj, "cdb_default", ""))
                long_str = s(all_conns.get("cdbIpDefault", "")) or s(getattr(conn_obj, "cdb_ip_default", ""))

        # Backup config (database)
        auto_backup, dest, retention, auto_day = "", "", "", ""
        last_completed = ""
        last_failed = ""
        if db:
            backup_cfg = getattr(db, "db_backup_config", None)
            if backup_cfg:
                auto_backup = s(getattr(backup_cfg, "auto_backup_enabled", ""))
                retention = s(getattr(backup_cfg, "recovery_window_in_days", ""))
                auto_day = s(getattr(backup_cfg, "auto_full_backup_day", ""))
                dest_details = getattr(backup_cfg, "backup_destination_details", []) or []
                if dest_details:
                    dest = s(getattr(dest_details[0], "type", ""))
            last_completed = self._format_datetime(getattr(db, "last_backup_timestamp", None))
            last_failed = self._format_datetime(getattr(db, "last_failed_backup_timestamp", None))

        # Network info
        node_details = s(network_info.get("node_details", ""))
        scan_ips = s(network_info.get("scan_ips", ""))
        vip_ips = s(network_info.get("vip_ips", ""))

        # DB System info
        return {
            "compartment_name": s(compartment_name),
            "region": s(self.config.get("region", "")),

            "dbsystem_name": s(getattr(dbsystem, "display_name", "")),
            "db_home_name": db_home_name,
            "database_name": db_name,
            "db_unique_name": db_unique_name,
            "oracle_sid_prefix": sid_prefix,

            "is_cdb": is_cdb,
            "character_set": character_set,
            "ncharacter_set": ncharacter_set,

            "connection_string_easy": easy_str,
            "connection_string_long": long_str,

            "automatic_backup_enabled": auto_backup,
            "backup_destination": dest,
            "backup_retention_period_days": retention,
            "auto_full_backup_day": auto_day,
            "last_completed_backup": last_completed,
            "last_failed_backup": last_failed,

            "cluster_name": s(getattr(dbsystem, "cluster_name", "")),
            "database_edition": s(getattr(dbsystem, "database_edition", "")),
            "license_model": s(getattr(dbsystem, "license_model", "")),
            "listener_port": s(getattr(dbsystem, "listener_port", "")),
            "node_count": s(getattr(dbsystem, "node_count", "")),
            "db_version": s(getattr(dbsystem, "version", "")),
            "memory_size_in_gbs": s(getattr(dbsystem, "memory_size_in_gbs", "")),
            "shape": s(getattr(dbsystem, "shape", "")),
            "cpu_core_count": s(getattr(dbsystem, "cpu_core_count", "")),
            "data_storage_size_in_gbs": s(getattr(dbsystem, "data_storage_size_in_gbs", "")),
            "hostname": s(getattr(dbsystem, "hostname", "")),
            "lifecycle_state": s(getattr(dbsystem, "lifecycle_state", "")),
            "time_created": s(getattr(dbsystem, "time_created", "")),

            "node_details": node_details,
            "scan_ips": scan_ips,
            "vip_ips": vip_ips,

            "scan_dns_name": s(getattr(dbsystem, "scan_dns_name", "")),
            "data_storage_percentage": s(getattr(dbsystem, "data_storage_percentage", "")),
        }

    def summary(self) -> str:
        return (
            f"\nResumen ejecución:\n"
            f"  Procesados:   {self.stats['processed']}\n"
            f"  Éxitos:       {self.stats['success']}\n"
            f"  Advertencias: {self.stats['warnings']}\n"
            f"  Errores:      {self.stats['errors']}\n"
        )
