#!/usr/bin/env python3
from typing import List, Dict, Optional, Mapping
import oci
from tqdm import tqdm

from core.logger import get_logger
from core.reporter import Reporter

logger = get_logger(__name__)


class CompartmentReporter(Reporter):
    def __init__(self, config: Optional[Mapping[str, str]] = None) -> None:
        super().__init__()  # inicializa self.stats

        # ------------------ CONFIGURACIÓN OCI ------------------
        self.config = config or oci.config.from_file()
        self.identity_client = oci.identity.IdentityClient(self.config)
        self.compartment_cache: Dict[str, str] = {}

    # ------------------ DEFINICIÓN DE COLUMNAS ------------------
    def headers(self) -> List[str]:
        return [
            "compartment_name",
            "compartment_id",
            "parent_compartment_name",
            "parent_compartment_id",
            "lifecycle_state",
            "description",
        ]

    # ------------------ FUNCIONES AUXILIARES ------------------
    def _get_compartment_name(self, comp_id: str) -> str:
        if not comp_id:
            return "ROOT"
        if comp_id in self.compartment_cache:
            return self.compartment_cache[comp_id]
        try:
            resp = self.identity_client.get_compartment(comp_id)
            name = resp.data.name if resp and resp.data else "UNKNOWN"
        except Exception:
            name = "UNKNOWN"
        self.compartment_cache[comp_id] = name
        return name

    # ------------------ FUNCIÓN PARA REPORTEAR ------------------
    def fetch(self, scope: str = "", target: str = "") -> List[Dict[str, str]]:
        tenancy_id = self.config["tenancy"]
        rows: List[Dict[str, str]] = []

        logger.info("🔎 Obteniendo todos los compartments y subcompartments...")
        compartments = oci.pagination.list_call_get_all_results(
            self.identity_client.list_compartments,
            tenancy_id,
            compartment_id_in_subtree=True,
            access_level="ACCESSIBLE"
        ).data or []

        for comp in tqdm(compartments, desc="Procesando compartments", unit="comp"):
            self.stats["processed"] += 1
            try:
                parent_name = self._get_compartment_name(comp.compartment_id)
                rows.append({
                    "compartment_name": comp.name or "",
                    "compartment_id": comp.id,
                    "parent_compartment_name": parent_name,
                    "parent_compartment_id": comp.compartment_id or "ROOT",
                    "lifecycle_state": comp.lifecycle_state or "",
                    "description": comp.description or "",
                })
                self.stats["success"] += 1
            except Exception as e:
                logger.error(f"❌ Error procesando compartment {comp.id}: {e}")
                self.stats["errors"] += 1
                rows.append({
                    "compartment_name": "ERROR",
                    "compartment_id": comp.id,
                    "parent_compartment_name": "ERROR",
                    "parent_compartment_id": comp.compartment_id or "",
                    "lifecycle_state": "ERROR",
                    "description": str(e),
                })
        return rows

    # ------------------ RESUMEN ------------------
    def summary(self) -> str:
        return (
            f"\nResumen ejecución Compartments:\n"
            f"  Procesados:   {self.stats['processed']}\n"
            f"  Éxitos:       {self.stats['success']}\n"
            f"  Advertencias: {self.stats['warnings']}\n"
            f"  Errores:      {self.stats['errors']}\n"
        )
