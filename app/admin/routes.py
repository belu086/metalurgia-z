import os
import uuid
from collections import OrderedDict
from datetime import datetime
from decimal import Decimal, InvalidOperation

from flask import (Blueprint, render_template, request, redirect, url_for, flash, abort,
                   current_app)
from flask_login import current_user
from sqlalchemy import func
from werkzeug.utils import secure_filename

from app.decorators import rol_requerido
from app.extensions import db
from app.models import (Producto, Categoria, Proveedor, Compra, DetalleCompra, MovimientoInventario,
                        Usuario, Rol, Cliente, Pedido, DetallePedido, registrar_movimiento)

bp = Blueprint("admin", __name__)

STAFF = ("administrador", "vendedor")
EXT_IMG = {"png", "jpg", "jpeg", "webp", "gif"}


def _decimal(valor, defecto="0"):
    try:
        return Decimal(str(valor or defecto))
    except InvalidOperation:
        return Decimal(defecto)


# ---------------------------------------------------------------- Panel
@bp.route("/")
@rol_requerido(*STAFF)
def panel():
    if not current_user.tiene_rol("administrador"):
        return redirect(url_for("pedidos.lista"))
    validos = Pedido.estado.in_(["confirmado", "entregado"])
    ingresos = db.session.query(func.coalesce(func.sum(Pedido.total), 0)).filter(validos).scalar()
    kpis = {
        "ventas": Pedido.query.filter(validos).count(),
        "ingresos": ingresos,
        "productos": Producto.query.filter_by(activo=True).count(),
        "clientes": Cliente.query.count(),
        "pendientes": Pedido.query.filter_by(estado="pendiente").count(),
    }
    stock_bajo = (Producto.query.filter(Producto.activo.is_(True), Producto.stock <= Producto.stock_minimo)
                  .order_by(Producto.stock).all())

    # Ventas de los últimos 6 meses (se agrupa en Python para funcionar igual en SQLite y PostgreSQL)
    hoy = datetime.now()
    meses = OrderedDict()
    for i in range(5, -1, -1):
        a, m = hoy.year, hoy.month - i
        while m <= 0:
            m += 12
            a -= 1
        meses[(a, m)] = 0.0
    desde = datetime(*next(iter(meses)), 1)
    for fecha, total in db.session.query(Pedido.fecha, Pedido.total).filter(validos, Pedido.fecha >= desde):
        clave = (fecha.year, fecha.month)
        if clave in meses:
            meses[clave] += float(total or 0)
    nombres = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    grafico = {"labels": [f"{nombres[m-1]} {a % 100}" for a, m in meses], "data": list(meses.values())}

    top = (db.session.query(Producto.nombre, func.sum(DetallePedido.cantidad).label("cant"))
           .join(DetallePedido, DetallePedido.producto_id == Producto.id)
           .join(Pedido, Pedido.id == DetallePedido.pedido_id).filter(validos)
           .group_by(Producto.id, Producto.nombre).order_by(func.sum(DetallePedido.cantidad).desc())
           .limit(5).all())
    ultimos = Pedido.query.order_by(Pedido.fecha.desc()).limit(5).all()
    return render_template("admin/panel.html", kpis=kpis, stock_bajo=stock_bajo, grafico=grafico,
                           top=top, ultimos=ultimos)


# ---------------------------------------------------------------- Productos
@bp.route("/productos")
@rol_requerido(*STAFF)
def productos():
    q = request.args.get("q", "").strip()
    consulta = Producto.query
    if q:
        consulta = consulta.filter(Producto.nombre.ilike(f"%{q}%") | Producto.codigo.ilike(f"%{q}%"))
    return render_template("admin/productos.html", productos=consulta.order_by(Producto.codigo).all(), q=q)


def _guardar_imagen(archivo):
    if not archivo or not archivo.filename:
        return None
    ext = archivo.filename.rsplit(".", 1)[-1].lower()
    if ext not in EXT_IMG:
        flash("Formato de imagen no permitido.", "warning")
        return None
    nombre = f"{uuid.uuid4().hex}_{secure_filename(archivo.filename)}"
    archivo.save(os.path.join(current_app.config["UPLOAD_FOLDER"], nombre))
    return f"uploads/{nombre}"


