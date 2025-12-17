#!/usr/bin/env python3
import typer
from pathlib import Path
from datetime import datetime

from utils.config_loader import ConfigLoader
from core.excel_exporter import export_to_excel
from core.email_client import send_email
from reporters.instances_backups import InstanceBackupsReporter
from core.logger import get_logger
from core.email_templates import build_email_body

logger = get_logger(__name__)
instances_backups_app = typer.Typer(help="Reportes de respaldos de volúmenes (boot/block) asociados a instancias")

VALID_SCOPES = {"ids", "compartment", "tenancy"}


# ------------------ VALIDACIÓN TEMPRANA ------------------
def validate_target(scope: str, target: str, loader: ConfigLoader):
    if scope == "ids":
        try:
            loader.list_resources(target)
        except KeyError:
            raise typer.BadParameter(f"La sección '{target}' no existe en resources.ini")
    elif scope == "compartment":
        try:
            loader.list_compartments(target)
        except KeyError:
            raise typer.BadParameter(f"La sección '{target}' no existe en compartments.ini")
    elif scope == "tenancy":
        if target != "TENANCY":
            raise typer.BadParameter("El target para scope 'tenancy' debe ser exactamente 'TENANCY'")


# ------------------ COMANDOS ------------------
@instances_backups_app.command("ids")
def instances_backups_ids(
    target: str = typer.Argument(..., help="Sección en resources.ini con lista de OCIDs de instancias."),
    output: str = typer.Option(None, help="Ruta del archivo Excel. Por defecto: output/instances_backups_[target].xlsx"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
    cleanup: bool = typer.Option(False, help="Eliminar el archivo Excel después de la ejecución"),
):
    if output is None:
        output = f"output/instances_backups_{target}.xlsx"
    _run_instances_backups("ids", target, output, send_mail, cleanup)


@instances_backups_app.command("compartment")
def instances_backups_compartment(
    target: str = typer.Argument(..., help="Sección en compartments.ini con lista de compartimentos."),
    output: str = typer.Option(None, help="Ruta del archivo Excel. Por defecto: output/instances_backups_[target].xlsx"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
    cleanup: bool = typer.Option(False, help="Eliminar el archivo Excel después de la ejecución"),
):
    if output is None:
        output = f"output/instances_backups_{target}.xlsx"
    _run_instances_backups("compartment", target, output, send_mail, cleanup)


@instances_backups_app.command("tenancy")
def instances_backups_tenancy(
    target: str = "TENANCY",
    output: str = typer.Option(None, help="Ruta del archivo Excel. Por defecto: output/instances_backups_[target].xlsx"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
    cleanup: bool = typer.Option(False, help="Eliminar el archivo Excel después de la ejecución"),
):
    if output is None:
        output = f"output/instances_backups_{target}.xlsx"
    _run_instances_backups("tenancy", target, output, send_mail, cleanup)


# ------------------ EJECUCIÓN CENTRALIZADA ------------------
def _run_instances_backups(scope: str, target: str, output: str, send_mail: bool, cleanup: bool):
    if scope not in VALID_SCOPES:
        logger.error(f"Scope inválido: {scope}")
        typer.echo(f"Error: Scope inválido '{scope}'. Usa uno de: {', '.join(VALID_SCOPES)}")
        raise typer.Exit(code=1)

    try:
        loader = ConfigLoader()
        validate_target(scope, target, loader)

        reporter = InstanceBackupsReporter()
        logger.info(f"Ejecutando reporter de Instances Backups con scope={scope}, target={target}")
        rows = reporter.fetch(scope, target)
        headers = reporter.headers()
    except Exception as e:
        logger.error(f"Error ejecutando reporter: {e}")
        typer.echo("Error: Falló la ejecución del reporter de Instances Backups.")
        raise typer.Exit(code=1)

    # Exportación genérica
    export_to_excel(rows, headers, output)
    logger.info(f"Reporte guardado en {output}")

    # ------------------ ENVÍO DE CORREO ------------------
    if send_mail:
        try:
            email_cfg = loader.email_settings()
            recipients = [r.strip() for r in email_cfg["default_recipients"].split(",") if r.strip()]
            body = build_email_body(
                reporter_name="Instances Backups",
                scope=scope,
                target=target,
                output=output,
                description="Reporte de últimos respaldos de volúmenes (boot/block) asociados a instancias"
            )
            send_email(
                smtp_host=email_cfg["smtp_host"],
                smtp_port=int(email_cfg["smtp_port"]),
                smtp_user=email_cfg["smtp_user"],
                smtp_password=email_cfg["smtp_password"],
                sender=email_cfg["sender_email"],
                recipients=recipients,
                subject=f"Reporte de Instances Backups ({scope})",
                body=body,
                attachment_path=output,
            )
            logger.info("Reporte de Instances Backups enviado por correo.")
        except Exception as e:
            logger.error(f"Error al enviar correo: {e}")
            typer.echo("Advertencia: Falló el envío del correo electrónico.")

    # ------------------ LIMPIEZA OPCIONAL ------------------
    if cleanup and Path(output).exists():
        Path(output).unlink()
        logger.info(f"Archivo {output} eliminado después de la ejecución.")

    # ------------------ RESUMEN ------------------
    summary_text = (
        f"Resumen ejecución - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Reporter: Instances Backups\n"
        f"Scope: {scope}\n"
        f"Target: {target}\n"
        f"Archivo Excel: {output}\n\n"
        f"Totales:\n"
        f"  Procesados:   {reporter.stats['processed']}\n"
        f"  Éxitos:       {reporter.stats['success']}\n"
        f"  Advertencias: {reporter.stats['warnings']}\n"
        f"  Errores:      {reporter.stats['errors']}\n"
    )
    print(summary_text)

    Path("output/logs").mkdir(parents=True, exist_ok=True)
    with open("output/logs/instances_backups_summary.log", "a", encoding="utf-8") as f:
        f.write("\n" + "="*60 + "\n")
        f.write(summary_text)
