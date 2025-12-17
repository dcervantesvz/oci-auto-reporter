# 📜 Changelog

Todas las versiones y cambios relevantes de **OCI Auto Reporter**.

---

## [v1.0.0] - 2025-12-17

### Added

- Reporter de Compartments con exportación a Excel y envío por correo.
- Reporter de DB Backups (ids, compartment, tenancy).
- Reporter de DB Systems (inventario completo).
- Reporter de Instances:
  - General (shape, imagen, red, tags, metadata).
  - Storage (volúmenes y políticas de backup).
  - Backups (últimos respaldos de volúmenes).
- Documentación inicial en `docs/README.md` y `docs/USER_GUIDE.md`.
- Configuración interactiva (`init.py`) para SMTP y claves cifradas.

### Infrastructure

- CI/CD con GitHub Actions (lint, typing, tests).
- Licencia MIT.
