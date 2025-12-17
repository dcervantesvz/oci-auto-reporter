#!/usr/bin/env python3
from typing import List, Dict, Optional, Mapping, Union
import oci, json
from tqdm import tqdm
from typing import Tuple
from utils.config_loader import ConfigLoader
from core.logger import get_logger
from core.reporter import Reporter

logger = get_logger(__name__)


class InstanceGeneralReporter(Reporter):
    def __init__(self, config: Optional[Mapping[str, str]] = None) -> None:
        super().__init__()
        self.config = config or oci.config.from_file()
        self.compute_client = oci.core.ComputeClient(self.config)
        self.identity_client = oci.identity.IdentityClient(self.config)
        self.network_client = oci.core.VirtualNetworkClient(self.config)
        self.compartment_cache: Dict[str, str] = {}

    def headers(self) -> List[str]:
        return [
            "instance_name",  "compartment_name",
            "region",  "fault_domain",
            "shape", "ocpus", "vcpus", "memory_in_gbs", "networking_bandwidth_in_gbps",
            "processor_description", "max_vnic_attachments",
            "image_name", "os", "os_version",
            "source_type",
            "lifecycle_state", "time_created",
            "availability_recovery_action",
            "platform_type", "secure_boot", "memory_encryption", "smt_enabled",
            "launch_mode", "boot_volume_type", "firmware", "network_type",
            "hostname_label", "public_ip", "private_ip",
            "defined_tags", "freeform_tags", "system_tags",
            "agent_plugins", "metadata_summary"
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

   

    def _get_image_info(self, image_id: Optional[str]) -> Tuple[str, str, str]:
        if not image_id:
            return "N/A", "N/A", "N/A"
        try:
            resp = self.compute_client.get_image(image_id)
            if resp and resp.data:
                img = resp.data
                return img.display_name or "N/A", img.operating_system or "N/A", img.operating_system_version or "N/A"
        except Exception as e:
            logger.debug(f"No se pudo obtener detalles de imagen {image_id}: {e}")
        return "N/A", "N/A", "N/A"


    def _get_ips(self, instance) -> Tuple[str, str]:
        try:
            vnics = self.compute_client.list_vnic_attachments(
                compartment_id=instance.compartment_id,
                instance_id=instance.id
            ).data or []
            if vnics:
                vnic = self.network_client.get_vnic(vnics[0].vnic_id).data
                return vnic.public_ip or "", vnic.private_ip or ""
        except Exception as e:
            logger.debug(f"No se pudo obtener IPs de instancia {instance.id}: {e}")
        return "N/A", "N/A"


    def _serialize_tags(self, tags: dict) -> str:
        try:
            return json.dumps(tags) if tags else ""
        except Exception:
            return str(tags)

    def _serialize_plugins(self, agent_config) -> str:
        try:
            if agent_config and agent_config.plugins_config:
                return ";".join([f"{p.name}={p.desired_state}" for p in agent_config.plugins_config])
        except Exception:
            pass
        return ""

    def _metadata_summary(self, metadata: dict) -> str:
        if not metadata:
            return ""
        keys_of_interest = ["db_name", "db_version", "wls_version", "topology", "service_name", "pdb_name"]
        summary = {k: metadata.get(k) for k in keys_of_interest if k in metadata}
        return json.dumps(summary) if summary else json.dumps(metadata)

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
            rows.append(self._process_instance(inst_id))

        return rows

    def _process_instance(self, instance_id: str) -> Dict[str, str]:
        self.stats["processed"] += 1
        try:
            inst = self.compute_client.get_instance(instance_id).data
            compartment_name = self._get_compartment_name(inst.compartment_id)

            image_name, os, os_version = self._get_image_info(inst.image_id)
            public_ip, private_ip = self._get_ips(inst)

            shape_cfg = inst.shape_config or None
            platform_cfg = inst.platform_config or None
            avail_cfg = inst.availability_config or None
            launch_opts = inst.launch_options or None

            row = {
                "instance_name": inst.display_name,
                "compartment_name": compartment_name,
                "region": inst.region,
                "fault_domain": inst.fault_domain,
                "shape": inst.shape,
                "ocpus": getattr(shape_cfg, "ocpus", "N/A"),
                "vcpus": getattr(shape_cfg, "vcpus", "N/A"),
                "memory_in_gbs": getattr(shape_cfg, "memory_in_gbs", "N/A"),
                "networking_bandwidth_in_gbps": getattr(shape_cfg, "networking_bandwidth_in_gbps", "N/A"),
                "processor_description": getattr(shape_cfg, "processor_description", "N/A"),
                "max_vnic_attachments": getattr(shape_cfg, "max_vnic_attachments", "N/A"),
                "image_name": image_name,
                "os": os,
                "os_version": os_version,
                "source_type": getattr(inst.source_details, "source_type", "N/A"),
                "lifecycle_state": inst.lifecycle_state,
                "time_created": str(inst.time_created),
                "availability_recovery_action": getattr(avail_cfg, "recovery_action", "N/A"),
                "platform_type": getattr(platform_cfg, "type", "N/A"),
                "secure_boot": getattr(platform_cfg, "is_secure_boot_enabled", "N/A"),
                "memory_encryption": getattr(platform_cfg, "is_memory_encryption_enabled", "N/A"),
                "smt_enabled": getattr(platform_cfg, "is_symmetric_multi_threading_enabled", "N/A"),
                "launch_mode": inst.launch_mode,
                "boot_volume_type": getattr(launch_opts, "boot_volume_type", "N/A"),
                "firmware": getattr(launch_opts, "firmware", "N/A"),
                "network_type": getattr(launch_opts, "network_type", "N/A"),
                "hostname_label": inst.display_name or "",
                "public_ip": public_ip,
                "private_ip": private_ip,
                "defined_tags": self._serialize_tags(inst.defined_tags),
                "freeform_tags": self._serialize_tags(inst.freeform_tags),
                "system_tags": self._serialize_tags(inst.system_tags),
                "agent_plugins": self._serialize_plugins(inst.agent_config),
                "metadata_summary": self._metadata_summary(inst.metadata),
            }
            self.stats["success"] += 1
            return row
        except Exception as e:
            logger.error(f"Error procesando instancia {instance_id}: {e}")
            self.stats["errors"] += 1
            return {h: "ERROR" for h in self.headers()}

    def summary(self) -> str:
        return (
            f"\nResumen ejecución:\n"
            f"  Procesados:   {self.stats['processed']}\n"
            f"  Éxitos:       {self.stats['success']}\n"
            f"  Advertencias: {self.stats['warnings']}\n"
            f"  Errores:      {self.stats['errors']}\n"
        )
