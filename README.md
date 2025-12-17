# OCI Auto Reporter

CLI modular para generar reportes operativos de **Oracle Cloud Infrastructure (OCI)**.  
Incluye reporters de **Compartments, DB Backups, DB Systems e Instances**, con exportación a Excel, logs enriquecidos, progreso en consola y envío opcional por correo.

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

Antes de ejecutar cualquier reporter, asegúrate de tener configurado el **SDK de OCI**.  
Ejecuta el siguiente comando para crear el archivo de configuración `~/.oci/config` con tus credenciales:

```bash
oci setup config
```

Este archivo es el que utiliza el SDK para autenticarse contra OCI.

Luego, corre el script `init.py` para preparar la configuración interna del proyecto:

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
│  ├─ dbsystem_cmd.py
│  ├─ instances_storage_cmd.py
│  ├─ instances_backups_cmd.py
│  ├─ instances_general_cmd.py
│  ├─ __init__.py
├─ reporters/
│  ├─ db_backup.py
│  ├─ compartment_reporter.py
│  ├─ dbsystem_reporter.py
│  ├─ instances_storage.py
│  ├─ instances_backups.py
│  ├─ instances_general.py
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
├─ docs/
│  ├─ README.md   ← Guías y explicación detallada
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

- **DB Systems**:

  ```bash
  python main.py dbsystem ids QA_DBSYSTEMS
  python main.py dbsystem compartment PROYECTO_FINANZAS
  python main.py dbsystem tenancy TENANCY
  ```

- **Instances (General, Storage, Backups)**:

  ```bash
  python main.py instances general tenancy TENANCY
  python main.py instances storage compartment PROYECTO_FINANZAS
  python main.py instances backups ids QA_INSTANCES
  ```

---

## 📖 Documentación

Las guías completas de uso y configuración están en [`docs/README.md`](docs/README.md).
Ahí encontrarás ejemplos detallados, explicación de cada reporter y buenas prácticas de operación.

---

## 🤝 Contribución

Si quieres colaborar mejorando el código, agregando nuevos reporters o corrigiendo errores, revisa la guía de contribución en [`CONTRIBUTING.md`](CONTRIBUTING.md).
Ahí encontrarás instrucciones para instalar, configurar, dar formato al código y enviar Pull Requests.

---

## 📝 Licencia

MIT License

---
