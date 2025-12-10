#!/usr/bin/env python3
import logging
from pathlib import Path

# Crear carpeta de logs centralizada
Path("output/logs").mkdir(parents=True, exist_ok=True)

def get_logger(name: str) -> logging.Logger:
    """
    Devuelve un logger configurado con handlers de consola y archivo.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:  # evitar duplicar handlers
        logger.setLevel(logging.INFO)

        # Handler para archivo completo
        full_handler = logging.FileHandler("output/logs/app_full.log", encoding="utf-8")
        full_handler.setLevel(logging.INFO)

        # Handler para consola
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(name)s - %(message)s")
        full_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(full_handler)
        logger.addHandler(console_handler)

    return logger
