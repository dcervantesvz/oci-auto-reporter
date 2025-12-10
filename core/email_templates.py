#!/usr/bin/env python3
from datetime import datetime

# ------------------ FUNCIÓN PARA CONSTRUIR CUERPO DE CORREO ------------------
def build_email_body(
    reporter_name: str,
    scope: str,
    target: str,
    output: str,
    description: str,
) -> str:
    """
    Construye el cuerpo del correo para cualquier reporter.

    Args:
        reporter_name: Nombre del reporter (ej. "DB Backups", "Compartments").
        scope: Alcance del reporter (ej. ids, compartment, tenancy).
        target: Target usado en la ejecución.
        output: Ruta del archivo generado.
        description: Finalidad del reporte (ej. "Reporte para obtener el último backup de las databases").
    """
    return f"""
Estimado equipo de Operaciones,

Se adjunta el reporte generado automáticamente por el sistema OCI Reporting CLI.

Detalles de la ejecución:
- Reporter: {reporter_name}
- Scope: {scope}
- Target: {target}
- Descripción: {description}
- Fecha de generación: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- Archivo adjunto: {output}

Este reporte incluye información relevante para las tareas de monitoreo y control
de la infraestructura en OCI. Por favor, revisar la información y utilizarla
para las actividades correspondientes.

En caso de dudas o incidencias, contactar al área de infraestructura.

Saludos cordiales,
Equipo de Automatización OCI
"""
