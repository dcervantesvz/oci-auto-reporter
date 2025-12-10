## 📂 README.md (para el repositorio)

# OCI Auto Reporter

CLI modular para generar reportes operativos de Oracle Cloud Infrastructure (OCI).  
Incluye reporter de DB Backups y Compartments, con exportación a Excel, logs enriquecidos, progreso en consola y envío opcional por correo.

---

## 🚀 Instalación

1. Clona el repositorio:

   ```bash
   git clone https://github.com/tu-org/oci-auto-reporter.git
   cd oci-auto-reporter
   ```

2. (Opcional) Crea y activa un entorno virtual:

   ```bash
   python -m venv .venv
   source .venv/bin/activate    # Linux/macOS
   .venv\Scripts\activate       # Windows
   ```

3. Instala dependencias:
   ```bash
   pip install -r requirements.txt
   ```

---

## 🔧 Inicialización del entorno

Antes de ejecutar reportes, corre el script `init.py` para preparar la configuración:

```bash
python init.py
```

Este script:

- Genera una clave de cifrado en `config/.key` (⚠️ no subir a git).
- Pide datos SMTP de forma interactiva.
- Cifra credenciales y las guarda en `config/settings.ini`.
- Crea archivos de ejemplo `config/resources.ini` y `config/compartments.ini`.

---

## 📂 Estructura del proyecto

```text
oci-auto-reporter/
├─ main.py
├─ commands/
│  ├─ db_backup_cmd.py
│  ├─ compartments_cmd.py
│  ├─ __init__.py
├─ reporters/
│  ├─ db_backup.py
│  ├─ compartment_reporter.py
├─ core/
│  ├─ logger.py
│  ├─ excel_exporter.py
│  ├─ email_client.py
├─ utils/
│  ├─ config_loader.py
├─ config/
│  ├─ settings.ini
│  ├─ resources.ini
│  ├─ compartments.ini
│  ├─ .key
├─ output/
│  ├─ logs/
```

---

## 📦 Uso rápido

- **Compartments**:

  ```bash
  python main.py compartments --output output/compartments.xlsx --send-mail
  ```

- **DB Backups**:
  ```bash
  python main.py db_backup ids QA_DBSYSTEMS
  python main.py db_backup compartment PROYECTO_FINANZAS
  python main.py db_backup tenancy TENANCY
  ```

---

## 📝 Licencia

MIT License
