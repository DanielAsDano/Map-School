# MapSchool

**School Management & Location System** — A professional web application for managing educational spaces, schedules, and institutional announcements with real-time availability tracking.

## Features

- **Real-time Space Availability** — See which classrooms, labs, and offices are available right now, with auto-refresh every 60 seconds
- **Schedule Management** — Personal, group, and per-space weekly schedule views with a visual block calendar
- **Admin Panel** — Full CRUD for users, buildings, spaces, schedules (including CSV bulk upload), and notices
- **Role-Based Access** — Students, teachers, and admins each have tailored views and permissions
- **Notices System** — Urgent banners and feed cards with automatic polling updates
- **Applicant Guide** — Public pages for prospective students (programs, admission, campus info)
- **Authorized Registration** — Only pre-approved emails can create accounts

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Python 3.11+, Flask 3.x |
| Database | MySQL (PyMySQL driver) |
| ORM | Flask-SQLAlchemy |
| Auth | Flask-Login, Werkzeug |
| Forms | Flask-WTF, WTForms |
| Migrations | Flask-Migrate (Alembic) |
| Email | Flask-Mail |
| Frontend | Jinja2, Bootstrap 5, Vanilla JS |
| Config | python-dotenv |

## Guía de Configuración del Entorno (paso a paso)

Sigue estos pasos para poner en marcha MapSchool en tu máquina local.

---

### Paso 0 — Requisitos previos

Antes de empezar, asegúrate de tener instalado:

| Software | Versión mínima | Verificar con |
|----------|---------------|---------------|
| **Python** | 3.11+ | `python --version` o `py -3 --version` |
| **pip** | 21+ | `pip --version` |
| **Git** | cualquiera | `git --version` |
| **MySQL** *(opcional)* | 5.7+ / 8.x | `mysql --version` |

> **Nota:** Si no tienes MySQL instalado, puedes usar SQLite para desarrollo local sin instalar nada extra (ver Paso 3B).

---

### Paso 1 — Clonar el repositorio

```bash
git clone <repository-url>
cd MapSchool
```

---

### Paso 2 — Crear y activar el entorno virtual

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (CMD):**
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

> Si `python` no funciona en Windows, prueba con `py -3 -m venv venv`.

Una vez activado, verás `(venv)` al inicio de tu terminal.

**Instalar dependencias:**

```bash
pip install -r requirements.txt
```

---

### Paso 3A — Configurar base de datos MySQL (producción / recomendado)

1. Abre tu cliente MySQL y crea la base de datos:

```sql
CREATE DATABASE mapschool CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

2. (Opcional) Crea un usuario dedicado:

```sql
CREATE USER 'mapschool_user'@'localhost' IDENTIFIED BY 'tu_password_seguro';
GRANT ALL PRIVILEGES ON mapschool.* TO 'mapschool_user'@'localhost';
FLUSH PRIVILEGES;
```

3. Anota el usuario, contraseña y nombre de la base de datos para el siguiente paso.

### Paso 3B — Usar SQLite (alternativa rápida para desarrollo)

Si no tienes MySQL, puedes usar SQLite sin instalar nada extra. Solo necesitas configurar la variable `DATABASE_URL` en el archivo `.env` (ver Paso 4).

---

### Paso 4 — Configurar variables de entorno

1. Copia la plantilla de configuración:

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

2. Abre el archivo `.env` con tu editor y configura las siguientes variables:

```ini
# Cambia esto por una clave segura y única:
# Puedes generar una con: python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=tu-clave-secreta-aqui

# ── Base de datos ──
# Si usas MySQL (Paso 3A):
DATABASE_URL=mysql+pymysql://mapschool_user:tu_password@localhost/mapschool

# Si usas SQLite (Paso 3B):
# DATABASE_URL=sqlite:///mapschool.db

# ── Correo (opcional, solo para recuperación de contraseña) ──
# Si no lo necesitas ahora, déjalo vacío:
MAIL_USERNAME=
MAIL_PASSWORD=
```

> **⚠️ IMPORTANTE:** El archivo `.env` contiene credenciales sensibles. Nunca lo subas a GitHub — ya está incluido en el `.gitignore`.

---

### Paso 5 — Inicializar la base de datos

Ejecuta las migraciones para crear todas las tablas:

```bash
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

> Si obtienes un error de `flask: command not found`, asegúrate de que tu entorno virtual esté activado (Paso 2).

---

### Paso 6 — Cargar datos de prueba

