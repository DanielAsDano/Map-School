# MapSchool — Documentación Técnica

## 1. Descripción General

**MapSchool** es una aplicación web de gestión escolar y localización de espacios educativos. Permite a estudiantes, profesores y administradores consultar la disponibilidad en tiempo real de aulas, laboratorios y oficinas, gestionar horarios académicos y publicar avisos institucionales.

- **Tipo**: Aplicación web monolítica (server-side rendering)
- **Patrón**: Application Factory (Flask)
- **Arquitectura**: MVC con Blueprints
- **Base de datos**: MySQL (producción) / SQLite (desarrollo)

---

## 2. Stack Tecnológico

| Capa | Tecnología | Versión |
|------|-----------|---------|
| Lenguaje | Python | 3.11+ |
| Framework web | Flask | 3.1.x |
| ORM | Flask-SQLAlchemy (SQLAlchemy 2.x) | 3.1.x |
| Migraciones | Flask-Migrate (Alembic) | 4.1.x |
| Autenticación | Flask-Login | 0.6.x |
| Formularios | Flask-WTF + WTForms | 1.2.x |
| Correo | Flask-Mail | 0.10.x |
| Driver BD | PyMySQL | 1.1.x |
| Tokens | itsdangerous | 2.2.x |
| Hashing | Werkzeug (pbkdf2) | 3.1.x |
| Frontend | Jinja2 + Bootstrap 5.3 + Vanilla JS | — |
| Tipografía | Google Fonts (Inter) | — |

---

## 3. Estructura del Proyecto

```
mapschool/
├── app/
│   ├── __init__.py           # Factory: create_app()
│   ├── extensions.py         # Instancias de extensiones Flask
│   ├── models.py             # 6 modelos SQLAlchemy
│   ├── utils.py              # CSV parser, disponibilidad, tokens
│   ├── forms/
│   │   ├── __init__.py
│   │   ├── auth_forms.py     # LoginForm, RegisterForm, etc.
│   │   └── admin_forms.py    # CRUD forms para admin
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py           # Blueprint: auth
│   │   ├── admin.py          # Blueprint: admin
│   │   ├── spaces.py         # Blueprint: spaces
│   │   ├── schedules.py      # Blueprint: schedules
│   │   ├── notices.py        # Blueprint: notices
│   │   └── applicant.py      # Blueprint: applicant
│   ├── templates/
│   │   ├── base.html                # HTML base con Bootstrap 5
│   │   ├── layout_sidebar.html      # Layout autenticado (sidebar)
│   │   ├── layout_public.html       # Layout público (navbar)
│   │   ├── errors/                  # 403, 404, 500
│   │   ├── auth/                    # login, register, reset
│   │   ├── admin/                   # panel completo de admin
│   │   ├── spaces/                  # tabla de espacios
│   │   ├── schedules/               # vistas de horarios + macro grid
│   │   ├── notices/                 # dashboard con avisos
│   │   └── applicant/               # guía pública
│   └── static/
│       ├── css/main.css             # Sistema de diseño personalizado
│       ├── js/main.js               # Polling, modales, filtros
│       └── uploads/.gitkeep
├── config.py                 # Clases de configuración
├── run.py                    # Punto de entrada
├── seed.py                   # Script de datos de prueba
├── requirements.txt          # Dependencias con versiones fijadas
├── .env.example              # Plantilla de variables de entorno
├── .gitignore                # Archivos excluidos de Git
└── README.md                 # Instrucciones de setup
```

---

## 4. Modelos de Base de Datos

### 4.1 Diagrama Entidad-Relación

