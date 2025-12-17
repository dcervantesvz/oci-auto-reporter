#!/usr/bin/env python3
import typer
from commands import db_app, comp_app, db_system_app, database_app, instances_storage_app, instances_backups_app, instances_app

app = typer.Typer(help="CLI para reportes de OCI")
app.add_typer(db_app, name="db_backup")
app.add_typer(comp_app, name="compartments")
app.add_typer(db_system_app, name="dbsystems")
app.add_typer(database_app, name="databases")
app.add_typer(instances_storage_app, name="instances_storage")
app.add_typer(instances_backups_app, name="instances_backups")
app.add_typer(instances_app, name="instances")
if __name__ == "__main__":
    app()
