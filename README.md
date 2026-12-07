# Metalurgia Z

Sistema web de gestión y venta de insumos metalúrgicos
grupo 16 "Nova"
materia: tecnologías Emergentes II 

Python · Flask (Application Factory + Blueprints) · SQLAlchemy · PostgreSQL · Flask-Login · Flask-WTF · Bootstrap 5 · Chart.js · Render

## Inicio rápido

```bash
python -m venv venv && venv\Scripts\activate    
pip install -r requirements.txt
cp .env.example .env                              
flask --app run.py init-db
flask --app run.py seed
flask --app run.py run --debug
```

Usuarios de prueba ya creados : `admin/admin123`, `vendedor/vendedor123`, `cliente/cliente123`.


