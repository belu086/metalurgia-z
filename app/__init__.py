"""Application Factory de Metalurgia Z."""
import os
from flask import Flask, render_template, session

from config import config_by_name
from app.extensions import db, migrate, login_manager, csrf


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name["development"]))
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app import models  # noqa: F401  (registra las tablas)

    from app.main.routes import bp as main_bp
    from app.auth.routes import bp as auth_bp
    from app.catalogo.routes import bp as catalogo_bp
    from app.pedidos.routes import bp as pedidos_bp
    from app.admin.routes import bp as admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(catalogo_bp, url_prefix="/catalogo")
    app.register_blueprint(pedidos_bp, url_prefix="/pedidos")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    from app.commands import registrar_comandos
    registrar_comandos(app)

    @app.context_processor
    def globales():
        carrito = session.get("carrito", {})
        return {"items_carrito": sum(carrito.values())}

    @app.template_filter("bs")
    def formato_bs(valor):
        return f"Bs. {float(valor or 0):,.2f}"

    @app.errorhandler(403)
    def prohibido(e):
        return render_template("error.html", codigo=403, mensaje="No tienes permiso para ver esta página."), 403

    @app.errorhandler(404)
    def no_encontrado(e):
        return render_template("error.html", codigo=404, mensaje="La página que buscas no existe."), 404

    return app
