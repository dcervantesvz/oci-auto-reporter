#!/usr/bin/env python3
"""
Paquete de comandos para el CLI de OCI Auto Reporter.
Contiene los subcomandos organizados por reporter.
"""

from .db_backup_cmd import db_app
from .compartments_cmd import comp_app
from .db_system_cmd import db_system_app
from .database_cmd import database_app

__all__ = ["db_app", "comp_app", "db_system_app", "database_app"]
