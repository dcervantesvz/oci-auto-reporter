#!/usr/bin/env python3
import typer
from pathlib import Path
from datetime import datetime

from utils.config_loader import ConfigLoader
from core.excel_exporter import export_to_excel
from core.email_client import send_email
from reporters.compartments_list import CompartmentReporter
from core.logger import get_logger
from core.email_templates import build_email_body

logger = get_logger(__name__)
comp_app = typer.Typer(help="Reportes de Compartments", invoke_without_command=True)


# ------------------ EJECUCIÓN ------------------
def _execute(output: str, send_mail: bool, cleanup: bool):
    """
    Lógica compartida para ejecutar el reporter y manejar exportación/correo/resumen.
    """
    loader = ConfigLoader()
    reporter = CompartmentReporter()

    logger.info("Ejecutando reporter de Compartments...")
    rows = reporter.fetch(scope="", target="")  # función para reportear
    export_to_excel(rows, reporter.headers(), output)
    

    # ------------------ RESUMEN ------------------
    summary_text = (
        f"Resumen ejecución - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Reporter: Compartments\n"
        f"Archivo Excel: {output}\n\n"
        f"Totales:\n"
        f"  Procesados:   {reporter.stats['processed']}\n"
        f"  Éxitos:       {reporter.stats['success']}\n"
        f"  Advertencias: {reporter.stats['warnings']}\n"
        f"  Errores:      {reporter.stats['errors']}\n"
    )
    print(summary_text)

    Path("output/logs").mkdir(parents=True, exist_ok=True)
    with open("output/logs/compartments_summary.log", "a", encoding="utf-8") as f:
        f.write("\n" + "="*60 + "\n")
        f.write(summary_text)

    # ------------------ ENVÍO DE CORREO ------------------
    if send_mail:
        email_cfg = loader.email_settings()
        recipients = [r.strip() for r in email_cfg["default_recipients"].split(",") if r.strip()]
        body = build_email_body(
            reporter_name="Compartments",
            scope="tenancy",
            target="TENANCY",
            output=output,
            description="Reporte para obtener la lista completa de compartments y subcompartments"
        )
        send_email(
            smtp_host=email_cfg["smtp_host"],
            smtp_port=int(email_cfg["smtp_port"]),
            smtp_user=email_cfg["smtp_user"],
            smtp_password=email_cfg["smtp_password"],
            sender=email_cfg["sender_email"],
            recipients=recipients,
            subject="Reporte de Compartments",
            body=body,
            attachment_path=output,
        )
        logger.info("Reporte de Compartments enviado por correo.")

    # ------------------ LIMPIEZA OPCIONAL ------------------
    if cleanup and Path(output).exists():
        Path(output).unlink()
        logger.info(f"Archivo {output} eliminado después de la ejecución.")
    else:
        logger.info(f"Reporte de Compartments guardado en {output}")


# ------------------ COMANDO PRINCIPAL ------------------
@comp_app.callback()
def compartments_default(
    output: str = typer.Option("output/compartments_list.xlsx", help="Ruta del archivo Excel"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
    cleanup: bool = typer.Option(False, help="Eliminar el archivo Excel después de la ejecución"),
):
    _execute(output, send_mail, cleanup)
