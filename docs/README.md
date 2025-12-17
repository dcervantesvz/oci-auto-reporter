# 📂 Documentación

Bienvenido a la documentación de **OCI Auto Reporter**.  
Aquí encontrarás guías para instalar, configurar y usar los distintos reporters disponibles.

---

## 📘 Guías principales

- 📖 [Guía de Uso (USAGE_GUIDE.md)](USAGE_GUIDE.md)  
  Explica los comandos disponibles (`compartments`, `db_backup`, `dbsystem`, `instances`), parámetros y ejemplos de ejecución.

- ⚙️ [Guía de Configuración (CONFIG_GUIDE.md)](CONFIG_GUIDE.md)  
  Describe el formato y propósito de los archivos `settings.ini`, `resources.ini` y `compartments.ini`.

---

## 📊 Reporters disponibles

- **Compartments** → Inventario de compartimentos.
- **DB Backups** → Respaldo de bases de datos.
- **DB Systems** → Inventario de sistemas de base de datos.
- **Instances General** → Inventario general de instancias (shape, imagen, red, tags).
- **Instances Storage** → Volúmenes asociados a instancias y sus políticas de backup.
- **Instances Backups** → Últimos respaldos de volúmenes de instancias y políticas asociadas.

---

## 📖 Más información

Cada reporter tiene ejemplos detallados en la [Guía de Uso](USAGE_GUIDE.md).  
Para configuración inicial, revisa la [Guía de Configuración](CONFIG_GUIDE.md).