```
┌──────────────────┐     ┌──────────────────┐
│ AuthorizedEmail   │     │     User          │
├──────────────────┤     ├──────────────────┤
│ id (PK)          │     │ id (PK)          │
│ email (UNIQUE)   │     │ first_name       │
│ created_at       │     │ last_name        │
│ created_by_id ───┼────►│ email (UNIQUE)   │
└──────────────────┘     │ password_hash    │
                         │ role (ENUM)      │
                         │ status (ENUM)    │
                         │ student_code     │
                         │ group_name       │
                         │ created_at       │
                         │ updated_at       │
                         └───────┬──────────┘
                                 │
                    ┌────────────┼────────────┐
                    │            │            │
                    ▼            ▼            ▼
           ┌──────────┐  ┌──────────┐  ┌──────────┐
           │ Schedule  │  │  Notice  │  │(teaches) │
           │teacher_id │  │author_id │  └──────────┘
           └─────┬─────┘  └──────────┘
                 │
                 ▼
           ┌──────────────────┐     ┌──────────────────┐
           │     Space        │     │    Building       │
           ├──────────────────┤     ├──────────────────┤
           │ id (PK)          │     │ id (PK)          │
           │ name             │     │ name             │
           │ nomenclature(UQ) │     │ number           │
           │ building_id ─────┼────►│ description      │
           │ floor            │     │ floor_count      │
           │ type (ENUM)      │     └──────────────────┘
           │ description      │
           │ photo_url        │
           │ location_hint    │
           └──────────────────┘
```

### 4.2 Detalle de Modelos

#### `User`
| Campo | Tipo | Restricciones |
|-------|------|--------------|
| id | Integer | PK, auto-increment |
| first_name | String(100) | NOT NULL |
| last_name | String(100) | NOT NULL |
| email | String(255) | UNIQUE, NOT NULL, INDEX |
| password_hash | String(255) | NOT NULL (Werkzeug pbkdf2) |
| role | Enum | `student`, `teacher`, `admin` |
| status | Enum | `active`, `inactive`, `deleted` |
| student_code | String(50) | nullable |
| group_name | String(50) | nullable |
| created_at | DateTime | default: utcnow |
| updated_at | DateTime | auto-update |

**Métodos**: `set_password()`, `check_password()`, `is_admin()`, `is_teacher()`, `is_student()`, `full_name` (property)

#### `AuthorizedEmail`
Tabla de emails pre-autorizados por un admin. Solo los emails presentes en esta tabla pueden registrarse.

#### `Building`
Edificio físico del campus. Relación `1:N` con `Space`.

#### `Space`
Espacio físico (aula, laboratorio, oficina). Incluye la propiedad calculada `is_available_now` que consulta los horarios activos.

#### `Schedule`
Bloque de horario que vincula un espacio, un día, un rango de tiempo, una materia, un grupo y opcionalmente un profesor.

| Campo | Tipo | Descripción |
|-------|------|------------|
| day_of_week | Integer | 0=Lunes, 1=Martes, ..., 4=Viernes |
| start_time | Time | Hora de inicio (objeto `time` de Python) |
| end_time | Time | Hora de fin |
| is_active | Boolean | Permite desactivar sin borrar |

#### `Notice`
Aviso institucional con prioridad `normal` o `urgent`.

---

## 5. Arquitectura de la Aplicación

### 5.1 Application Factory (`app/__init__.py`)

```python
def create_app(config_name=None):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])
    _register_extensions(app)    # db, login, mail, migrate, csrf
    _register_blueprints(app)    # 6 blueprints
    _register_error_handlers(app) # 403, 404, 500
    _register_context_processors(app)
    return app
```

### 5.2 Blueprints y Rutas

| Blueprint | Prefijo | Acceso | Rutas principales |
|-----------|---------|--------|-------------------|
| `auth` | `/` | Público | `/login`, `/register`, `/logout`, `/forgot-password`, `/reset-password/<token>` |
| `admin` | `/admin` | Solo admin | `/admin/`, `/admin/users`, `/admin/buildings`, `/admin/spaces`, `/admin/schedules`, `/admin/notices`, `/admin/authorize-emails`, `/admin/schedules/upload` |
| `spaces` | `/` | Autenticado | `/spaces`, `/api/spaces/status` (JSON) |
| `schedules` | `/` | Autenticado | `/schedule/personal`, `/schedule/group`, `/schedule/space/<id>` |
| `notices` | `/` | Autenticado | `/`, `/dashboard`, `/api/notices/active` (JSON) |
| `applicant` | `/` | Público | `/guide`, `/guide/programs`, `/guide/admission`, `/guide/spaces`, `/guide/tips` |

### 5.3 Decoradores de Acceso

```python
@login_required          # Flask-Login: requiere sesión activa
@admin_required          # Decorador personalizado: verifica role == 'admin'
```

---

