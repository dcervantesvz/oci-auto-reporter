#!/usr/bin/env python3
from typing import List, Dict, Optional, Mapping, Union
import oci
from tqdm import tqdm

from utils.config_loader import ConfigLoader
from core.logger import get_logger
from core.reporter import Reporter

logger = get_logger(__name__)


class InstanceStorageReporter(Reporter):
    def __init__(self, config: Optional[Mapping[str, str]] = None) -> None:
        super().__init__()
        self.config = config or oci.config.from_file()
        self.compute_client = oci.core.ComputeClient(self.config)
        self.block_client = oci.core.BlockstorageClient(self.config)
        self.identity_client = oci.identity.IdentityClient(self.config)
        self.compartment_cache: Dict[str, str] = {}

    def headers(self) -> List[str]:
        return [
            "instance_name",
            "compartment_name",
            "shape",
            "lifecycle_state",
            "time_created",
            "volume_name",
            "volume_type",
            "volume_size_gb",
            "volume_state",
            "vpus_per_gb",
            "attachment_type",
            "is_read_only",
            "is_boot_volume_as_block",
            "backup_policy_name",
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

    def _get_backup_policy_name(self, volume_id: str) -> str:
        try:
            policies = self.block_client.get_volume_backup_policy_asset_assignment(asset_id=volume_id).data
            if policies:
                policy_id = policies[0].policy_id
                policy_resp = self.block_client.get_volume_backup_policy(policy_id)
                return policy_resp.data.display_name
        except Exception as e:
            logger.debug(f"Error obteniendo política de backup para volumen {volume_id}: {e}")
        return "N/A"

    def fetch(self, scope: str, target: str) -> List[Dict[str, str]]:
        loader = ConfigLoader()
        rows: List[Dict[str, str]] = []
        instance_ids: List[str] = []

        if scope == "ids":
            raw_ids: Union[str, List[str]] = loader.list_resources(target)["ids"]
            instance_ids = raw_ids if isinstance(raw_ids, list) else [raw_ids]
        elif scope == "compartment":
            comp_ids = loader.list_compartments(target)["ids"]
            for comp_id in comp_ids:
                instances = self.compute_client.list_instances(compartment_id=comp_id).data or []
                instance_ids.extend([inst.id for inst in instances])
        elif scope == "tenancy":
            tenancy_id = self.config["tenancy"]
            compartments = oci.pagination.list_call_get_all_results(
                self.identity_client.list_compartments,
                tenancy_id,
                compartment_id_in_subtree=True,
                access_level="ACCESSIBLE",
            ).data or []
            for comp in compartments:
                instances = self.compute_client.list_instances(compartment_id=comp.id).data or []
                instance_ids.extend([inst.id for inst in instances])
        else:
            raise ValueError(f"Scope desconocido: {scope}")

        for inst_id in tqdm(instance_ids, desc="Procesando Instances", unit="instance"):
            rows.extend(self._process_instance(inst_id))

        return rows

    def _process_instance(self, instance_id: str) -> List[Dict[str, str]]:
        rows: List[Dict[str, str]] = []
        self.stats["processed"] += 1
        try:
            instance = self.compute_client.get_instance(instance_id).data
            compartment_name = self._get_compartment_name(instance.compartment_id)

            # Boot Volumes
            boot_atts = self.compute_client.list_boot_volume_attachments(
                compartment_id=instance.compartment_id,
                availability_domain=instance.availability_domain,
                instance_id=instance.id
            ).data or []
            for boot_att in boot_atts:
                try:
                    boot_vol = self.block_client.get_boot_volume(boot_att.boot_volume_id).data
                    backup_policy_name = self._get_backup_policy_name(boot_att.boot_volume_id)
                    rows.append(self._row(instance, compartment_name, boot_vol, "Boot Volume", backup_policy_name, is_boot_as_block=False))
                    self.stats["success"] += 1
                except Exception as e:
                    logger.error(f"Error procesando boot volume {boot_att.boot_volume_id}: {e}")
                    self.stats["errors"] += 1

            # Block Volumes
            block_atts = self.compute_client.list_volume_attachments(
                compartment_id=instance.compartment_id,
                instance_id=instance.id
            ).data or []
            for att in block_atts:
                try:
                    vol_id = att.volume_id
                    if vol_id.startswith("ocid1.bootvolume"):
                        vol = self.block_client.get_boot_volume(vol_id).data
                        volume_type = "Boot Volume (as Block)"
                        is_boot_as_block = True
                    else:
                        vol = self.block_client.get_volume(vol_id).data
                        volume_type = "Block Volume"
                        is_boot_as_block = False
                    backup_policy_name = self._get_backup_policy_name(vol_id)
                    rows.append(self._row(instance, compartment_name, vol, volume_type, backup_policy_name, att, is_boot_as_block))
                    self.stats["success"] += 1
                except Exception as e:
                    logger.error(f"Error procesando volumen {att.volume_id}: {e}")
                    self.stats["errors"] += 1

        except Exception as e:
            logger.error(f"Error procesando instancia {instance_id}: {e}")
            self.stats["errors"] += 1
        return rows

    def _row(self, instance, compartment_name: str, vol, volume_type: str, backup_policy_name: str, att=None, is_boot_as_block=False) -> Dict[str, str]:
        def s(v): return "" if v is None else str(v)
        return {
            "instance_name": s(instance.display_name),
            "compartment_name": s(compartment_name),
            "shape": s(instance.shape),
            "lifecycle_state": s(instance.lifecycle_state),
            "time_created": s(instance.time_created),
            "volume_name": s(vol.display_name),
            "volume_type": volume_type,
            "volume_size_gb": s(vol.size_in_gbs),
            "volume_state": s(vol.lifecycle_state),
            "vpus_per_gb": s(getattr(vol, "vpus_per_gb", "N/A")),
            "attachment_type": s(getattr(att, "attachment_type", "N/A")) if att else "",
            "is_read_only": s(getattr(att, "is_read_only", "N/A")) if att else "",
            "is_boot_volume_as_block": s(is_boot_as_block),
            "backup_policy_name": backup_policy_name,
        }

    def summary(self) -> str:
        return (
            f"\nResumen ejecución:\n"
            f"  Procesados:   {self.stats['processed']}\n"
            f"  Éxitos:       {self.stats['success']}\n"
            f"  Advertencias: {self.stats['warnings']}\n"
            f"  Errores:      {self.stats['errors']}\n"
        )
