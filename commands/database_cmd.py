#!/usr/bin/env python3
import typer
from pathlib import Path
from datetime import datetime
from utils.config_loader import ConfigLoader
from core.excel_exporter import export_to_excel
from core.email_client import send_email
# Importa la clase del reporter de Database
from reporters.database import DatabaseReporter
from core.logger import get_logger
from core.email_templates import build_email_body

logger = get_logger(__name__)
database_app = typer.Typer(help="Reportes de Oracle Databases (información interna y backups)")

VALID_SCOPES = {"ids", "compartment", "tenancy"}


# ------------------ VALIDACIÓN TEMPRANA ------------------
def validate_target(scope: str, target: str, loader: ConfigLoader):
    """
    Valida que el target exista en el archivo correspondiente antes de ejecutar el reporter.
    """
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


# ------------------ COMANDOS PÚBLICOS ------------------
@database_app.command("ids")
def database_ids(
    target: str = typer.Argument(..., help="Sección en resources.ini con lista de OCIDs de Databases."),
    output: str = typer.Option(None, help="Ruta del archivo Excel. Por defecto: output/database_details_[target].xlsx"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
    cleanup: bool = typer.Option(False, help="Eliminar el archivo Excel después de la ejecución"),
):
    if output is None:
        output = f"output/database_details_{target}.xlsx"
    _run_database_report("ids", target, output, send_mail, cleanup)


@database_app.command("compartment")
def database_compartment(
    target: str = typer.Argument(..., help="Sección en compartments.ini con lista de compartimentos."),
    output: str = typer.Option(None, help="Ruta del archivo Excel. Por defecto: output/database_details_[target].xlsx"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
    cleanup: bool = typer.Option(False, help="Eliminar el archivo Excel después de la ejecución"),
):
    if output is None:
        output = f"output/database_details_{target}.xlsx"
    _run_database_report("compartment", target, output, send_mail, cleanup)


@database_app.command("tenancy")
def database_tenancy(
    target: str = "TENANCY",
    output: str = typer.Option(None, help="Ruta del archivo Excel. Por defecto: output/database_details_[target].xlsx"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
    cleanup: bool = typer.Option(False, help="Eliminar el archivo Excel después de la ejecución"),
):
    if output is None:
        output = f"output/database_details_{target}.xlsx"
    _run_database_report("tenancy", target, output, send_mail, cleanup)


# ------------------ EJECUCIÓN CENTRALIZADA ------------------
def _run_database_report(scope: str, target: str, output: str, send_mail: bool, cleanup: bool):
    """
    Función central para ejecutar el DatabaseReporter, manejar la exportación y el envío de correo.
    """
    if scope not in VALID_SCOPES:
        logger.error(f"Scope inválido: {scope}")
        typer.echo(f"Error: Scope inválido '{scope}'. Usa uno de: {', '.join(VALID_SCOPES)}")
        raise typer.Exit(code=1)

    try:
        loader = ConfigLoader()
        validate_target(scope, target, loader)

        # Usar DatabaseReporter
        reporter = DatabaseReporter()
        logger.info(f"Ejecutando reporter de Databases con scope={scope}, target={target}")
        rows = reporter.fetch(scope, target)
        headers = reporter.headers()
    except Exception as e:
        logger.error(f"Error ejecutando reporter: {e}")
        typer.echo("Error: Falló la ejecución del reporter de Databases.")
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
                reporter_name="Oracle Databases",
                scope=scope,
                target=target,
                output=output,
                description="Reporte detallado de bases de datos, PDBs y configuración de backups"
            )
            send_email(
                smtp_host=email_cfg["smtp_host"],
                smtp_port=int(email_cfg["smtp_port"]),
                smtp_user=email_cfg["smtp_user"],
                smtp_password=email_cfg["smtp_password"],
                sender=email_cfg["sender_email"],
                recipients=recipients,
                subject=f"Reporte de Oracle Databases ({scope})",
                body=body,
                attachment_path=output,
            )
            logger.info("Reporte de Databases enviado por correo.")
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
        f"Reporter: Databases\n"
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

    # Guardar resumen en el log
    Path("output/logs").mkdir(parents=True, exist_ok=True)
    with open("output/logs/database_summary.log", "a", encoding="utf-8") as f:
        f.write("\n" + "="*60 + "\n")
        f.write(summary_text)