## 6. Lógica de Disponibilidad (Core Feature)

### 6.1 Cálculo Server-Side

```python
# app/models.py — Space.is_available_now
@property
def is_available_now(self):
    now = datetime.now()
    current_day = now.weekday()  # 0=Lunes
    current_time = now.time()

    if current_day > 4:  # Fines de semana siempre disponible
        return True

    occupied = Schedule.query.filter(
        Schedule.space_id == self.id,
        Schedule.day_of_week == current_day,
        Schedule.start_time <= current_time,
        Schedule.end_time > current_time,
        Schedule.is_active == True
    ).first()

    return occupied is None
```

### 6.2 Polling Client-Side

El frontend consulta el endpoint `GET /api/spaces/status` cada **60 segundos** usando `fetch()`:

```javascript
// app/static/js/main.js
function updateSpaceStatuses() {
    fetch('/api/spaces/status')
        .then(r => r.json())
        .then(data => {
            // Actualiza badges de disponibilidad sin recargar la página
        });
}
setInterval(updateSpaceStatuses, 60000);
```

El endpoint retorna JSON:
```json
{
    "1": {"status": "available", "nomenclature": "E1A01"},
    "2": {"status": "occupied", "nomenclature": "E1A02"}
}
```

---

## 7. Sistema de Autenticación

### 7.1 Flujo de Registro

```
1. Admin autoriza email → tabla AuthorizedEmail
2. Usuario accede a /register
3. Ingresa datos + email
4. Sistema verifica: ¿email existe en AuthorizedEmail?
   - NO → Error: "Email no autorizado"
   - SÍ → Crea usuario con password hasheado (Werkzeug pbkdf2)
5. Redirect a /login
```

### 7.2 Flujo de Login

```
1. POST /login con email + password
2. Busca User por email
3. Verifica password con check_password()
4. Verifica status == 'active'
5. login_user(user) → sesión Flask-Login
6. Redirect a /dashboard (o ?next= si había uno)
```

### 7.3 Recuperación de Contraseña

- Token generado con `itsdangerous.URLSafeTimedSerializer`
- Salt: `password-reset-salt`
- Expiración: 1 hora (3600 segundos)
- Envío por Flask-Mail (SMTP configurado en `.env`)

### 7.4 Hashing de Contraseñas

- Algoritmo: Werkzeug `pbkdf2:sha256` con salt aleatorio
- Mínimo 8 caracteres (validación WTForms)

---

## 8. Sistema de Roles y Permisos

| Funcionalidad | Student | Teacher | Admin |
|--------------|---------|---------|-------|
| Ver espacios + disponibilidad | ✅ | ✅ | ✅ |
| Ver horario personal | ✅ (grupo) | ✅ (clases impartidas) | ✅ (todos) |
| Ver horario por grupo | ✅ | ✅ | ✅ |
| Ver horario por espacio | ✅ | ✅ | ✅ |
| Leer avisos | ✅ | ✅ | ✅ |
| Gestión de usuarios | ❌ | ❌ | ✅ |
| Gestión de edificios/espacios | ❌ | ❌ | ✅ |
| Gestión de horarios | ❌ | ❌ | ✅ |
| Carga CSV masiva | ❌ | ❌ | ✅ |
| Gestión de avisos | ❌ | ❌ | ✅ |
| Autorizar emails | ❌ | ❌ | ✅ |

---

## 9. API Endpoints (JSON)

| Método | Endpoint | Auth | Descripción | Polling |
|--------|----------|------|-------------|---------|
| GET | `/api/spaces/status` | Sí | Estado de disponibilidad de todos los espacios | 60s |
| GET | `/api/notices/active` | Sí | Avisos activos (título, cuerpo, prioridad, autor) | 120s |

Ambos endpoints retornan `application/json` y son consumidos por `fetch()` en el frontend.

---

## 10. Carga Masiva de Horarios (CSV)

### 10.1 Formato Esperado

```csv
space_nomenclature,day_of_week,start_time,end_time,subject,group,teacher_email
E1A01,0,07:00,09:00,Cálculo I,7A,teacher1@mapschool.edu.mx
E2L01,1,09:00,11:00,Física Lab,7B,teacher2@mapschool.edu.mx
```

