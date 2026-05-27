# 🏠 Family Hub

Panel de control familiar privado — hecho en Python/Flask. Todo lo que una familia necesita en un solo lugar, accesible desde cualquier dispositivo, sin suscripciones ni servicios en la nube.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0+-lightgrey.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

---

## ✨ Funcionalidades

### 👨‍👩‍👧 Familia
- **Contactos útiles** — médicos, escuela, emergencias
- **Turnos médicos** — con fecha, hora y notas
- **Lista de compras** — compartida, se marca al comprar
- **Control de gastos** — ingresos y gastos por categoría, seguimiento mensual
- **Tareas del hogar** — pendientes / completadas (kanban)
- **Notas familiares**
- **Feriados y efemérides** de Argentina

### 💼 Trabajo
- **Calendario** — eventos de hoy y mañana (Google Calendar)

### 🏡 Servicios del hogar
- **EPEC, Aguas Cordobesas, Ecogas, seguro del auto** y más
- Un click para marcar ☐ pendiente / ✓ pagado
- Se reinicia cada mes automáticamente

---

## 🚀 Instalación

### Requisitos
- Python 3.11+
- Linux (fue desarrollado en un servidor casero con Debian/Ubuntu)

### Pasos

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/family-hub.git
cd family-hub

# 2. Crear entorno virtual
python3 -m venv venv
source venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar
cp config.example.json config.json
# Editar config.json con tus datos

# 5. Ejecutar
python family_hub/server.py
```

### Acceso
- Desde la red local: `http://TU_IP:5000`
- Desde afuera: configurar un reverse proxy (nginx) + DNS dinámico

---

## ⚙️ Configuración

### `config.json`

```json
{
  "session_secret": "cambia esto por algo largo y aleatorio",
  "family_data_file": "family-data.json",
  "gog_path": "/usr/local/bin/gog",
  "google_account": "tu@gmail.com"
}
```

### Autenticación Google (Gmail + Calendario)

El hub usa [gog](https://github.com/都可 Configuration/go-gogcli) para acceder a Gmail y Google Calendar sin guardar credenciales.

```bash
# Instalargog
curl -LO https://github.com/都可 Configuration/go-gogcli/releases/latest/download/gogcli_$(uname -s)_$(uname -m).tar.gz
tar -xzf gogcli_*.tar.gz
sudo mv gog /usr/local/bin/

# Autorizar (solo la primera vez)
gog auth login
```

### Contraseña del panel

Editá `server.py` →变量 `ADMIN_PASSWORD`. La pantalla de login no tiene usuario, solo contraseña.

---

## 📁 Estructura del proyecto

```
family-hub/
├── family_hub/
│   └── server.py          # Servidor Flask (todo el backend)
├── templates/
│   └── hub.html           # Frontend (HTML/CSS/JS vanilla)
├── config.example.json    # Configuración de ejemplo
├── requirements.txt       # Dependencias Python
└── README.md
```

---

## 🔒 Seguridad

- **Sin datos en la nube** — todo corre en tu propio servidor
- **Contraseña de acceso** — pantalla de login simple (usuario vacío, contraseña configurable)
- **Sin base de datos externa** — los datos se guardan en un archivo JSON local
- **Backup fácil** — basta con respaldar el archivo `family-data.json`

---

## 💾 Backup

```bash
# Backup manual
cp family-data.json family-data.json.bak-$(date +%Y%m%d)

# Backup automático (crontab)
0 4 * * * cp /path/to/family-data.json /path/to/backup/family-data-$(date +\%Y\%m\%d).json
```

---

## 🛠️ Tecnologías

- **Backend:** Python 3 + Flask
- **Frontend:** HTML5 + CSS3 + JavaScript vanilla (responsive, mobile-first)
- **Integraciones:** gog CLI (Gmail + Google Calendar)
- **Datos:** JSON local (sin base de datos)
- **Servidor:** Linux + systemd (opcional)

---

## 📝 License

MIT — usalo, modificalo, compartilo.

---

*¿Encontraste un bug o tenés una idea? Abrí un issue o mandá un PR.*