El script `seed.py` crea usuarios, edificios, espacios, horarios y avisos de ejemplo:

```bash
python seed.py
```

Salida esperada:

```
Seeding database...
Seed complete!

Login credentials:
  Admin:    admin@mapschool.edu.mx / admin123
  Teacher:  teacher1@mapschool.edu.mx / teacher123
  Student:  student1@mapschool.edu.mx / student123 (Group 7A)
  ...
```

---

### Paso 7 — Ejecutar la aplicación

```bash
python run.py
```

Salida esperada:

```
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
```

Abre tu navegador en **http://localhost:5000** y listo.

---

### Verificación rápida

| Paso | Cómo verificar |
|------|---------------|
| Python instalado | `python --version` → `Python 3.11+` |
| Entorno virtual activo | Terminal muestra `(venv)` |
| Dependencias instaladas | `pip list` muestra Flask, SQLAlchemy, etc. |
| Base de datos creada | `flask db upgrade` sin errores |
| Datos de prueba | `python seed.py` → "Seed complete!" |
| App corriendo | Navegar a `http://localhost:5000/guide` muestra la página pública |
| Login funciona | Ingresar con `admin@mapschool.edu.mx` / `admin123` |

---

### Solución de problemas comunes

| Error | Causa probable | Solución |
|-------|---------------|----------|
| `python: command not found` | Python no está en el PATH | Usa `py -3` en Windows o instala Python desde python.org |
| `ModuleNotFoundError: flask` | Entorno virtual no activado | Ejecuta `.\venv\Scripts\activate` |
| `Access denied for user` | Credenciales MySQL incorrectas | Revisa `DATABASE_URL` en `.env` |
| `OperationalError: no such table` | Migraciones no ejecutadas | Ejecuta `flask db upgrade` |
| `Address already in use` | Puerto 5000 ocupado | Cierra la otra app o usa `python run.py` con otro puerto |

## Login Credentials (after seeding)

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@mapschool.edu.mx | admin123 |
| Teacher | teacher1@mapschool.edu.mx | teacher123 |
| Teacher | teacher2@mapschool.edu.mx | teacher123 |
| Student | student1@mapschool.edu.mx | student123 |
| Student | student2@mapschool.edu.mx | student123 |
| Student | student3@mapschool.edu.mx | student123 |

## CSV Schedule Upload Format

Upload schedules in bulk via the admin panel. CSV format:

```
space_nomenclature,day_of_week,start_time,end_time,subject,group,teacher_email
E1A01,0,07:00,09:00,Calculus I,7A,teacher1@mapschool.edu.mx
E1L01,1,09:00,11:00,Programming,7B,teacher2@mapschool.edu.mx
```

| Column | Description |
|--------|-------------|
| space_nomenclature | Unique space code (must exist) |
| day_of_week | 0=Monday, 1=Tuesday, ..., 4=Friday |
| start_time | HH:MM format (24h) |
| end_time | HH:MM format (24h) |
| subject | Class/course name |
| group | Group identifier |
| teacher_email | Teacher's email (must exist as user) |

## Role Permissions

| Feature | Student | Teacher | Admin |
|---------|---------|---------|-------|
| View spaces + availability | ✅ | ✅ | ✅ |
| View personal schedule | ✅ | ✅ | ✅ |
| View group schedule | ✅ | ✅ | ✅ |
| View space schedule | ✅ | ✅ | ✅ |
| View notices | ✅ | ✅ | ✅ |
| Manage users | ❌ | ❌ | ✅ |
| Manage buildings/spaces | ❌ | ❌ | ✅ |
| Manage schedules | ❌ | ❌ | ✅ |
| CSV upload | ❌ | ❌ | ✅ |
| Manage notices | ❌ | ❌ | ✅ |
| Authorize emails | ❌ | ❌ | ✅ |

## Project Structure

```
mapschool/
├── app/
│   ├── __init__.py           # App factory pattern
│   ├── extensions.py         # Flask extensions
│   ├── models.py             # SQLAlchemy models
│   ├── utils.py              # CSV parser, availability, tokens
│   ├── routes/               # Blueprint route modules
│   ├── forms/                # WTForms form classes
│   ├── templates/            # Jinja2 templates
│   └── static/               # CSS, JS, uploads
├── config.py                 # Configuration classes
├── run.py                    # Application entry point
├── seed.py                   # Sample data seeder
├── requirements.txt
├── .env.example
└── .gitignore
```

## License

This project is for educational purposes.