### 10.2 Validaciones del Parser (`app/utils.py`)

| Validación | Detalle |
|-----------|---------|
| Columnas | Exactamente 7 por fila |
| `day_of_week` | Entero entre 0 y 4 |
| `start_time` / `end_time` | Formato `HH:MM` (24h) |
| `start_time < end_time` | Hora inicio antes de fin |
| Campos vacíos | `space_nomenclature`, `subject`, `group` requeridos |
| Encoding | UTF-8 con soporte BOM (`utf-8-sig`) |
| Header | Se omite si la primera fila comienza con "space_nomenclature" |

### 10.3 Resolución de Referencias

- `space_nomenclature` → busca `Space.nomenclature` (debe existir)
- `teacher_email` → busca `User.email` (opcional, se ignora si no existe)

---

## 11. Frontend

### 11.1 Sistema de Diseño

| Token | Valor | Uso |
|-------|-------|-----|
| `--primary` | `#1B2A4A` | Color principal (navy oscuro) |
| `--accent` | `#4CAF50` | Disponible / éxito (verde) |
| `--danger` | `#F44336` | Ocupado / error (rojo) |
| `--warning` | `#FF9800` | Advertencias (naranja) |
| `--info` | `#2196F3` | Información (azul) |
| `--bg` | `#F5F6FA` | Fondo general |

### 11.2 Layouts

- **`layout_sidebar.html`**: Usuarios autenticados. Sidebar fijo izquierdo con navegación y datos del usuario.
- **`layout_public.html`**: Páginas públicas (guía del aspirante). Navbar superior con Bootstrap.
- **`base.html`**: Layout raíz. Incluye Bootstrap 5 CDN, Google Fonts (Inter), `main.css`, `main.js`, modal de confirmación global y contenedor de flash messages.

### 11.3 Componentes JavaScript

| Componente | Archivo | Descripción |
|-----------|---------|-------------|
| Polling de espacios | `main.js` | `fetch('/api/spaces/status')` cada 60s, actualiza badges |
| Polling de avisos | `main.js` | `fetch('/api/notices/active')` cada 120s, actualiza feed |
| Modal de confirmación | `main.js` | Captura `data-confirm` y `data-action` en botones |
| Flash auto-dismiss | `main.js` | Oculta alertas tras 5 segundos con animación |
| Filtros auto-submit | `main.js` | `<select class="filter-auto-submit">` hace submit al cambiar |
| Sidebar toggle | `main.js` | Menú hamburguesa en pantallas < 992px |
| CSRF injection | `main.js` | Lee `<meta name="csrf-token">` para peticiones fetch |

### 11.4 Componente de Calendario Semanal

Macro Jinja2 reutilizable en `schedules/_weekly_grid.html`:

```
┌──────┬──────┬──────┬──────┬──────┬──────┐
│ Time │ Mon  │ Tue  │ Wed  │ Thu  │ Fri  │
├──────┼──────┼──────┼──────┼──────┼──────┤
│07:00 │██████│      │██████│      │██████│
│08:00 │██████│      │██████│      │██████│
│09:00 │      │██████│      │██████│      │
│ ...  │      │      │      │      │      │
│21:00 │      │      │      │      │      │
└──────┴──────┴──────┴──────┴──────┴──────┘
```

Implementado con CSS Grid: `grid-template-columns: 80px repeat(5, 1fr)`.

---

## 12. Seguridad

| Medida | Implementación |
|--------|---------------|
| Hashing de passwords | Werkzeug `pbkdf2:sha256` |
| Protección CSRF | Flask-WTF `CSRFProtect` + meta tag en templates |
| SQL Injection | ORM queries exclusivamente (nunca SQL raw) |
| XSS | Jinja2 auto-escaping habilitado por defecto |
| Enumeración de emails | `/forgot-password` siempre responde "enlace enviado" |
| Acceso por roles | Decorador `@admin_required` + `@login_required` |
| Sesiones | Server-side cookies firmadas con `SECRET_KEY` |
| Uploads | Validación de extensión (`FileAllowed`), tamaño máx 5MB |
| Soft delete | Usuarios no se borran de BD, cambian a `status='deleted'` |
| Variables sensibles | Todas en `.env`, nunca hardcodeadas |

