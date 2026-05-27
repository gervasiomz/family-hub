#!/usr/bin/env python3
# Family Hub - Server
# -*- coding: utf-8 -*-
"""
Family Hub — Panel de control familiar
Backend Flask. Requiere config.json en el mismo directorio o en ../
"""
import os, json, hashlib, secrets, subprocess
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request, make_response

# ─── CONFIG ──────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.environ.get('FAMILY_HUB_CONFIG',
                              os.path.join(BASE_DIR, '..', 'config.json'))

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}

CONFIG = load_config()
SESSION_SECRET  = CONFIG.get('session_secret', secrets.token_hex(32))
FAMILY_FILE     = CONFIG.get('family_data_file', os.path.join(BASE_DIR, '..', 'family-data.json'))
GOG_PATH        = CONFIG.get('gog_path', '/usr/local/bin/gog')
GOOGLE_ACCOUNT  = CONFIG.get('google_account', 'primary')
SERVER_PORT     = CONFIG.get('server_port', 5000)
SERVER_HOST     = CONFIG.get('server_host', '0.0.0.0')

# ─── APP ─────────────────────────────────────────────────
app = Flask(__name__, template_folder='../templates')
app.secret_key = SESSION_SECRET

# ─── HELPERS ─────────────────────────────────────────────
def load_family():
    if os.path.exists(FAMILY_FILE):
        with open(FAMILY_FILE) as f:
            return json.load(f)
    return {"contacts": [], "appointments": [], "notes": [],
            "shopping": [], "family_tasks": [], "expenses": [], "servicios": []}

def save_family(d):
    os.makedirs(os.path.dirname(FAMILY_FILE) or '.', exist_ok=True)
    with open(FAMILY_FILE, 'w') as f:
        json.dump(d, f, indent=2, ensure_ascii=False)

def load_expenses():
    return load_family().get('expenses', [])

def save_expenses(expenses):
    d = load_family()
    d['expenses'] = expenses
    save_family(d)

def run_gog(cmd):
    """Ejecuta un comando gog y devuelve stdout."""
    try:
        r = subprocess.run(f'{GOG_PATH} {cmd}', shell=True,
                           capture_output=True, text=True, timeout=30)
        return r.stdout
    except Exception:
        return ''

# ─── ROUTES ──────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('hub.html')

# ─── LOGIN ─────────────────────────────────────────────────
def verify_login(password):
    stored = CONFIG.get('admin_password_hash', '')
    if not stored:
        return True  # Sin password configurado = acceso libre
    return hashlib.sha256(password.encode()).hexdigest() == stored

def get_session():
    cookie = request.cookies.get('fh_session')
    if not cookie:
        return None
    expected = CONFIG.get('session_cookie', '')
    return cookie if expected and cookie == expected else None