@bp.route("/productos/nuevo", methods=["GET", "POST"])
@bp.route("/productos/<int:pid>/editar", methods=["GET", "POST"])
@rol_requerido(*STAFF)
def producto_form(pid=None):
    p = db.get_or_404(Producto, pid) if pid else Producto(stock=0, stock_minimo=5, activo=True)
    if request.method == "POST":
        f = request.form
        codigo = f.get("codigo", "").strip()
        repetido = Producto.query.filter(Producto.codigo == codigo, Producto.id != (p.id or 0)).first()
        if not codigo or not f.get("nombre", "").strip():
            flash("Código y nombre son obligatorios.", "danger")
        elif repetido:
            flash("Ya existe un producto con ese código.", "danger")
        else:
            p.codigo = codigo
            p.nombre = f["nombre"].strip()
            p.descripcion = f.get("descripcion", "")
            p.precio = _decimal(f.get("precio"))
            p.stock_minimo = f.get("stock_minimo", 0, type=int)
            p.categoria_id = f.get("categoria_id", type=int)
            p.proveedor_id = f.get("proveedor_id", type=int)
            p.activo = bool(f.get("activo"))
            img = _guardar_imagen(request.files.get("imagen"))
            if img:
                p.imagen = img
            if not pid:
                db.session.add(p)
                inicial = f.get("stock", 0, type=int)
                if inicial > 0:
                    registrar_movimiento(p, "entrada", inicial, "Stock inicial", current_user.id)
            db.session.commit()
            flash("Producto guardado.", "success")
            return redirect(url_for("admin.productos"))
    return render_template("admin/producto_form.html", p=p,
                           categorias=Categoria.query.order_by(Categoria.nombre).all(),
                           proveedores=Proveedor.query.order_by(Proveedor.razon_social).all())


@bp.route("/productos/<int:pid>/toggle", methods=["POST"])
@rol_requerido(*STAFF)
def producto_toggle(pid):
    p = db.get_or_404(Producto, pid)
    p.activo = not p.activo
    db.session.commit()
    flash(f"Producto {'activado' if p.activo else 'desactivado'}.", "info")
    return redirect(url_for("admin.productos"))


# ---------------------------------------------------------------- CRUD simple (categorías y proveedores)
ENTIDADES = {
    "categorias": {
        "modelo": Categoria, "titulo": "Categorías", "singular": "categoría", "roles": STAFF,
        "campos": [("nombre", "Nombre", True), ("descripcion", "Descripción", False)],
        "unico": "nombre", "orden": "nombre",
    },
    "proveedores": {
        "modelo": Proveedor, "titulo": "Proveedores", "singular": "proveedor", "roles": ("administrador",),
        "campos": [("razon_social", "Razón social", True), ("nit", "NIT", True), ("telefono", "Teléfono", False),
                   ("correo", "Correo", False), ("direccion", "Dirección", False)],
        "unico": "nit", "orden": "razon_social",
    },
}


def _entidad(nombre):
    cfg = ENTIDADES.get(nombre) or abort(404)
    if not current_user.is_authenticated or not current_user.tiene_rol(*cfg["roles"]):
        abort(403)
    return cfg


@bp.route("/crud/<entidad>")
@rol_requerido(*STAFF)
def crud_lista(entidad):
    cfg = _entidad(entidad)
    m = cfg["modelo"]
    return render_template("admin/crud_lista.html", cfg=cfg, entidad=entidad,
                           registros=m.query.order_by(getattr(m, cfg["orden"])).all())


@bp.route("/crud/<entidad>/nuevo", methods=["GET", "POST"])
@bp.route("/crud/<entidad>/<int:rid>", methods=["GET", "POST"])
@rol_requerido(*STAFF)
def crud_form(entidad, rid=None):
    cfg = _entidad(entidad)
    m = cfg["modelo"]
    obj = db.get_or_404(m, rid) if rid else m()
    if request.method == "POST":
        for campo, _, obligatorio in cfg["campos"]:
            valor = request.form.get(campo, "").strip()
            if obligatorio and not valor:
                flash("Completa los campos obligatorios.", "danger")
                break
            setattr(obj, campo, valor)
        else:
            col = getattr(m, cfg["unico"])
            if m.query.filter(col == getattr(obj, cfg["unico"]), m.id != (obj.id or 0)).first():
                flash("Ya existe un registro con ese valor.", "danger")
            else:
                db.session.add(obj)
                db.session.commit()
                flash("Guardado.", "success")
                return redirect(url_for("admin.crud_lista", entidad=entidad))
        db.session.rollback()
    return render_template("admin/crud_form.html", cfg=cfg, entidad=entidad, obj=obj)


@bp.route("/crud/<entidad>/<int:rid>/eliminar", methods=["POST"])
@rol_requerido(*STAFF)
def crud_eliminar(entidad, rid):
    cfg = _entidad(entidad)
    obj = db.get_or_404(cfg["modelo"], rid)
    if getattr(obj, "productos", None):
        flash("No se puede eliminar: tiene productos asociados.", "warning")
    else:
        db.session.delete(obj)
        db.session.commit()
        flash("Eliminado.", "info")
    return redirect(url_for("admin.crud_lista", entidad=entidad))


