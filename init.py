#!/usr/bin/env python3
from pathlib import Path
import textwrap
from cryptography.fernet import Fernet
import getpass
import re

CONFIG_DIR = Path("config")
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

KEY_FILE = Path("config/.key")

# ------------------ VALIDADORES ------------------

def validar_correo(correo: str) -> bool:
    patron = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return re.match(patron, correo) is not None

def validar_puerto(puerto: str) -> bool:
    return puerto.isdigit() and 1 <= int(puerto) <= 65535

def validar_lista_correos(lista: str) -> bool:
    correos = [c.strip() for c in lista.split(",") if c.strip()]
    return all(validar_correo(c) for c in correos)

# ------------------ CIFRADO ------------------

def generate_key():
    key = Fernet.generate_key()
    KEY_FILE.write_bytes(key)
    print(f"Clave de cifrado generada en {KEY_FILE} (¡no subir a git!)")
    return key

def load_key():
    if KEY_FILE.exists():
        return KEY_FILE.read_bytes()
    return generate_key()

# ------------------ INPUT INTERACTIVO ------------------

def ask_smtp_data():
    print("=== Configuración SMTP ===")
    smtp_host = input("SMTP Host: ").strip()

    while True:
        smtp_port = input("SMTP Port [587]: ").strip() or "587"
        if validar_puerto(smtp_port):
            break
        print("❌ Puerto inválido. Debe ser un número entre 1 y 65535.")

    smtp_user = input("SMTP Usuario (OCID o email): ").strip()
    smtp_password = getpass.getpass("SMTP Password (se cifrará): ").strip()

    while True:
        sender_email = input("Correo remitente: ").strip()
        if validar_correo(sender_email):
            break
        print("❌ Correo inválido. Intenta de nuevo.")

    while True:
        recipients = input("Destinatarios por defecto (coma separados): ").strip()
        if validar_lista_correos(recipients):
            break
        print("❌ Lista inválida. Asegúrate de separar por comas y usar correos válidos.")

    return smtp_host, smtp_port, smtp_user, smtp_password, sender_email, recipients

# ------------------ CREACIÓN DE ARCHIVOS ------------------

def create_ini_files(cipher: Fernet, smtp_data):
    smtp_host, smtp_port, smtp_user, smtp_password, sender_email, recipients = smtp_data

    # Cifrar credenciales
    enc_user = cipher.encrypt(smtp_user.encode()).decode()
    enc_pass = cipher.encrypt(smtp_password.encode()).decode()

    resources_ini = textwrap.dedent("""\
    [PROD_DB_CRITICAS]
    descripcion = Base de datos crítica de producción
    ids = ocid1.dbsystem.oc1..aaaa ocid1.dbsystem.oc1..bbbb

    [QA_COMPUTE]
    descripcion = Servidores de QA para pruebas
    ids = ocid1.instance.oc1..xxxx ocid1.instance.oc1..yyyy
    """)

    compartments_ini = textwrap.dedent("""\
    [PROYECTO_FINANZAS]
    descripcion = Compartimentos del proyecto de Finanzas
    ids = ocid1.compartment.oc1..app
          ocid1.compartment.oc1..db
    """)

    settings_ini = textwrap.dedent(f"""\
    [EMAIL]
    smtp_host = {smtp_host}
    smtp_port = {smtp_port}
    smtp_user = {enc_user}
    smtp_password = {enc_pass}
    sender_email = {sender_email}
    default_recipients = {recipients}

    [GENERAL]
    default_output_dir = output
    timezone = America/Mexico_City
    """)

    (CONFIG_DIR / "resources.ini").write_text(resources_ini)
    (CONFIG_DIR / "compartments.ini").write_text(compartments_ini)
    (CONFIG_DIR / "settings.ini").write_text(settings_ini)

    print("✅ Archivos de configuración creados en config/")

# ------------------ MAIN ------------------

def main():
    key = load_key()
    cipher = Fernet(key)
    smtp_data = ask_smtp_data()
    create_ini_files(cipher, smtp_data)

if __name__ == "__main__":
    main()
