#!/usr/bin/env python3
from pathlib import Path
import configparser
from cryptography.fernet import Fernet
from typing import Dict, List, Union

class ConfigLoader:
    def __init__(self, base_path: str = "config") -> None:
        self.base_path = Path(base_path)
        self.settings = self._load_ini("settings.ini")
        self.resources = self._load_ini("resources.ini")
        self.compartments = self._load_ini("compartments.ini")
        self.cipher = self._load_cipher()

    def _load_ini(self, filename: str) -> configparser.ConfigParser:
        parser = configparser.ConfigParser()
        path = self.base_path / filename
        if not path.exists():
            raise FileNotFoundError(f"No se encontró {path}")
        parser.read(path)
        return parser

    def _load_cipher(self) -> Fernet:
        key_path = self.base_path / ".key"
        if not key_path.exists():
            raise FileNotFoundError("No se encontró la clave de cifrado en config/.key")
        key = key_path.read_bytes()
        return Fernet(key)

    # ------------------ EMAIL SETTINGS ------------------

    def email_settings(self) -> Dict[str, str]:
        email = self.settings["EMAIL"]

        # Descifrar credenciales
        smtp_user_enc = email.get("smtp_user", "")
        smtp_pass_enc = email.get("smtp_password", "")

        smtp_user = self.cipher.decrypt(smtp_user_enc.encode()).decode()
        smtp_password = self.cipher.decrypt(smtp_pass_enc.encode()).decode()

        return {
            "smtp_host": email.get("smtp_host", ""),
            "smtp_port": email.get("smtp_port", "587"),
            "smtp_user": smtp_user,
            "smtp_password": smtp_password,
            "sender_email": email.get("sender_email", ""),
            "default_recipients": email.get("default_recipients", ""),
        }
    # ------------------ PARSE IDS ------------------

    @staticmethod
    def _parse_ids(ids_raw: str) -> List[str]:
        """
        Convierte una cadena de IDs en lista, aceptando espacios, comas y saltos de línea.
        """
        tokens = []
        for line in ids_raw.splitlines():
            for part in line.replace(",", " ").split():
                if part.strip():
                    tokens.append(part.strip())
        return tokens

    # ------------------ RESOURCES ------------------

    def list_resources(self, section: str) -> Dict[str, Union[str, List[str]]]:
        if section not in self.resources:
            raise KeyError(f"Sección '{section}' no encontrada en resources.ini")
        ids_raw = self.resources[section].get("ids", "")
        descripcion = self.resources[section].get("descripcion", "")
        ids = self._parse_ids(ids_raw)
        return {"descripción": descripcion, "ids": ids}

    # ------------------ COMPARTMENTS ------------------

    def list_compartments(self, section: str) -> Dict[str, Union[str, List[str]]]:
        if section not in self.compartments:
            raise KeyError(f"Sección '{section}' no encontrada en compartments.ini")
        ids_raw = self.compartments[section].get("ids", "")
        descripcion = self.compartments[section].get("descripcion", "")
        ids = self._parse_ids(ids_raw)
        return {"descripción": descripcion, "ids": ids}