---

## 13. Configuración

### 13.1 Variables de Entorno

| Variable | Requerida | Descripción |
|----------|-----------|-------------|
| `SECRET_KEY` | ✅ | Clave para firmar sesiones y tokens |
| `DATABASE_URL` | ✅ | URI de conexión a la base de datos |
| `FLASK_ENV` | No | `development` / `production` / `testing` |
| `MAIL_SERVER` | No* | Servidor SMTP (requerido para password reset) |
| `MAIL_PORT` | No* | Puerto SMTP |
| `MAIL_USE_TLS` | No* | Usar TLS |
| `MAIL_USERNAME` | No* | Usuario SMTP |
| `MAIL_PASSWORD` | No* | Contraseña SMTP |
| `MAIL_DEFAULT_SENDER` | No* | Remitente por defecto |
| `TIMEZONE` | No | Zona horaria (default: `America/Mexico_City`) |
| `UPLOAD_FOLDER` | No | Ruta para uploads (default: `app/static/uploads`) |

### 13.2 Clases de Configuración (`config.py`)

```python
Config              # Base: carga .env, define todos los valores
DevelopmentConfig   # DEBUG=True
ProductionConfig    # DEBUG=False
TestingConfig       # TESTING=True, SQLite en memoria, CSRF deshabilitado
```

---

## 14. Instrucciones de Despliegue

### 14.1 Desarrollo Local

```bash
# 1. Clonar y crear entorno virtual
git clone <repo-url>
cd MapSchool
python -m venv venv
.\venv\Scripts\activate          # Windows
pip install -r requirements.txt

# 2. Configurar variables de entorno
copy .env.example .env
# Editar .env con tus credenciales

# 3. Crear base de datos MySQL (o usar SQLite)
# MySQL: CREATE DATABASE mapschool CHARACTER SET utf8mb4;
# SQLite: DATABASE_URL=sqlite:///mapschool.db en .env

# 4. Inicializar migraciones
flask db init
flask db migrate -m "Initial"
flask db upgrade

# 5. Cargar datos de prueba
python seed.py

# 6. Ejecutar
python run.py
```

### 14.2 Producción

- Usar un servidor WSGI (Gunicorn, Waitress)
- Configurar `FLASK_ENV=production`
- Generar `SECRET_KEY` segura: `python -c "import secrets; print(secrets.token_hex(32))"`
- Usar MySQL con credenciales seguras
- Configurar reverse proxy (Nginx/Apache)
- Habilitar HTTPS

---

## 15. Datos de Prueba (seed.py)

El script `seed.py` crea:

| Entidad | Cantidad | Detalles |
|---------|----------|---------|
| Usuarios | 6 | 1 admin, 2 teachers, 3 students |
| AuthorizedEmails | 6 | Uno por cada usuario |
| Buildings | 3 | Engineering, Sciences, Administration |
| Spaces | 10 | Aulas, laboratorios, oficinas |
| Schedules | 16 | Bloques Lunes-Viernes, 07:00-13:00 |
| Notices | 3 | 1 urgente, 2 normales |

### Credenciales de prueba

| Rol | Email | Contraseña | Grupo |
|-----|-------|-----------|-------|
| Admin | `admin@mapschool.edu.mx` | `admin123` | — |
| Teacher | `teacher1@mapschool.edu.mx` | `teacher123` | — |
| Teacher | `teacher2@mapschool.edu.mx` | `teacher123` | — |
| Student | `student1@mapschool.edu.mx` | `student123` | 7A |
| Student | `student2@mapschool.edu.mx` | `student123` | 7A |
| Student | `student3@mapschool.edu.mx` | `student123` | 7B |

---

## 16. Dependencias

```
Flask==3.1.1
Flask-SQLAlchemy==3.1.1
Flask-Login==0.6.3
Flask-Migrate==4.1.0
Flask-Mail==0.10.0
Flask-WTF==1.2.2
python-dotenv==1.1.0
PyMySQL==1.1.1
itsdangerous==2.2.0
Werkzeug==3.1.3
WTForms==3.2.1
email-validator==2.2.0
cryptography==44.0.3
```

Todas las versiones están fijadas en `requirements.txt` para reproducibilidad.