def require_auth(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not get_session():
            return make_response(jsonify({'error': 'Unauthorized'}), 401)
        return f(*args, **kwargs)
    return decorated

# ─── FAMILY DATA ──────────────────────────────────────────
@app.route('/api/family', methods=['GET', 'POST'])
def api_family():
    if request.method == 'POST':
        save_family(request.json)
        return jsonify({'ok': True})
    return jsonify(load_family())

# ─── EXPENSES ──────────────────────────────────────────────
@app.route('/api/expenses', methods=['GET', 'POST'])
def api_expenses():
    if request.method == 'POST':
        save_expenses(request.json.get('expenses', []))
        return jsonify({'ok': True})
    return jsonify(load_expenses())

# ─── SERVICIOS ─────────────────────────────────────────────
@app.route('/api/servicios', methods=['GET', 'POST'])
def api_servicios():
    d = load_family()
    if request.method == 'POST':
        d['servicios'] = request.json.get('servicios', [])
        save_family(d)
        return jsonify({'ok': True})
    return jsonify(d.get('servicios', []))

# ─── CALENDAR ──────────────────────────────────────────────
@app.route('/api/calendar')
def api_calendar():
    today   = datetime.now().strftime('%Y-%m-%d')
    tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    out = run_gog(f'calendar events {GOOGLE_ACCOUNT} --from {today} --to {tomorrow} --plain')
    lines = [l for l in out.strip().split('\n') if l and not l.startswith('#')]
    if not lines:
        return '<div class="empty-row">Sin eventos hoy ni mañana</div>'
    items = []
    for l in lines[1:]:
        parts = l.split('\t')
        if len(parts) >= 5:
            items.append(f'<div class="row-item"><div class="row-main">{parts[4]}</div>'
                         f'<div class="row-meta">{parts[1]} → {parts[2]}</div></div>')
    return ''.join(items) if items else '<div class="empty-row">Sin eventos</div>'

# ─── GMAIL ─────────────────────────────────────────────────
@app.route('/api/gmail')
def api_gmail():
    out = run_gog(f"gmail search 'is:unread newer_than:1d' --max 15 --plain")
    lines = [l for l in out.strip().split('\n') if l and not l.startswith('#')]
    if not lines or len(lines) < 2:
        return '<div class="empty-row">Sin mensajes nuevos en 24h</div>'
    items = []
    for l in lines[1:]:
        parts = l.split('\t')
        if len(parts) < 4:
            continue
        date, from_addr, subject = parts[1], parts[2], parts[3]
        labels = parts[4] if len(parts) > 4 else ''
        dot = '<span class="unread-dot"></span>' if 'UNREAD' in labels else ''
        items.append(f'<div class="email-item"><div class="email-from">{dot}{from_addr}</div>'
                     f'<div class="email-subject">{subject}</div>'
                     f'<div class="email-time">{date}</div></div>')
    return ''.join(items) if items else '<div class="empty-row">Sin mensajes</div>'

# ─── APPOINTMENTS ─────────────────────────────────────────
@app.route('/api/appointments')
def api_appointments():
    d = load_family()
    all_appts = d.get('appointments', [])
    ups = sorted([a for a in all_appts if not a.get('done', False)], key=lambda x: x['date'])
    dones = sorted([a for a in all_appts if a.get('done', False)], key=lambda x: x['date'])
    items = []
    for a in ups[:8]:
        real_idx = all_appts.index(a)
        items.append(f'<div class="item-row" onclick="toggleAppointment({real_idx})">'
                     f'<div class="task-check"></div>'
                     f'<div style="flex:1"><div class="item-text">{a.get("title","")}</div>'
                     f'<div class="item-meta">{a.get("date","")} {a.get("time","")} — {a.get("notes","")}</div>'
                     f'</div></div>')
    for a in dones[-5:]:
        real_idx = all_appts.index(a)
        items.append(f'<div class="item-row" onclick="toggleAppointment({real_idx})" style="opacity:0.4">'
                     f'<div class="task-check checked">✓</div>'
                     f'<div style="flex:1"><div class="item-text" style="text-decoration:line-through">'
                     f'{a.get("title","")}</div><div class="item-meta">{a.get("date","")} '
                     f'{a.get("time","")} — {a.get("notes","")}</div></div></div>')
    return ''.join(items) if items else '<div class="empty-row">Sin turnos<span class="empty-sub">Agregá desde arriba</span></div>'

# ─── FERIADOS ─────────────────────────────────────────────
@app.route('/api/feriados')
def api_feriados():
   hoy = datetime.now().strftime('%Y-%m-%d')
    year = datetime.now().year
    feriados = [
        {"date": f"{year}-01-01", "name": "Año Nuevo", "type": "feriado"},
        {"date": f"{year}-02-14", "name": "Carnaval", "type": "feriado"},
        {"date": f"{year}-02-15", "name": "Carnaval", "type": "feriado"},
        {"date": f"{year}-03-24", "name": "Día de la Memoria", "type": "feriado"},
        {"date": f"{year}-04-02", "name": "Día del Veterano y Caídos en Malvinas", "type": "feriado"},
        {"date": f"{year}-05-01", "name": "Día del Trabajo", "type": "feriado"},
        {"date": f"{year}-05-25", "name": "Día de la Patria", "type": "feriado"},
        {"date": f"{year}-06-20", "name": "Día de la Bandera", "type": "feriado"},
        {"date": f"{year}-07-09", "name": "Día de la Independencia", "type": "feriado"},
        {"date": f"{year}-08-17", "name": "San Martín", "type": "feriado"},
        {"date": f"{year}-10-12", "name": "Día del Respeto a la Diversidad Cultural", "type": "feriado"},
        {"date": f"{year}-11-20", "name": "Día de la Soberanía Nacional", "type": "feriado"},
        {"date": f"{year}-12-08", "name": "Inmaculada Concepción", "type": "feriado"},
        {"date": f"{year}-12-25", "name": "Navidad", "type": "feriado"},
    ]
    efemerides = [
        {"date": f"{year}-03-08", "name": "Día Internacional de la Mujer"},
        {"date": f"{year}-04-22", "name": "Día de la Tierra"},
        {"date": f"{year}-06-05", "name": "Día Mundial del Medio Ambiente"},
        {"date": f"{year}-06-12", "name": "Día del Periodismo"},
        {"date": f"{year}-10-10", "name": "Día Mundial de la Salud Mental"},
        {"date": f"{year}-12-01", "name": "Día Mundial de la Lucha contra el SIDA"},
        {"date": f"{year}-12-10", "name": "Día Internacional de los Derechos Humanos"},
    ]
    this_month = hoy[:7]
    next_month = (datetime.now().replace(day=1) + timedelta(days=32)).strftime('%Y-%m')
    upcoming = sorted([f for f in feriados + efemerides
                       if f['date'].startswith(this_month) or f['date'].startswith(next_month)],
                      key=lambda x: x['date'])
    items = []
    for u in upcoming[:12]:
        is_today = u['date'] == hoy
        is_fer = u.get('type') == 'feriado'
        dot = '🔴' if is_fer else '📌'
        today_tag = ' <span style="background:var(--accent);color:#000;font-size:10px;padding:1px 5px;border-radius:4px;font-weight:700">HOY</span>' if is_today else ''
        items.append(f'<div class="row-item"><span style="font-size:15px">{dot}</span>'
                     f'<div style="flex:1;min-width:0"><div class="row-main">'
                     f'{"🟢 FERIADO: " if is_fer else ""}{u["name"]}{today_tag}</div>'
                     f'<div class="row-meta">{u["date"]} '
                     f'{"· Feriado Nacional" if is_fer else "· Efeméride"}</div></div></div>')
    return ''.join(items) if items else '<div class="empty-row">Sin eventos próximos</div>'


if __name__ == '__main__':
    app.run(host=SERVER_HOST, port=SERVER_PORT, debug=False, threaded=True)
