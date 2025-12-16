#!/usr/bin/env python3
import logging
from pathlib import Path

# Crear carpeta de logs centralizada
Path("output/logs").mkdir(parents=True, exist_ok=True)

def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.DEBUG)  # nivel base

        # Handler para archivo: guarda TODO
        full_handler = logging.FileHandler("output/logs/app_full.log", encoding="utf-8")
        full_handler.setLevel(logging.DEBUG)  # captura DEBUG, INFO, WARNING, ERROR
        full_handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(name)s - %(message)s"))

        # Handler para consola: solo WARNING en adelante
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(name)s - %(message)s"))

        logger.addHandler(full_handler)
        logger.addHandler(console_handler)

    return logger

