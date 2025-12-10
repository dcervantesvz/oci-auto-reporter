#!/usr/bin/env python3
from pathlib import Path
import textwrap
from cryptography.fernet import Fernet
import getpass
import re

CONFIG_DIR = Path("config")
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

KEY_FILE = Path("config/.key")
RESOURCES_FILE = CONFIG_DIR / "resources.ini"
COMPARTMENTS_FILE = CONFIG_DIR / "compartments.ini"
SETTINGS_FILE = CONFIG_DIR / "settings.ini"

# ------------------ VALIDADORES ------------------

def validar_correo(correo: str) -> bool:
    """Valida el formato de un correo electrónico."""
    patron = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return re.match(patron, correo) is not None

def validar_puerto(puerto: str) -> bool:
    """Valida si la cadena es un puerto TCP/UDP válido."""
    return puerto.isdigit() and 1 <= int(puerto) <= 65535

def validar_lista_correos(lista: str) -> bool:
    """Valida que una cadena contenga correos válidos separados por comas."""
    # Permite cadenas vacías (si el usuario no introduce destinatarios por defecto)
    if not lista.strip():
        return True
    correos = [c.strip() for c in lista.split(",") if c.strip()]
    return all(validar_correo(c) for c in correos)

# ------------------ CIFRADO ------------------

def generate_key():
    """Genera una nueva clave Fernet y la guarda en .key."""
    key = Fernet.generate_key()
    KEY_FILE.write_bytes(key)
    print(f"Clave de cifrado generada en {KEY_FILE} (no subir a git!)")
    return key

def load_key():
    """Carga la clave Fernet existente o genera una nueva."""
    if KEY_FILE.exists():
        return KEY_FILE.read_bytes()
    return generate_key()

# ------------------ INPUT INTERACTIVO ------------------

def ask_smtp_data():
    """Solicita interactivamente los datos de configuración SMTP al usuario."""
    print("\n=== Configuración SMTP ===")
    smtp_host = input("SMTP Host: ").strip()

    while True:
        smtp_port = input("SMTP Port [587]: ").strip() or "587"
        if validar_puerto(smtp_port):
            break
        print("Error: Puerto inválido. Debe ser un número entre 1 y 65535.")

    # Nota: getpass oculta la entrada para la contraseña
    smtp_user = input("SMTP Usuario (OCID o email): ").strip()
    smtp_password = getpass.getpass("SMTP Password (se cifrará): ").strip()

    while True:
        sender_email = input("Correo remitente: ").strip()
        if validar_correo(sender_email):
            break
        print("Error: Correo inválido. Intenta de nuevo.")

    while True:
        recipients = input("Destinatarios por defecto (coma separados) [Opcional]: ").strip()
        if validar_lista_correos(recipients):
            break
        print("Error: Lista inválida. Asegúrate de separar por comas y usar correos válidos.")

    return smtp_host, smtp_port, smtp_user, smtp_password, sender_email, recipients

# ------------------ CREACIÓN DE ARCHIVOS ------------------

def create_ini_files(cipher: Fernet, smtp_data):
    """
    Crea o actualiza los archivos .ini en config/.
    resources.ini y compartments.ini solo se crean si no existen.
    settings.ini siempre se crea/sobrescribe.
    """
    smtp_host, smtp_port, smtp_user, smtp_password, sender_email, recipients = smtp_data
    
    # 1. Cifrar credenciales para settings.ini
    enc_user = cipher.encrypt(smtp_user.encode()).decode()
    enc_pass = cipher.encrypt(smtp_password.encode()).decode()

    # 2. Crear settings.ini (siempre se sobrescribe)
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
    # Ejemplo de zona horaria: puedes ajustarla
    timezone = America/Mexico_City
    """)
    SETTINGS_FILE.write_text(settings_ini)
    print(f"Éxito: Archivo '{SETTINGS_FILE.name}' actualizado/creado.")


    # 3. Crear resources.ini (solo si no existe)
    if not RESOURCES_FILE.exists():
        resources_ini = textwrap.dedent("""\
        [PROD_DB_CRITICAS]
        descripcion = Base de datos crítica de producción
        ids = ocid1.dbsystem.oc1..aaaa ocid1.dbsystem.oc1..bbbb

        [QA_COMPUTE]
        descripcion = Servidores de QA para pruebas
        ids = ocid1.instance.oc1..xxxx ocid1.instance.oc1..yyyy
        """)
        RESOURCES_FILE.write_text(resources_ini)
        print(f"Éxito: Archivo '{RESOURCES_FILE.name}' creado con ejemplos.")
    else:
        print(f"Información: Archivo '{RESOURCES_FILE.name}' ya existe. No se sobrescribió.")


    # 4. Crear compartments.ini (solo si no existe)
    if not COMPARTMENTS_FILE.exists():
        compartments_ini = textwrap.dedent("""\
        [PROYECTO_FINANZAS]
        descripcion = Compartimentos del proyecto de Finanzas
        ids = ocid1.compartment.oc1..app
              ocid1.compartment.oc1..db
        """)
        COMPARTMENTS_FILE.write_text(compartments_ini)
        print(f"Éxito: Archivo '{COMPARTMENTS_FILE.name}' creado con ejemplos.")
    else:
        print(f"Información: Archivo '{COMPARTMENTS_FILE.name}' ya existe. No se sobrescribió.")

    print("\nConfiguración finalizada en el directorio 'config/'.")

# ------------------ MAIN ------------------

def main():
    """Función principal del script de configuración."""
    print("--- OCI Auto Reporter Setup ---")
    key = load_key()
    cipher = Fernet(key)
    smtp_data = ask_smtp_data()
    create_ini_files(cipher, smtp_data)

if __name__ == "__main__":
    main()