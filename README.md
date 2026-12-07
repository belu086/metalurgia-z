# Metalurgia Z

Sistema web de gestión y venta de insumos metalúrgicos. Grupo 16 "Nova", Tecnologías Emergentes II (UPEA).

Python · Flask (Application Factory + Blueprints) · SQLAlchemy · PostgreSQL · Flask-Login · Flask-WTF · Bootstrap 5 · Chart.js · Render

## Inicio rápido

```bash
python -m venv venv && venv\Scripts\activate      # Windows  (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env                               # Windows: copy .env.example .env
flask --app run.py init-db
flask --app run.py seed
flask --app run.py run --debug
```

Usuarios de prueba: `admin/admin123`, `vendedor/vendedor123`, `cliente/cliente123`.

La guía completa (video del landing, GitHub, despliegue en Render y plan de trabajo) está en **GUIA_PASO_A_PASO.md**.
