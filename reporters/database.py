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


class DatabaseReporter(Reporter):
    def __init__(self, config: Optional[Mapping[str, str]] = None) -> None:
        super().__init__()
        self.config = config or oci.config.from_file()
        self.db_client = oci.database.DatabaseClient(self.config)
        self.identity_client = oci.identity.IdentityClient(self.config)
        self.compartment_cache: Dict[str, str] = {}

    def headers(self) -> List[str]:
        return [
            "compartment_name",
            "db_system_name",
            "db_home_name",
            "database_name",
            "db_unique_name",
            "oracle_sid_prefix",
            "is_cdb",
            "character_set",
            "ncharacter_set",
            "connection_string_easy",
            "connection_string_long",
            "automatic_backup_enabled",
            "backup_destination",
            "backup_retention_period_days",
            "auto_full_backup_day",
            "last_completed_backup",
            "last_failed_backup",
            "lifecycle_state",
            "time_created",
            "region",
        ]

    def _get_compartment_name(self, comp_id: str) -> str:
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
        if oci_datetime:
            try:
                return oci_datetime.astimezone(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                return str(oci_datetime)
        return ""

    def fetch(self, scope: str, target: str) -> List[Dict[str, str]]:
        loader = ConfigLoader()
        dbsystem_ids: List[str] = []

        if scope == "ids":
            raw_ids: Union[str, List[str]] = loader.list_resources(target)["ids"]
            dbsystem_ids = raw_ids if isinstance(raw_ids, list) else [raw_ids]
        elif scope == "compartment":
            comp_ids = loader.list_compartments(target)["ids"]
            for comp_id in comp_ids:
                dbsystems = self.db_client.list_db_systems(compartment_id=comp_id).data or []
                dbsystem_ids.extend([dbs.id for dbs in dbsystems])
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
                dbsystem_ids.extend([dbs.id for dbs in dbsystems])
        else:
            raise ValueError(f"Scope desconocido: {scope}")

        rows: List[Dict[str, str]] = []
        for dbs_id in tqdm(dbsystem_ids, desc="Procesando DB Systems", unit="dbsystem"):
            try:
                dbs_object = self.db_client.get_db_system(dbs_id).data
                comp_id = dbs_object.compartment_id
                db_homes = self.db_client.list_db_homes(db_system_id=dbs_id, compartment_id=comp_id).data or []
                for db_home in db_homes:
                    databases = self.db_client.list_databases(db_home_id=db_home.id, compartment_id=comp_id).data or []
                    for db in databases:
                        rows.extend(self._process_database(db, db_home, dbs_object))
            except Exception as e:
                logger.error(f"Error procesando DB System {dbs_id}: {e}")
                self.stats["errors"] += 1
        return rows

    def _process_database(self, database: Any, db_home: Any, db_system: Any) -> List[Dict[str, str]]:
        rows: List[Dict[str, str]] = []
        self.stats["processed"] += 1
        try:
            compartment_name = self._get_compartment_name(database.compartment_id)
            db_home_name = db_home.display_name
            db_system_name = db_system.display_name

            rows.append(self._row_from_database(database, compartment_name, db_home_name, db_system_name))
            self.stats["success"] += 1
        except Exception as e:
            logger.error(f"Error procesando Database {getattr(database, 'id', '')}: {e}")
            self.stats["errors"] += 1
            rows.append(self._error_row(str(getattr(database, "id", "")), str(e)))
        return rows

    def _row_from_database(
        self,
        database: Any,
        compartment_name: str,
        db_home_name: str,
        db_system_name: str,
    ) -> Dict[str, str]:
        def s(v) -> str: return "" if v is None else str(v)

        # --- BACKUP CONFIG ---
        backup_cfg = getattr(database, "db_backup_config", None)
        auto_backup = s(getattr(backup_cfg, "auto_backup_enabled", ""))
        retention = s(getattr(backup_cfg, "recovery_window_in_days", ""))
        auto_day = s(getattr(backup_cfg, "auto_full_backup_day", ""))
        dest = ""
        dest_details = getattr(backup_cfg, "backup_destination_details", [])
        if dest_details:
            dest = s(getattr(dest_details[0], "type", ""))

        # --- CONNECTION STRINGS ---
        conn_obj = getattr(database, "connection_strings", None)
        easy_str, long_str = "", ""
        if conn_obj:
            all_conns = getattr(conn_obj, "all_connection_strings", {}) or {}
            easy_str = s(all_conns.get("cdbDefault", "")) or s(getattr(conn_obj, "cdb_default", ""))
            long_str = s(all_conns.get("cdbIpDefault", "")) or s(getattr(conn_obj, "cdb_ip_default", ""))

        # --- FILA FINAL ---
        return {
            "compartment_name": s(compartment_name),
            "db_system_name": s(db_system_name),
            "db_home_name": s(db_home_name),
            "database_name": s(getattr(database, "db_name", "")),
            "db_unique_name": s(getattr(database, "db_unique_name", "")),
            "oracle_sid_prefix": s(getattr(database, "sid_prefix", "")),
            "is_cdb": s(getattr(database, "is_cdb", "")),
            "character_set": s(getattr(database, "character_set", "")),
            "ncharacter_set": s(getattr(database, "ncharacter_set", "")),
            "connection_string_easy": easy_str,
            "connection_string_long": long_str,
            "automatic_backup_enabled": auto_backup,
            "backup_destination": dest,
            "backup_retention_period_days": retention,
            "auto_full_backup_day": auto_day,
            "last_completed_backup": self._format_datetime(getattr(database, "last_backup_timestamp", None)),
            "last_failed_backup": self._format_datetime(getattr(database, "last_failed_backup_timestamp", None)),
            "lifecycle_state": s(getattr(database, "lifecycle_state", "")),
            "time_created": self._format_datetime(getattr(database, "time_created", None)),
            "region": s(self.config.get("region", "")),
        }


    def _error_row(self, database_id: str, msg: str) -> Dict[str, str]:
        return {h: "ERROR" if h in ["compartment_name", "db_system_name", "db_home_name", "database_name"] else "" for h in self.headers()}

    def summary(self) -> str:
        return (
            f"\nResumen ejecución:\n"
            f"  Procesados:   {self.stats['processed']}\n"
            f"  Éxitos:       {self.stats['success']}\n"
            f"  Advertencias: {self.stats['warnings']}\n"
            f"  Errores:      {self.stats['errors']}\n"
        )
