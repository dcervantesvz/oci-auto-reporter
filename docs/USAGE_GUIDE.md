# Manual de Usuario - OCI Auto Reporter

Este manual describe los comandos disponibles en el CLI y los resultados que generan.

---

## 📑 Índice

- [Tabla comparativa](#tabla-comparativa-de-comandos)
- [DB Backups](#comando-db-backups)
- [Compartments](#comando-compartments)
- [DB Systems](#comando-db-systems)
- [Instances General](#comando-instances-general)
- [Instances Storage](#comando-instances-storage)
- [Instances Backups](#comando-instances-backups)
- [Notas finales](#notas-finales)

---

## 📋 Tabla comparativa de comandos

| Comando                                             | Parámetros principales                                                           | Resultado                                                             |
| --------------------------------------------------- | -------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| `python main.py db_backup ids <target>`             | `<target>`: sección en `resources.ini`. Opcionales: `--output`, `--send-mail`    | Reporte de backups de DB Systems filtrados por IDs                    |
| `python main.py db_backup compartment <target>`     | `<target>`: sección en `compartments.ini`. Opcionales: `--output`, `--send-mail` | Reporte de backups de DB Systems filtrados por compartimento          |
| `python main.py db_backup tenancy TENANCY`          | `TENANCY` fijo. Opcionales: `--output`, `--send-mail`                            | Reporte de backups de todos los DB Systems en la tenancy              |
| `python main.py dbsystem ids <target>`              | `<target>`: sección en `resources.ini`. Opcionales: `--output`, `--send-mail`    | Reporte de inventario de DB Systems filtrados por IDs                 |
| `python main.py dbsystem compartment <target>`      | `<target>`: sección en `compartments.ini`. Opcionales: `--output`, `--send-mail` | Reporte de inventario de DB Systems filtrados por compartimento       |
| `python main.py dbsystem tenancy TENANCY`           | `TENANCY` fijo. Opcionales: `--output`, `--send-mail`                            | Reporte de inventario de todos los DB Systems en la tenancy           |
| `python main.py instances <scope> <target>`         | `scope`: ids/compartment/tenancy. `target` según scope. Opcional: `--output`     | Reporte general de instancias (shape, imagen, red, tags, metadata)    |
| `python main.py instances_storage <scope> <target>` | `scope`: ids/compartment/tenancy. `target` según scope. Opcional: `--output`     | Reporte de volúmenes asociados a instancias y sus políticas de backup |
| `python main.py instances_backups <scope> <target>` | `scope`: ids/compartment/tenancy. `target` según scope. Opcional: `--output`     | Reporte de últimos backups de volúmenes de instancias y políticas     |
| `python main.py compartments`                       | Opcionales: `--output`, `--send-mail`                                            | Reporte de todos los compartments y subcompartments accesibles        |

---

## 📊 Comando: DB Backups

### Implementación: DB Backups

```bash
python main.py db_backup <scope> <target> [--output <ruta>] [--send-mail] [--cleanup]

```

### Ejemplos: DB Backups

```bash
python main.py db_backup ids QA_DBSYSTEMS
python main.py db_backup compartment PROYECTO_FINANZAS
python main.py db_backup tenancy TENANCY

```

### Resultados esperados: DB Backups

- **Excel** con información de backups de DB Systems.
- **Logs** en consola y en `output/logs/db_backup_summary.log`.
- **Resumen** con totales de procesados, éxitos, advertencias y errores.

---

## 📂 Comando: Compartments

### Implementación: Compartments

```bash
python main.py compartments [--output <ruta>] [--send-mail] [--cleanup]

```

### Ejemplo: Compartments

```bash
python main.py compartments --output output/compartments.xlsx --send-mail

```

### Resultados esperados: Compartments

- **Excel** con información de compartments y subcompartments accesibles.
- **Logs** en consola y en `output/logs/compartments_summary.log`.
- **Resumen** con totales de procesados y errores.

---

## 🗄️ Comando: DB Systems

### Implementación: DB Systems

```bash
python main.py dbsystem <scope> <target> [--output <ruta>] [--send-mail] [--cleanup]

```

### Ejemplos: DB Systems

```bash
python main.py dbsystem ids QA_DBSYSTEMS
python main.py dbsystem compartment PROYECTO_FINANZAS
python main.py dbsystem tenancy TENANCY

```

### Resultados esperados: DB Systems

- **Excel** con inventario de DB Systems (nombre, shape, versión, estado, etc.).
- **Logs** en consola y en `output/logs/dbsystem_summary.log`.

---

## 💻 Comando: Instances General

### Implementación: Instances General

```bash
python main.py instances <scope> <target> [--output <ruta>] [--send-mail] [--cleanup]

```

### Ejemplos: Instances General

```bash
python main.py instances ids QA_INSTANCES
python main.py instances compartment PROYECTO_FINANZAS
python main.py instances tenancy TENANCY

```

### Resultados esperados: Instances General

- **Excel** con inventario de instancias: nombre, OCID, compartment, región, AD/FD, shape, OCPUs, memoria, imagen, OS, IPs, tags y metadata.
- **Logs** en consola y en `output/logs/instances_general_summary.log`.

---

## 💾 Comando: Instances Storage

### Implementación: Instances Storage

```bash
python main.py instances_storage <scope> <target> [--output <ruta>] [--send-mail] [--cleanup]

```

### Ejemplos: Instances Storage

```bash
python main.py instances_storage ids QA_INSTANCES
python main.py instances_storage compartment PROYECTO_FINANZAS
python main.py instances_storage tenancy TENANCY

```

### Resultados esperados: Instances Storage

- **Excel** con volúmenes asociados a instancias (boot/block), tamaño y políticas de backup aplicadas.
- **Logs** en consola y en `output/logs/instances_storage_summary.log`.

---

## 🔐 Comando: Instances Backups

### Implementación: Instances Backups

```bash
python main.py instances_backups <scope> <target> [--output <ruta>] [--send-mail] [--cleanup]

```

### Ejemplos: Instances Backups

```bash
python main.py instances_backups ids QA_INSTANCES
python main.py instances_backups compartment PROYECTO_FINANZAS
python main.py instances_backups tenancy TENANCY

```

### Resultados esperados: Instances Backups

- **Excel** con últimos backups de volúmenes: nombre del backup, estado, tipo, fecha de creación y política asociada.
- **Logs** en consola y en `output/logs/instances_backups_summary.log`.

---

## 📌 Notas finales

- Los comandos generan siempre un **Excel** y un **log acumulativo**.
- El flag `--send-mail` es opcional y solo envía el reporte si la configuración SMTP está disponible.
- El flag `--cleanup` es opcional y elimina el archivo Excel tras la ejecución.
- Los IDs en `resources.ini` y `compartments.ini` pueden escribirse en una sola línea separados por espacios o comas, o en varias líneas indentadas.
