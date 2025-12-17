# 📂 CONFIG_GUIDE.md (explicación de archivos de configuración)

## Guía de Configuración - OCI Auto Reporter

Este documento explica el propósito y formato de los archivos de configuración:  
`settings.ini`, `resources.ini` y `compartments.ini`.

## ⚙️ settings.ini

Contiene la configuración general del sistema, incluyendo credenciales de correo (cifradas).

### Ejemplo

```ini
[EMAIL]
smtp_host = smtp.tu-servidor.com
smtp_port = 587
smtp_user = <usuario cifrado>
smtp_password = <contraseña cifrada>
sender_email = reporter@tu-org.com
default_recipients = admin@tu-org.com, ops@tu-org.com
smtp_user y smtp_password se guardan cifrados con la clave en config/.key.

default_recipients puede contener múltiples correos separados por comas.
```

## 📂 resources.ini

Define grupos de IDs de recursos (ej. DB Systems) que se usarán en el scope ids.

### Ejemplo

```ini
[QA_DBSYSTEMS]
descripcion = Sistemas de base de datos de QA
ids =
    ocid1.dbsystem.oc1..aaaa,
    ocid1.dbsystem.oc1..bbbb,
    ocid1.dbsystem.oc1..cccc
    descripcion: texto libre para documentar el grupo.
```

ids: lista de OCIDs.

descripcion: texto libre para documentar el grupo.

Se pueden separar por espacios, comas o escribir en líneas indentadas.

⚠️ Si usas saltos de línea, recuerda indentar las líneas para que ConfigParser las reconozca como parte del mismo valor.

## 📂 compartments.ini

Define grupos de compartments que se usarán en el scope compartment.

### Ejemplo

```ini
[PROYECTO_FINANZAS]
descripcion = Compartimentos del proyecto de Finanzas
ids =
    ocid1.compartment.oc1..app,
    ocid1.compartment.oc1..db,
    ocid1.compartment.oc1..xyz
```

descripcion: texto libre para documentar el grupo.

ids: lista de OCIDs de compartimentos.

Igual que en resources.ini, admite espacios, comas o saltos de línea indentados.

## 📌 Notas

Todos los archivos .ini deben estar en la carpeta config/.

La clave de cifrado está en config/.key (⚠️ no subir a git).

Si falta algún archivo, el CLI mostrará un error al inicializar ConfigLoader.

---
