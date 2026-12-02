# Student Manager — Instrucciones

Aplicación web en Flask + SQLite para gestionar estudiantes universitarios:
cuentas de usuario, estudiantes (nombre, apellido, cédula, email, carrera, semestre),
búsqueda, filtros y archivos (fotos o PDF) por estudiante.

## Requisitos

- **Python 3.9 o superior.** Compruébalo con `python3 --version` (en Windows: `python --version`).
  Si no lo tienes, descárgalo de https://www.python.org/downloads/ — en Windows marca
  **"Add Python to PATH"** durante la instalación.
- **Internet en el navegador** (el diseño Bootstrap se carga desde internet).

## Descargar el proyecto

Elige una opción:

- **Con git:**

  ```bash
  git clone https://github.com/jenner2004/aplicacion-para-investigacion.git
  ```

  Se crea la carpeta `aplicacion-para-investigacion`.
- **Sin git:** en https://github.com/jenner2004/aplicacion-para-investigacion pulsa
  **Code → Download ZIP** y descomprímelo. La carpeta se llama `aplicacion-para-investigacion-main`.

## Instalación (una sola vez)

Abre una terminal **dentro de la carpeta del proyecto** (la que contiene `app.py`). Por ejemplo:

```bash
cd aplicacion-para-investigacion
```

**1. Crear el entorno virtual**

```bash
python3 -m venv venv
```

En Windows: `python -m venv venv`

**2. Activarlo** (cada vez que abras una terminal nueva)

- Linux / macOS: `source venv/bin/activate`
- Windows (PowerShell): `venv\Scripts\Activate.ps1`
- Windows (Símbolo del sistema): `venv\Scripts\activate.bat`

La línea de la terminal empezará con `(venv)`.

**3. Instalar las dependencias**

```bash
pip install -r requirements.txt
```

**4. Crear la base de datos con 6 estudiantes de ejemplo** (opcional; si no lo haces, se crea vacía al arrancar)

```bash
flask --app app init-db --seed
```

> ⚠️ `init-db` borra todo (estudiantes, cuentas y archivos). Úsalo solo al instalar o para empezar de cero.

## Ejecutar

**5. Arrancar el servidor**

```bash
flask --app app run --debug
```

**6.** Abre **http://127.0.0.1:5000** en el navegador, pulsa **Register** para crear tu cuenta e inicia sesión.

Para detenerlo: `Ctrl+C`. Para volver a abrirlo otro día, repite solo los pasos **2** y **5**.

## Dónde se guardan los datos

- Base de datos: `instance/students.db`
- Archivos subidos: `instance/uploads/`

Haz copia de la carpeta `instance/` para no perder nada.

## Problemas frecuentes

| Problema | Solución |
|---|---|
| `flask: command not found` / `"flask" no se reconoce` | El entorno virtual no está activo: repite el paso 2. |
| PowerShell dice que la ejecución de scripts está deshabilitada | Ejecuta una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, o usa el Símbolo del sistema. |
| `python` no se reconoce (Windows) | Reinstala Python marcando "Add Python to PATH", o usa `py -m venv venv`. |
| `Address already in use` | El puerto 5000 está ocupado: añade `--port 5050` y abre http://127.0.0.1:5050. |
| La página se ve sin estilos | El navegador no tiene acceso a internet (cdn.jsdelivr.net). |

Para ponerla en un servidor para otros usuarios (clave secreta, Waitress, HTTPS), mira la sección
"Running for real users" del `README.md`.
