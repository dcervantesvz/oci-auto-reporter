# Guía de colaboración en OCI Auto Reporter

Gracias por tu interés en mejorar **OCI Auto Reporter** 🚀.  
Este proyecto busca ser modular, seguro y fácil de mantener, por lo que toda contribución es bienvenida.

---

## 🛠️ Cómo empezar

1. **Haz un fork** del repositorio en tu cuenta de GitHub.
2. **Clona tu fork** localmente:

   ```bash
   git clone https://github.com/tu-usuario/oci-auto-reporter.git
   cd oci-auto-reporter
   ```

3. **Crea un entorno virtual** y activa:

   ```bash
   python -m venv .venv
   source .venv/bin/activate    # Linux/macOS
   .venv\Scripts\activate       # Windows
   ```

4. **Instala dependencias**:

   ```bash
   pip install -r requirements.txt
   ```

5. **Configura OCI**:

   ```bash
   oci setup config
   ```

   Esto generará `~/.oci/config` con tus credenciales de acceso.

6. **Inicializa el proyecto**:

   ```bash
   python init.py
   ```

---

## 📦 Flujo de trabajo recomendado

- Crea una rama para tu cambio:

  ```bash
  git checkout -b feature/nombre-de-tu-feature
  ```

- Haz commits pequeños y claros:

  ```bash
  git commit -m "Agregado reporter de Instances General"
  ```

---

## 📑 Estilo de código

- Usa **tipado estático** (`typing`) en todas las funciones.
- Sigue **PEP8** y formatea con `black`.
- Los reporters deben:
  - Definir `headers()`.
  - Implementar `fetch(scope, target)`.
  - Incluir `summary()` con métricas.
- Los comandos deben:
  - Validar `scope` y `target`.
  - Centralizar ejecución en `_run_*`.
  - Exportar a Excel y opcionalmente enviar correo.

---

## 📬 Pull Requests

1. Haz un **PR** desde tu rama hacia `develop`.
2. Describe claramente el cambio y su propósito.
3. Incluye ejemplos de uso si agregaste un nuevo reporter o comando.
4. Espera revisión: se verificará estilo, seguridad y consistencia.

---

## 📖 Documentación

- Toda nueva funcionalidad debe incluir explicación en [`docs/README.md`](docs/README.md).
- Si agregas un reporter, documenta:
  - Campos exportados.
  - Ejemplo de ejecución.
  - Casos de uso.

---

## 🤝 Código de conducta

- Sé respetuoso y constructivo en discusiones.
- No subas credenciales ni claves privadas.
- Usa issues para reportar bugs o proponer mejoras.

---

¡Gracias por colaborar! 🎉

---