# ---------------------------------------------------------------- Compras
@bp.route("/compras")
@rol_requerido("administrador")
def compras():
    return render_template("admin/compras.html", compras=Compra.query.order_by(Compra.fecha.desc()).all())


@bp.route("/compras/nueva", methods=["GET", "POST"])
@rol_requerido("administrador")
def compra_nueva():
    productos = Producto.query.order_by(Producto.nombre).all()
    if request.method == "POST":
        prov_id = request.form.get("proveedor_id", type=int)
        ids = request.form.getlist("producto_id[]")
        cants = request.form.getlist("cantidad[]")
        costos = request.form.getlist("costo[]")
        compra = Compra(proveedor_id=prov_id, usuario_id=current_user.id)
        total = Decimal("0")
        for pid, cant, costo in zip(ids, cants, costos):
            if not pid or not cant:
                continue
            prod = db.session.get(Producto, int(pid))
            cant, costo = int(cant), _decimal(costo)
            if not prod or cant <= 0:
                continue
            compra.detalles.append(DetalleCompra(producto=prod, cantidad=cant, costo_unitario=costo))
            registrar_movimiento(prod, "entrada", cant, "Compra a proveedor", current_user.id)
            total += costo * cant
        if not prov_id or not compra.detalles:
            db.session.rollback()
            flash("Elige un proveedor y al menos un producto.", "danger")
        else:
            compra.total = total
            db.session.add(compra)
            db.session.commit()
            flash(f"Compra #{compra.id} registrada. El stock fue actualizado.", "success")
            return redirect(url_for("admin.compras"))
    return render_template("admin/compra_form.html", productos=productos,
                           proveedores=Proveedor.query.order_by(Proveedor.razon_social).all())


# ---------------------------------------------------------------- Inventario
@bp.route("/inventario", methods=["GET", "POST"])
@rol_requerido(*STAFF)
def inventario():
    if request.method == "POST":
        prod = db.get_or_404(Producto, request.form.get("producto_id", type=int))
        cant = request.form.get("cantidad", 0, type=int)
        motivo = request.form.get("motivo", "").strip() or "Ajuste manual"
        if cant == 0 or prod.stock + cant < 0:
            flash("Cantidad inválida (el stock no puede quedar negativo).", "danger")
        else:
            registrar_movimiento(prod, "ajuste", cant, motivo, current_user.id)
            db.session.commit()
            flash(f"Ajuste aplicado. Stock actual de {prod.nombre}: {prod.stock}.", "success")
        return redirect(url_for("admin.inventario"))
    movimientos = MovimientoInventario.query.order_by(MovimientoInventario.fecha.desc()).limit(100).all()
    return render_template("admin/inventario.html", movimientos=movimientos,
                           productos=Producto.query.order_by(Producto.nombre).all())


# ---------------------------------------------------------------- Usuarios
@bp.route("/usuarios", methods=["GET", "POST"])
@rol_requerido("administrador")
def usuarios():
    roles = Rol.query.order_by(Rol.id).all()
    if request.method == "POST":
        f = request.form
        if not all(f.get(c) for c in ("username", "email", "password", "rol_id")):
            flash("Completa todos los campos.", "danger")
        elif Usuario.query.filter((Usuario.username == f["username"]) | (Usuario.email == f["email"])).first():
            flash("Usuario o correo ya registrados.", "danger")
        else:
            u = Usuario(username=f["username"].strip(), email=f["email"].strip().lower(),
                        rol_id=int(f["rol_id"]))
            u.set_password(f["password"])
            db.session.add(u)
            db.session.commit()
            flash("Usuario creado.", "success")
        return redirect(url_for("admin.usuarios"))
    return render_template("admin/usuarios.html", usuarios=Usuario.query.order_by(Usuario.id).all(), roles=roles)


@bp.route("/usuarios/<int:uid>", methods=["POST"])
@rol_requerido("administrador")
def usuario_actualizar(uid):
    u = db.get_or_404(Usuario, uid)
    if u.id == current_user.id:
        flash("No puedes modificar tu propia cuenta desde aquí.", "warning")
        return redirect(url_for("admin.usuarios"))
    accion = request.form.get("accion")
    if accion == "toggle":
        u.activo = not u.activo
    elif accion == "rol":
        u.rol_id = request.form.get("rol_id", type=int) or u.rol_id
    db.session.commit()
    flash("Usuario actualizado.", "success")
    return redirect(url_for("admin.usuarios"))
