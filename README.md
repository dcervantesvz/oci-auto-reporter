Aquí tienes el contenido en formato Markdown listo para copiar, estructurado con los encabezados y bloques de código que solicitaste:

````markdown
# OCI Auto Reporter

CLI modular para generar reportes operativos de Oracle Cloud Infrastructure (OCI). Incluye reporter de DB Backups con exportación a Excel, logs enriquecidos, progreso en consola y envío opcional por correo.

---

## 🚀 Instalación

1. Clona el repositorio:
   ```bash
   git clone [https://github.com/tu-org/oci-auto-reporter.git](https://github.com/tu-org/oci-auto-reporter.git)
   cd oci-auto-reporter
   ```
````

2.  (Opcional) Crea y activa un entorno virtual:

    ```bash
    python -m venv .venv
    source .venv/bin/activate         # Linux/macOS
    .venv\Scripts\activate            # Windows
    ```

3.  Instala dependencias:

    ```bash
    pip install -r requirements.txt
    ```

## 🔧 Inicialización del entorno

Antes de ejecutar reportes, corre el script `init.py` para preparar la configuración:

```bash
python init.py
```

Este script:

- Genera una clave de cifrado en `config/.key` (⚠️ **no subir a git**).
- Pide datos SMTP de forma interactiva (host, puerto, usuario, contraseña, remitente, destinatarios).
- Cifra las credenciales y las guarda en `config/settings.ini`.
- Crea archivos de ejemplo `config/resources.ini` y `config/compartments.ini`.

Después de esto tu entorno queda listo para ejecutar reportes.

## 📦 Uso

Comando principal:

```bash
python main.py db_backup run <scope> <target> [--output <ruta>] [--send-mail]
```

### Parámetros

| Parámetro     | Valores                       | Descripción                                                                     |
| :------------ | :---------------------------- | :------------------------------------------------------------------------------ | --------- | ----------------------------------------------- |
| `scope`       | `ids`                         | `compartment`                                                                   | `tenancy` | Define el alcance de la búsqueda de DB Systems. |
| `target`      | Nombre de sección o `TENANCY` | Nombre de sección en `resources.ini`/`compartments.ini` o el literal `TENANCY`. |
| `--output`    | `<ruta>`                      | Ruta del archivo Excel (por defecto `output/db_backup.xlsx`).                   |
| `--send-mail` | (Flag)                        | Envía el reporte por correo tras generar el Excel.                              |

### Ejemplos

```bash
# Por IDs definidos en resources.ini
python main.py db_backup run ids QA_DBSYSTEMS

# Por compartimentos definidos en compartments.ini
python main.py db_backup run compartment PRODUCCION

# Por toda la tenancy, guarda en una ruta específica y envía el correo
python main.py db_backup run tenancy TENANCY --output output/prod_db_backup.xlsx --send-mail
```

## 📊 Qué genera

### Archivo Excel con columnas:

- `compartment_name`
- `dbsystem_name`
- `database_name`
- `backup_name`
- `backup_state`
- `backup_type`
- `backup_time_created_utc`
- `backup_time_created_mexico`

### Logs:

- **Consola:** Con progreso y mensajes amigables (gracias a Rich y TQDM).
- **Archivo completo:** `output/logs/app_full.log`.
- **Resumen acumulativo:** `output/logs/db_backup_summary.log`.

## ✨ Características clave

- Validación de `scope` con mensaje claro si es inválido.
- Progreso visible en consola con barra (`tqdm`) y logs por cada DB System.
- Fechas en dos formatos: UTC y zona local (`America/Mexico_City`).
- Manejo de errores con mensajes amigables en consola y detalle técnico en logs.
- Resumen final con métricas: procesados, éxitos, advertencias, errores.
- Envío opcional de correo con el Excel adjunto.

## 📧 Configuración de correo

Ejemplo de sección SMTP en tu configuración (generada por `init.py`):

```ini
[EMAIL]
smtp_host = smtp.tu-servidor.com
smtp_port = 587
smtp_user = <usuario cifrado>
smtp_password = <contraseña cifrada>
sender_email = reporter@tu-org.com
default_recipients = admin@tu-org.com, ops@tu-org.com
```

## 🛠️ Solución de problemas

- **Scope inválido:** usa `ids`, `compartment` o `tenancy`.
- **No se pudo guardar el Excel:** verifica permisos de escritura y que el archivo no esté abierto.
- **Error enviando correo:** revisa credenciales SMTP y conectividad.
- **Cero DB Systems:** valida `resources.ini`/`compartments.ini` y permisos del perfil OCI.

## 📈 Roadmap

- Reporters adicionales: `Compute`, `Usuarios`, `Buckets`.
- Exportación en CSV/JSON.
- Integración con `cron jobs` y OCI Functions.
- Notificaciones en Slack/Teams.

## 📝 Licencia

MIT License

```

```
