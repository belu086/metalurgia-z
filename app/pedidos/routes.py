from decimal import Decimal, InvalidOperation

from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user

from app.decorators import rol_requerido
from app.extensions import db
from app.models import Pedido, Pago, registrar_movimiento

bp = Blueprint("pedidos", __name__)


def _es_staff():
    return current_user.tiene_rol("administrador", "vendedor")


@bp.route("/")
@login_required
def lista():
    estado = request.args.get("estado")
    consulta = Pedido.query
    if not _es_staff():
        if not current_user.cliente:
            return render_template("pedidos/lista.html", pedidos=[], estado=estado)
        consulta = consulta.filter_by(cliente_id=current_user.cliente.id)
    if estado:
        consulta = consulta.filter_by(estado=estado)
    pedidos = consulta.order_by(Pedido.fecha.desc()).all()
    return render_template("pedidos/lista.html", pedidos=pedidos, estado=estado)


@bp.route("/<int:pid>")
@login_required
def detalle(pid):
    pedido = db.get_or_404(Pedido, pid)
    if not _es_staff() and (not current_user.cliente or pedido.cliente_id != current_user.cliente.id):
        abort(403)
    return render_template("pedidos/detalle.html", pedido=pedido, metodos=Pago.METODOS,
                           estados=Pedido.ESTADOS)


@bp.route("/<int:pid>/pago", methods=["POST"])
@rol_requerido("administrador", "vendedor")
def registrar_pago(pid):
    pedido = db.get_or_404(Pedido, pid)
    try:
        monto = Decimal(request.form.get("monto", "0"))
    except InvalidOperation:
        monto = Decimal("0")
    metodo = request.form.get("metodo")
    if monto <= 0 or metodo not in Pago.METODOS:
        flash("Monto o método de pago inválido.", "danger")
    else:
        db.session.add(Pago(pedido=pedido, metodo=metodo, monto=monto, estado="pagado"))
        db.session.flush()
        if pedido.saldo <= 0 and pedido.estado == "pendiente":
            pedido.estado = "confirmado"
        db.session.commit()
        flash("Pago registrado.", "success")
    return redirect(url_for("pedidos.detalle", pid=pid))


@bp.route("/pago/<int:pago_id>/anular", methods=["POST"])
@rol_requerido("administrador", "vendedor")
def anular_pago(pago_id):
    pago = db.get_or_404(Pago, pago_id)
    pago.estado = "anulado"
    if pago.pedido.estado == "confirmado" and pago.pedido.saldo > 0:
        pago.pedido.estado = "pendiente"
    db.session.commit()
    flash("Pago anulado.", "info")
    return redirect(url_for("pedidos.detalle", pid=pago.pedido_id))


@bp.route("/<int:pid>/estado", methods=["POST"])
@rol_requerido("administrador", "vendedor")
def cambiar_estado(pid):
    pedido = db.get_or_404(Pedido, pid)
    nuevo = request.form.get("estado")
    if nuevo not in Pedido.ESTADOS:
        abort(400)
    if pedido.estado == "cancelado":
        flash("Un pedido cancelado no se puede reabrir.", "warning")
        return redirect(url_for("pedidos.detalle", pid=pid))
    if nuevo == "cancelado" and pedido.estado != "cancelado":
        for d in pedido.detalles:  # devuelve el stock
            registrar_movimiento(d.producto, "entrada", d.cantidad, f"Cancelación pedido #{pedido.id}",
                                 current_user.id)
    pedido.estado = nuevo
    db.session.commit()
    flash(f"Pedido #{pedido.id} ahora está {nuevo}.", "success")
    return redirect(url_for("pedidos.detalle", pid=pid))
