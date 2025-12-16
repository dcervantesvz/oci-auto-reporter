#!/usr/bin/env python3
from typing import List, Dict, Optional, Mapping, Union
import oci
import pytz
from tqdm import tqdm
import typer

from utils.config_loader import ConfigLoader
from core.logger import get_logger
from core.reporter import Reporter

logger = get_logger(__name__)
db_system_app = typer.Typer(help="Reportes de DB Systems (información general)")

LOCAL_TZ = pytz.timezone("America/Mexico_City")


class DbSystemReporter(Reporter):
    def __init__(self, config: Optional[Mapping[str, str]] = None) -> None:
        super().__init__()  # Inicializa self.stats desde Reporter

        # Configuración OCI
        self.config = config or oci.config.from_file()
        self.db_client = oci.database.DatabaseClient(self.config)
        self.identity_client = oci.identity.IdentityClient(self.config)
        # Cliente de Red (VCN) para resolver IDs de Private IP (SCAN/VIP) y VNIC
        self.network_client = oci.core.VirtualNetworkClient(self.config)

        self.compartment_cache: Dict[str, str] = {}

    def headers(self) -> List[str]:
        """Columnas del Excel para DB Systems."""
        return [
            "compartment_name",
            "dbsystem_name",
            "database_name",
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
            "node_details",
            "scan_ips",
            "vip_ips",
            "region",
            "backup_policy",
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

    def fetch(self, scope: str, target: str) -> List[Dict[str, str]]:
        """
        Obtiene los DB Systems según el scope y target:
        - ids: usa resources.ini -> sección con lista de ocids de DB Systems
        - compartment: usa compartments.ini -> sección con lista de compartimentos y consulta sus DB Systems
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
        Obtiene los detalles de red (SCAN, VIP y nodos) realizando llamadas a la API de VCN.
        - Resuelve OCIDs de PrivateIP (SCAN/VIP) a direcciones IP.
        - Obtiene detalles de VNIC para las IPs privadas/públicas del host.
        """
        formatted_text_scan = ""
        formatted_text_vip = ""
        formatted_text_nodes = ""
        compartment_id = dbsystem.compartment_id

        # 1. OBTENER SCAN IPs
        # dbsystem.scan_ip_ids contiene OCIDs. Se llama a get_private_ip para resolver la IP y el nombre.
        scan_ip_details: List[str] = []
        for scan_ip_id in getattr(dbsystem, "scan_ip_ids", []):
            try:
                private_ip_data = self.network_client.get_private_ip(scan_ip_id).data
                scan_ip_details.append(f"{private_ip_data.ip_address} - {private_ip_data.display_name}")
            except oci.exceptions.ServiceError as e:
                logger.warning(f"Error obteniendo SCAN IP ({scan_ip_id}): {e.message}")
                scan_ip_details.append(f"Error: {scan_ip_id}")
        formatted_text_scan = ', '.join(scan_ip_details)

        # 2. OBTENER VIP IPs
        # dbsystem.vip_ids contiene OCIDs. Se llama a get_private_ip para resolver la IP y el nombre.
        vip_details: List[str] = []
        for vip_id in getattr(dbsystem, "vip_ids", []):
            try:
                private_ip_data = self.network_client.get_private_ip(vip_id).data
                vip_details.append(f"{private_ip_data.ip_address} - {private_ip_data.display_name}")
            except oci.exceptions.ServiceError as e:
                logger.warning(f"Error obteniendo VIP IP ({vip_id}): {e.message}")
                vip_details.append(f"Error: {vip_id}")
        formatted_text_vip = ', '.join(vip_details)

        # 3. OBTENER DETALLES DE NODOS
        # Se listan los nodos y se usa el vnic_id para obtener la IP privada/pública del host.
        node_details_list: List[str] = []
        try:
            nodes = self.db_client.list_db_nodes(
                compartment_id=compartment_id,
                db_system_id=dbsystem_id
            ).data or []

            for node in nodes:
                vnic_id = getattr(node, 'vnic_id', None)
                if not vnic_id:
                    continue
                try:
                    vnic = self.network_client.get_vnic(vnic_id).data
                    node_details_list.append(
                        f"{vnic.hostname_label or node.hostname} - "
                        f"{vnic.private_ip or node.ip_address} - "
                        f"{vnic.public_ip or 'N/A'} - "
                        f"{vnic.lifecycle_state}"
                    )
                except oci.exceptions.ServiceError as e:
                    logger.warning(f"Error obteniendo VNIC para nodo {node.hostname}: {e.message}")
                    node_details_list.append(f"{node.hostname} - Error al obtener VNIC")

            formatted_text_nodes = '\n'.join(node_details_list)

        except oci.exceptions.ServiceError as e:
            logger.error(f"Error al listar nodos para DB System {dbsystem_id}: {e.message}")
            formatted_text_nodes = "ERROR"

        return {
            "node_details": formatted_text_nodes,
            "scan_ips": formatted_text_scan,
            "vip_ips": formatted_text_vip
        }

    def _process_dbsystem(self, dbsystem_id: str) -> List[Dict[str, str]]:
        """
        Procesa un DB System:
        - Obtiene sus atributos y detalles de red.
        - Obtiene sus DB Homes y Databases para planchar información a nivel fila.
        - Actualiza contadores en self.stats.
        """
        rows: List[Dict[str, str]] = []
        self.stats["processed"] += 1
        try:
            resp = self.db_client.get_db_system(dbsystem_id)
            if not resp or not resp.data:
                raise RuntimeError("DB System no encontrado")
            dbsystem = resp.data
            dbsystem_name = dbsystem.display_name or ""
            compartment_id = dbsystem.compartment_id or ""
            compartment_name = self._get_compartment_name(compartment_id)

            logger.info(f"DB System '{dbsystem_name}' en compartimento '{compartment_name}' obtenido correctamente.")

            # Obtener los detalles de red resueltos (SCAN, VIP, Nodos)
            network_info = self._get_network_details(dbsystem_id, dbsystem)

            # DB Homes del DB System
            db_homes = self.db_client.list_db_homes(
                compartment_id=compartment_id, db_system_id=dbsystem_id
            ).data or []

            databases_found = False

            if not db_homes:
                self.stats["warnings"] += 1
                logger.warning(f"DB System '{dbsystem_name}' no tiene DB Homes.")
                rows.append(self._row_from_dbsystem(
                    dbsystem=dbsystem,
                    compartment_name=compartment_name,
                    database_name="",
                    network_info=network_info,
                    db=None, # Pasar None ya que no hay objeto Database
                ))
                return rows

            for db_home in db_homes:
                databases = self.db_client.list_databases(
                    compartment_id=compartment_id, db_home_id=db_home.id
                ).data or []
                if databases:
                    databases_found = True
                for db in databases:
                    db_name = db.db_name or ""
                    rows.append(self._row_from_dbsystem(
                        dbsystem=dbsystem,
                        compartment_name=compartment_name,
                        database_name=db_name,
                        network_info=network_info,
                        db=db, # Pasar el objeto Database para extraer detalles de almacenamiento
                    ))
                    self.stats["success"] += 1

            if not databases_found:
                self.stats["warnings"] += 1
                logger.warning(f"DB System '{dbsystem_name}' no tiene bases de datos.")
                rows.append(self._row_from_dbsystem(
                    dbsystem=dbsystem,
                    compartment_name=compartment_name,
                    database_name="",
                    network_info=network_info,
                    db=None, # Pasar None ya que no hay objeto Database
                ))

        except Exception as e:
            logger.error(f"Error procesando DB System {dbsystem_id}: {e}")
            self.stats["errors"] += 1
            # Fila de error para el DB System que falló
            rows.append({
                "compartment_name": "ERROR",
                "dbsystem_name": "ERROR",
                "database_name": "",
                "cluster_name": "",
                "database_edition": "",
                "license_model": "",
                "listener_port": "",
                "node_count": "",
                "db_version": "",
                "memory_size_in_gbs": "",
                "shape": "",
                "cpu_core_count": "",
                "data_storage_size_in_gbs": "",
                "hostname": "",
                "lifecycle_state": "DBSYSTEM_NOT_FOUND_OR_ACCESS_DENIED",
                "time_created": "",
                "node_details": "",
                "scan_ips": "",
                "vip_ips": "",
                "region": self.config.get("region", ""),
                "backup_policy": "",
                "scan_dns_name": "",
                "data_storage_percentage": ""
            })
        return rows

    def _row_from_dbsystem(
        self,
        dbsystem,
        compartment_name: str,
        database_name: str,
        network_info: Dict[str, str],
        db=None, # Objeto oci.database.models.Database
    ) -> Dict[str, str]:
        """
        Construye un dict con todos los campos relevantes de un DB System y Database.
        Utiliza 'network_info' para incluir detalles de red ya resueltos.
        """

        # Valores simples con casting a str y defaults
        def s(v) -> str:
            # Convierte None a "" y asegura que números (incluyendo 0) se convierten a str
            return "" if v is None else str(v)

        # Extracción de detalles de red ya resueltos
        node_details = network_info.get("node_details", "")
        scan_ips = network_info.get("scan_ips", "")
        vip_ips = network_info.get("vip_ips", "")

        # --- Extracción y priorización de campos de almacenamiento (DB vs DB System) ---

        # 1. Almacenamiento total (generalmente del DB System)
        total_data_storage = getattr(dbsystem, "data_storage_size_in_gbs", None)

        # 2. Almacenamiento disponible
        # Buscar primero el valor más preciso (Database), luego el del Host (DB System)
        db_available_storage = getattr(db, "available_data_storage_size_in_gbs", None) if db else None
        dbsystem_available_storage = getattr(dbsystem, "available_data_storage_size_in_gbs", None)


        return {
            "compartment_name": s(compartment_name),
            "dbsystem_name": s(getattr(dbsystem, "display_name", "") or ""),
            "database_name": s(database_name),
            "cluster_name": s(getattr(dbsystem, "cluster_name", "") or ""),
            "database_edition": s(getattr(dbsystem, "database_edition", "") or ""),
            "license_model": s(getattr(dbsystem, "license_model", "") or ""),
            "listener_port": s(getattr(dbsystem, "listener_port", "")),
            "node_count": s(getattr(dbsystem, "node_count", "") or ""),
            "db_version": s(getattr(dbsystem, "version", "") or ""),
            "memory_size_in_gbs": s(getattr(dbsystem, "memory_size_in_gbs", "")),
            "shape": s(getattr(dbsystem, "shape", "") or ""),
            "cpu_core_count": s(getattr(dbsystem, "cpu_core_count", "")),

            # Campo: Almacenamiento total (Total storage size)
            "data_storage_size_in_gbs": s(total_data_storage),

            "hostname": s(getattr(dbsystem, "hostname", "")),
            "lifecycle_state": s(getattr(dbsystem, "lifecycle_state", "") or ""),
            "time_created": s(getattr(dbsystem, "time_created", "")) if getattr(dbsystem, "time_created", None) else "",

            # Campos de red
            "node_details": s(node_details),
            "scan_ips": s(scan_ips),
            "vip_ips": s(vip_ips),

            "region": s(self.config.get("region", "")),
            "backup_policy": s(self._backup_policy_hint(dbsystem)),
            "scan_dns_name": s(getattr(dbsystem, "scan_dns_name", "")),
            "data_storage_percentage": s(getattr(dbsystem, "data_storage_percentage", "")),


        }

    def _backup_policy_hint(self, dbsystem) -> str:
        """
        Indicador simple sobre políticas de backup, basado en 'is_local_backup_enabled'.
        """
        try:
            auto_backup = getattr(dbsystem, "is_local_backup_enabled", None)
            if auto_backup is True:
                return "ENABLED"
            if auto_backup is False:
                return "DISABLED"
        except Exception:
            pass
        return "UNKNOWN"

    def summary(self) -> str:
        return (
            f"\nResumen ejecución:\n"
            f"  Procesados:   {self.stats['processed']}\n"
            f"  Éxitos:       {self.stats['success']}\n"
            f"  Advertencias: {self.stats['warnings']}\n"
            f"  Errores:      {self.stats['errors']}\n"
        )