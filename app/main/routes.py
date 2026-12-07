from flask import Blueprint, render_template, current_app, url_for
import os

from app.models import Categoria, Producto, Cliente, Pedido

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    categorias = Categoria.query.order_by(Categoria.nombre).all()
    destacados = (Producto.query.filter_by(activo=True)
                  .filter(Producto.stock > 0).order_by(Producto.id.desc()).limit(6).all())
    video = current_app.config.get("HERO_VIDEO_URL")
    if not video and os.path.exists(os.path.join(current_app.static_folder, "video", "hero.mp4")):
        video = url_for("static", filename="video/hero.mp4")
    stats = {
        "productos": Producto.query.filter_by(activo=True).count(),
        "categorias": len(categorias),
        "clientes": Cliente.query.count(),
        "pedidos": Pedido.query.count(),
    }
    return render_template("main/index.html", categorias=categorias, destacados=destacados,
                           video=video, stats=stats)
