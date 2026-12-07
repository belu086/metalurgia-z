"""Las 12 tablas del modelo relacional de Metalurgia Z."""
from datetime import datetime
from decimal import Decimal

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db, login_manager


def ahora():
    return datetime.now()


class Rol(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(30), unique=True, nullable=False)
    descripcion = db.Column(db.String(100))
    usuarios = db.relationship("Usuario", back_populates="rol")


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    rol_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    activo = db.Column(db.Boolean, default=True)
    fecha_registro = db.Column(db.DateTime, default=ahora)

    rol = db.relationship("Rol", back_populates="usuarios")
    cliente = db.relationship("Cliente", back_populates="usuario", uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_active(self):
        return bool(self.activo)

    def tiene_rol(self, *nombres):
        return self.rol is not None and self.rol.nombre in nombres


@login_manager.user_loader
def cargar_usuario(user_id):
    return db.session.get(Usuario, int(user_id))


class Cliente(db.Model):
    __tablename__ = "clientes"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), unique=True)
    nombre = db.Column(db.String(60), nullable=False)
    apellido = db.Column(db.String(60), nullable=False)
    ci_nit = db.Column(db.String(20), unique=True, nullable=False)
    telefono = db.Column(db.String(20))
    direccion = db.Column(db.String(150))

    usuario = db.relationship("Usuario", back_populates="cliente")
    pedidos = db.relationship("Pedido", back_populates="cliente")

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"


class Categoria(db.Model):
    __tablename__ = "categorias"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(60), unique=True, nullable=False)
    descripcion = db.Column(db.String(150))
    productos = db.relationship("Producto", back_populates="categoria")


class Proveedor(db.Model):
    __tablename__ = "proveedores"
    id = db.Column(db.Integer, primary_key=True)
    razon_social = db.Column(db.String(100), nullable=False)
    nit = db.Column(db.String(20), unique=True, nullable=False)
    telefono = db.Column(db.String(20))
    correo = db.Column(db.String(100))
    direccion = db.Column(db.String(150))
    productos = db.relationship("Producto", back_populates="proveedor")
    compras = db.relationship("Compra", back_populates="proveedor")


class Producto(db.Model):
    __tablename__ = "productos"
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), unique=True, nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.Text)
    precio = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    stock = db.Column(db.Integer, nullable=False, default=0)
    stock_minimo = db.Column(db.Integer, nullable=False, default=5)
    imagen = db.Column(db.String(200))
    categoria_id = db.Column(db.Integer, db.ForeignKey("categorias.id"))
    proveedor_id = db.Column(db.Integer, db.ForeignKey("proveedores.id"))
    activo = db.Column(db.Boolean, default=True)

    categoria = db.relationship("Categoria", back_populates="productos")
    proveedor = db.relationship("Proveedor", back_populates="productos")

    @property
    def stock_bajo(self):
        return self.stock <= self.stock_minimo


class Pedido(db.Model):
    __tablename__ = "pedidos"
    ESTADOS = ("pendiente", "confirmado", "entregado", "cancelado")
    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id"), nullable=False)
    fecha = db.Column(db.DateTime, default=ahora)
    estado = db.Column(db.String(20), default="pendiente")
    direccion_entrega = db.Column(db.String(150))
    total = db.Column(db.Numeric(10, 2), default=0)

    cliente = db.relationship("Cliente", back_populates="pedidos")
    detalles = db.relationship("DetallePedido", back_populates="pedido", cascade="all, delete-orphan")
    pagos = db.relationship("Pago", back_populates="pedido")

    @property
    def total_pagado(self):
        return sum((p.monto for p in self.pagos if p.estado == "pagado"), Decimal("0"))

    @property
    def saldo(self):
        return Decimal(self.total or 0) - self.total_pagado


class DetallePedido(db.Model):
    __tablename__ = "detalle_pedidos"
    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey("pedidos.id"), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    precio_unitario = db.Column(db.Numeric(10, 2), nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)

    pedido = db.relationship("Pedido", back_populates="detalles")
    producto = db.relationship("Producto")


class Pago(db.Model):
    __tablename__ = "pagos"
    METODOS = ("efectivo", "qr", "transferencia")
    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey("pedidos.id"), nullable=False)
    metodo = db.Column(db.String(20), nullable=False)
    monto = db.Column(db.Numeric(10, 2), nullable=False)
    fecha = db.Column(db.DateTime, default=ahora)
    estado = db.Column(db.String(20), default="pagado")

    pedido = db.relationship("Pedido", back_populates="pagos")


class Compra(db.Model):
    __tablename__ = "compras"
    id = db.Column(db.Integer, primary_key=True)
    proveedor_id = db.Column(db.Integer, db.ForeignKey("proveedores.id"), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    fecha = db.Column(db.DateTime, default=ahora)
    total = db.Column(db.Numeric(10, 2), default=0)

    proveedor = db.relationship("Proveedor", back_populates="compras")
    usuario = db.relationship("Usuario")
    detalles = db.relationship("DetalleCompra", back_populates="compra", cascade="all, delete-orphan")


class DetalleCompra(db.Model):
    __tablename__ = "detalle_compras"
    id = db.Column(db.Integer, primary_key=True)
    compra_id = db.Column(db.Integer, db.ForeignKey("compras.id"), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    costo_unitario = db.Column(db.Numeric(10, 2), nullable=False)

    compra = db.relationship("Compra", back_populates="detalles")
    producto = db.relationship("Producto")


class MovimientoInventario(db.Model):
    __tablename__ = "movimientos_inventario"
    TIPOS = ("entrada", "salida", "ajuste")
    id = db.Column(db.Integer, primary_key=True)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"))
    tipo = db.Column(db.String(15), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    motivo = db.Column(db.String(100))
    fecha = db.Column(db.DateTime, default=ahora)

    producto = db.relationship("Producto")
    usuario = db.relationship("Usuario")


def registrar_movimiento(producto, tipo, cantidad, motivo, usuario_id=None):
    """Aplica el cambio de stock y deja la huella en movimientos_inventario.

    entrada: suma; salida: resta; ajuste: la cantidad puede ser positiva o negativa.
    """
    if tipo == "entrada":
        producto.stock += cantidad
    elif tipo == "salida":
        producto.stock -= cantidad
    else:
        producto.stock += cantidad
    mov = MovimientoInventario(producto=producto, tipo=tipo, cantidad=cantidad,
                               motivo=motivo, usuario_id=usuario_id)
    db.session.add(mov)
    return mov
