#!/usr/bin/env python3
from typing import List, Dict, Optional, Mapping, Union
import oci
import pytz
from tqdm import tqdm

from utils.config_loader import ConfigLoader
from core.logger import get_logger
from core.reporter import Reporter   # <-- HERENCIA

logger = get_logger(__name__)
LOCAL_TZ = pytz.timezone("America/Mexico_City")


class DbBackupReporter(Reporter):
    def __init__(self, config: Optional[Mapping[str, str]] = None) -> None:
        super().__init__()  # inicializa self.stats desde Reporter

        # Configuración OCI
        self.config = config or oci.config.from_file()
        self.db_client = oci.database.DatabaseClient(self.config)
        self.identity_client = oci.identity.IdentityClient(self.config)
        self.compartment_cache: Dict[str, str] = {}

    def headers(self) -> List[str]:
        """Columnas del Excel para DB Backups."""
        return [
            "compartment_name",
            "dbsystem_name",
            "database_name",
            "backup_name",
            "backup_state",
            "backup_type",
            "backup_time_created",
            "backup_time_end",
            "duration"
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

    def fetch(self, scope: str, target: str) -> List[Dict[str, str]]:
        """Obtiene los backups según el scope y target."""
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
            logger.info(f"➡ Procesando DB System {idx}/{total} (ID={dbsystem_id})...")
            rows.extend(self._process_dbsystem(dbsystem_id))

        return rows

    def _process_dbsystem(self, dbsystem_id: str) -> List[Dict[str, str]]:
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

            db_homes = self.db_client.list_db_homes(
                compartment_id=compartment_id, db_system_id=dbsystem_id
            ).data or []

            if not db_homes:
                self.stats["warnings"] += 1
                logger.warning(f"DB System '{dbsystem_name}' no tiene DB Homes.")
                rows.append({
                    "compartment_name": compartment_name,
                    "dbsystem_name": dbsystem_name,
                    "database_name": "",
                    "backup_name": "",
                    "backup_state": "NO_DB_HOME",
                    "backup_type": "",
                    "backup_time_created": "",
                    "backup_time_end": "",
                    "duration": "",
                })
                return rows

            databases_found = False
            for db_home in db_homes:
                databases = self.db_client.list_databases(
                    compartment_id=compartment_id, db_home_id=db_home.id
                ).data or []
                for db in databases:
                    databases_found = True
                    db_name = db.db_name or ""
                    db_id = db.id
                    backups = self.db_client.list_backups(database_id=db_id).data or []
                    if backups:
                        backups.sort(key=lambda x: x.time_started, reverse=True)
                        latest = backups[0]
                        self.stats["success"] += 1

                        time_created_utc = latest.time_started.strftime("%Y-%m-%d %H:%M:%S UTC") if latest.time_started else ""
                        time_end_utc = latest.time_ended.strftime("%Y-%m-%d %H:%M:%S UTC") if latest.time_ended else ""
                        duration = latest.time_ended - latest.time_started

                        logger.info(f"Backup encontrado para DB '{db_name}' en DB System '{dbsystem_name}'.")

                        rows.append({
                            "compartment_name": compartment_name,
                            "dbsystem_name": dbsystem_name,
                            "database_name": db_name,
                            "backup_name": latest.display_name or "",
                            "backup_state": latest.lifecycle_state or "",
                            "backup_type": latest.type or "",
                            "backup_time_created": time_created_utc,
                            "backup_time_end": time_end_utc,
                            "duration": duration,
                        })
                    else:
                        self.stats["warnings"] += 1
                        logger.warning(f"DB '{db_name}' en DB System '{dbsystem_name}' no tiene backups.")
                        rows.append({
                            "compartment_name": compartment_name,
                            "dbsystem_name": dbsystem_name,
                            "database_name": db_name,
                            "backup_name": "",
                            "backup_state": "NO_BACKUP",
                            "backup_type": "",
                            "backup_time_created": "",
                            "backup_time_end": "",
                            "duration": "",
                        })
            if not databases_found:
                self.stats["warnings"] += 1
                logger.warning(f"DB System '{dbsystem_name}' no tiene bases de datos.")
                rows.append({
                    "compartment_name": compartment_name,
                    "dbsystem_name": dbsystem_name,
                    "database_name": "",
                    "backup_name": "",
                    "backup_state": "NO_DATABASE",
                    "backup_type": "",
                    "backup_time_created": "",
                    "backup_time_end": "",
                    "duration": "",

                })
        except Exception as e:
            logger.error(f"Error procesando DB System {dbsystem_id}: {e}")
            self.stats["errors"] += 1
            rows.append({
                "compartment_name": "ERROR",
                "dbsystem_name": "ERROR",
                "database_name": "",
                "backup_name": "",
                "backup_state": "DBSYSTEM_NOT_FOUND_OR_ACCESS_DENIED",
                "backup_type": "",
                "backup_time_created": "",
                "backup_time_end": "",
                "duration": "",

            })
        return rows

    def summary(self) -> str:
        return (
            f"\nResumen ejecución:\n"
            f"  Procesados:   {self.stats['processed']}\n"
            f"  Éxitos:       {self.stats['success']}\n"
            f"  Advertencias: {self.stats['warnings']}\n"
            f"  Errores:      {self.stats['errors']}\n"
        )
