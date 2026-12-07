from decimal import Decimal

from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Producto, Categoria, Pedido, DetallePedido, registrar_movimiento

bp = Blueprint("catalogo", __name__)


def _carrito():
    return session.setdefault("carrito", {})


def _items_carrito():
    carrito = _carrito()
    items, subtotal = [], Decimal("0")
    for pid, cant in carrito.items():
        p = db.session.get(Producto, int(pid))
        if not p or not p.activo:
            continue
        sub = p.precio * cant
        subtotal += sub
        items.append({"producto": p, "cantidad": cant, "subtotal": sub})
    return items, subtotal


@bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    cat_id = request.args.get("categoria", type=int)
    consulta = Producto.query.filter_by(activo=True)
    if q:
        consulta = consulta.filter(Producto.nombre.ilike(f"%{q}%"))
    if cat_id:
        consulta = consulta.filter_by(categoria_id=cat_id)
    productos = consulta.order_by(Producto.nombre).all()
    categorias = Categoria.query.order_by(Categoria.nombre).all()
    return render_template("catalogo/index.html", productos=productos, categorias=categorias,
                           q=q, cat_id=cat_id)


@bp.route("/producto/<int:pid>")
def detalle(pid):
    p = Producto.query.filter_by(id=pid, activo=True).first_or_404()
    relacionados = (Producto.query.filter_by(categoria_id=p.categoria_id, activo=True)
                    .filter(Producto.id != p.id).limit(4).all())
    return render_template("catalogo/detalle.html", p=p, relacionados=relacionados)


@bp.route("/carrito/agregar/<int:pid>", methods=["POST"])
def agregar(pid):
    p = Producto.query.filter_by(id=pid, activo=True).first_or_404()
    cant = max(1, request.form.get("cantidad", 1, type=int))
    carrito = _carrito()
    nueva = min(carrito.get(str(pid), 0) + cant, p.stock)
    ok = nueva > 0
    if ok:
        carrito[str(pid)] = nueva
        session.modified = True
    total_items = sum(carrito.values())
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(ok=ok, items=total_items,
                       mensaje=f"{p.nombre} agregado al carrito" if ok else "Sin stock disponible")
    flash(f"{p.nombre} agregado al carrito." if ok else "Sin stock disponible.", "success" if ok else "warning")
    return redirect(request.referrer or url_for("catalogo.index"))


@bp.route("/carrito")
def carrito():
    items, subtotal = _items_carrito()
    envio = Decimal(str(current_app.config["COSTO_ENVIO"])) if items else Decimal("0")
    return render_template("catalogo/carrito.html", items=items, subtotal=subtotal,
                           envio=envio, total=subtotal + envio)


@bp.route("/carrito/actualizar", methods=["POST"])
def actualizar():
    carrito = _carrito()
    for pid in list(carrito.keys()):
        cant = request.form.get(f"cant_{pid}", type=int)
        if cant is None:
            continue
        p = db.session.get(Producto, int(pid))
        if cant <= 0 or not p:
            carrito.pop(pid)
        else:
            carrito[pid] = min(cant, p.stock)
    session.modified = True
    flash("Carrito actualizado.", "info")
    return redirect(url_for("catalogo.carrito"))


@bp.route("/carrito/quitar/<int:pid>", methods=["POST"])
def quitar(pid):
    _carrito().pop(str(pid), None)
    session.modified = True
    return redirect(url_for("catalogo.carrito"))


@bp.route("/carrito/confirmar", methods=["POST"])
@login_required
def confirmar():
    cliente = current_user.cliente
    if cliente is None:
        flash("Tu cuenta no tiene datos de cliente. Regístrate como cliente para comprar.", "warning")
        return redirect(url_for("catalogo.carrito"))
    items, subtotal = _items_carrito()
    if not items:
        flash("Tu carrito está vacío.", "warning")
        return redirect(url_for("catalogo.index"))
    for it in items:
        if it["cantidad"] > it["producto"].stock:
            flash(f"No hay stock suficiente de {it['producto'].nombre}.", "danger")
            return redirect(url_for("catalogo.carrito"))
    envio = Decimal(str(current_app.config["COSTO_ENVIO"]))
    pedido = Pedido(cliente=cliente, estado="pendiente",
                    direccion_entrega=request.form.get("direccion") or cliente.direccion,
                    total=subtotal + envio)
    for it in items:
        p = it["producto"]
        pedido.detalles.append(DetallePedido(producto=p, cantidad=it["cantidad"],
                                             precio_unitario=p.precio, subtotal=it["subtotal"]))
        registrar_movimiento(p, "salida", it["cantidad"], "Venta", current_user.id)
    db.session.add(pedido)
    db.session.commit()
    session["carrito"] = {}
    flash(f"¡Pedido #{pedido.id} registrado! Queda pendiente de pago.", "success")
    return redirect(url_for("pedidos.detalle", pid=pedido.id))
