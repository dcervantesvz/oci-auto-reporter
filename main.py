#!/usr/bin/env python3
import typer
from utils.config_loader import ConfigLoader
from core.excel_exporter import export_to_excel
from core.email_client import send_email
from reporters.db_backup import DbBackupReporter

app = typer.Typer(help="CLI para reportes de OCI")

# Subcomando para DB Backups
db_app = typer.Typer(help="Reportes de DB Systems")
app.add_typer(db_app, name="db_backup")


@db_app.command("run")
def run(
    scope: str = typer.Argument(..., help="ids | compartment | tenancy"),
    target: str = typer.Argument(..., help="Sección en resources.ini / compartments.ini o TENANCY"),
    output: str = typer.Option("output/db_backup.xlsx", help="Ruta del archivo Excel"),
    send_mail: bool = typer.Option(False, help="Enviar reporte por correo"),
):
    """
    Genera un reporte de backups de DB Systems.
    """
    loader = ConfigLoader()
    reporter = DbBackupReporter()

    typer.echo(f"▶ Ejecutando reporter de DB Backups con scope={scope}, target={target}")
    rows = reporter.fetch(scope, target)

    # Exportar a Excel
    headers = reporter.headers()
    export_to_excel(rows, headers, output)
    typer.echo(f"✅ Reporte guardado en {output}")

    # Enviar por correo si se solicita
    if send_mail:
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
        typer.echo("📧 Reporte enviado por correo.")


if __name__ == "__main__":
    app()
