#!/usr/bin/env python3
import typer
from pathlib import Path
from datetime import datetime
from utils.config_loader import ConfigLoader
from core.excel_exporter import export_to_excel
from core.email_client import send_email
from reporters.db_backup import DbBackupReporter
from reporters.compartment_reporter import CompartmentReporter
from core.logger import get_logger

app = typer.Typer(help="CLI para reportes de OCI")

# Subcomando para DB Backups
db_app = typer.Typer(help="Reportes de DB Systems")
app.add_typer(db_app, name="db_backup")

# Logger centralizado
logger = get_logger(__name__)

# Scopes válidos
VALID_SCOPES = {"ids", "compartment", "tenancy"}


# ------------------ DB BACKUP ------------------

@db_app.command("ids")
def db_backup_ids(
    target: str = typer.Argument(..., help="Sección en resources.ini"),
    output: str = typer.Option("output/db_backup.xlsx", help="Ruta del archivo Excel"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
):
    _run_db_backup("ids", target, output, send_mail)


@db_app.command("compartment")
def db_backup_compartment(
    target: str = typer.Argument(..., help="Sección en compartments.ini"),
    output: str = typer.Option("output/db_backup.xlsx", help="Ruta del archivo Excel"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
):
    _run_db_backup("compartment", target, output, send_mail)


@db_app.command("tenancy")
def db_backup_tenancy(
    target: str = typer.Argument(..., help="TENANCY"),
    output: str = typer.Option("output/db_backup.xlsx", help="Ruta del archivo Excel"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
):
    _run_db_backup("tenancy", target, output, send_mail)


def _run_db_backup(scope: str, target: str, output: str, send_mail: bool):
    # Validar scope
    if scope not in VALID_SCOPES:
        logger.error(f"❌ Scope inválido: {scope}. Los valores permitidos son: {', '.join(VALID_SCOPES)}")
        typer.echo(f"Error: Scope inválido '{scope}'. Usa uno de: {', '.join(VALID_SCOPES)}")
        raise typer.Exit(code=1)

    # Cargar configuración
    try:
        loader = ConfigLoader()
    except Exception as e:
        logger.error(f"❌ Error cargando configuración OCI: {e}")
        typer.echo("Error: No se pudo cargar la configuración OCI.")
        raise typer.Exit(code=1)

    # Inicializar reporter
    try:
        reporter = DbBackupReporter()
    except Exception as e:
        logger.error(f"❌ Error inicializando reporter: {e}")
        typer.echo("Error: No se pudo inicializar el reporter de DB Backups.")
        raise typer.Exit(code=1)

    # Ejecutar reporter
    try:
        logger.info(f"▶ Ejecutando reporter de DB Backups con scope={scope}, target={target}")
        rows = reporter.fetch(scope, target)
    except Exception as e:
        logger.error(f"❌ Error ejecutando reporter: {e}")
        typer.echo("Error: Falló la ejecución del reporter.")
        raise typer.Exit(code=1)

    # Exportar a Excel
    headers = reporter.headers()
    try:
        export_to_excel(rows, headers, output)
        logger.info(f"✅ Reporte guardado en {output}")
    except Exception as e:
        logger.error(f"❌ Error al guardar Excel: {e}")
        typer.echo(f"Error: No se pudo guardar el archivo Excel en {output}.")
        raise typer.Exit(code=1)

    # Crear resumen
    summary_text = (
        f"Resumen ejecución - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Reporter: DB Backups\n"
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

    # Guardar resumen
    Path("output/logs").mkdir(parents=True, exist_ok=True)
    with open("output/logs/db_backup_summary.log", "a", encoding="utf-8") as f:
        f.write("\n" + "="*60 + "\n")
        f.write(summary_text)

    # Enviar por correo si se solicita
    if send_mail:
        try:
            email_cfg = loader.email_settings()
            recipients = [r.strip() for r in email_cfg["default_recipients"].split(",") if r.strip()]
            send_email(
                smtp_host=email_cfg["smtp_host"],
                smtp_port=int(email_cfg["smtp_port"]),
                smtp_user=email_cfg["smtp_user"],
                smtp_password=email_cfg["smtp_password"],
                sender=email_cfg["sender_email"],
                recipients=recipients,
                subject="Reporte de Backups DB Systems",
                body="Se adjunta el reporte generado.",
                attachment_path=output,
            )
            logger.info("📧 Reporte enviado por correo.")
        except Exception as e:
            logger.error(f"❌ Error enviando correo: {e}")
            typer.echo("Error: No se pudo enviar el correo con el reporte.")


# ------------------ COMPARTMENTS ------------------

@app.command("compartments")
def compartments(
    output: str = typer.Option("output/compartments.xlsx", help="Ruta del archivo Excel"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
):
    """
    Genera un reporte con todos los compartments y subcompartments accesibles.
    """
    try:
        reporter = CompartmentReporter()
        rows = reporter.fetch()
        export_to_excel(rows, reporter.headers(), output)
        logger.info(f"✅ Reporte de Compartments guardado en {output}")
    except Exception as e:
        logger.error(f"❌ Error ejecutando reporter de Compartments: {e}")
        typer.echo("Error: Falló la ejecución del reporter de Compartments.")
        raise typer.Exit(code=1)

    summary_text = (
        f"Resumen ejecución - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Reporter: Compartments\n"
        f"Archivo Excel: {output}\n\n"
        f"Totales:\n"
        f"  Procesados: {reporter.stats['processed']}\n"
        f"  Errores:    {reporter.stats['errors']}\n"
    )
    print(summary_text)

    Path("output/logs").mkdir(parents=True, exist_ok=True)
    with open("output/logs/compartments_summary.log", "a", encoding="utf-8") as f:
        f.write("\n" + "="*60 + "\n")
        f.write(summary_text)

    if send_mail:
        try:
            loader = ConfigLoader()
            email_cfg = loader.email_settings()
            recipients = [r.strip() for r in email_cfg["default_recipients"].split(",") if r.strip()]
            send_email(
                smtp_host=email_cfg["smtp_host"],
                smtp_port=int(email_cfg["smtp_port"]),
                smtp_user=email_cfg["smtp_user"],
                smtp_password=email_cfg["smtp_password"],
                sender=email_cfg["sender_email"],
                recipients=recipients,
                subject="Reporte de Compartments",
                body="Se adjunta el reporte generado.",
                attachment_path=output,
            )
            logger.info("📧 Reporte de Compartments enviado por correo.")
        except Exception as e:
            logger.error(f"❌ Error enviando correo: {e}")
            typer.echo("Error: No se pudo enviar el correo con el reporte.")


if __name__ == "__main__":
    app()
