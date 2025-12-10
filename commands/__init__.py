#!/usr/bin/env python3
"""
Paquete de comandos para el CLI de OCI Auto Reporter.
Contiene los subcomandos organizados por reporter.
"""

from .db_backup_cmd import db_app
from .compartments_cmd import comp_app

__all__ = ["db_app", "comp_app"]
