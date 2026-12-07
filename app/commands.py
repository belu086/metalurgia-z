"""Comandos de consola: flask init-db y flask seed."""
import random
from datetime import datetime, timedelta
from decimal import Decimal

import click

from app.extensions import db
from app.models import (Rol, Usuario, Cliente, Categoria, Proveedor, Producto, Pedido,
                        DetallePedido, Pago, registrar_movimiento)


def registrar_comandos(app):

    @app.cli.command("init-db")
    def init_db():
        """Crea las tablas que falten (no borra datos)."""
        db.create_all()
        click.echo("Tablas listas.")

    @app.cli.command("seed")
    @click.option("--force", is_flag=True, help="Carga datos aunque ya existan roles.")
    def seed(force):
        """Carga roles, usuarios de prueba y un catálogo de ejemplo."""
        if Rol.query.first() and not force:
            click.echo("La base ya tiene datos; no se cargó nada (usa --force para forzar).")
            return
        cargar_datos_demo()
        click.echo("Datos de ejemplo cargados. Admin: admin / admin123")


def cargar_datos_demo():
    roles = {}
    for nombre, desc in [("administrador", "Acceso total"),
                         ("vendedor", "Ventas, pagos, productos e inventario"),
                         ("cliente", "Compra en línea")]:
        roles[nombre] = Rol(nombre=nombre, descripcion=desc)
        db.session.add(roles[nombre])

    def usuario(username, email, clave, rol):
        u = Usuario(username=username, email=email, rol=roles[rol])
        u.set_password(clave)
        db.session.add(u)
        return u

    admin = usuario("admin", "admin@metalurgiaz.bo", "admin123", "administrador")
    usuario("vendedor", "vendedor@metalurgiaz.bo", "vendedor123", "vendedor")
    u_cli = usuario("cliente", "cliente@metalurgiaz.bo", "cliente123", "cliente")
    cliente = Cliente(usuario=u_cli, nombre="Juan", apellido="Mamani", ci_nit="1234567",
                      telefono="70000000", direccion="Av. Juan Pablo II, El Alto")
    db.session.add(cliente)
    db.session.flush()  # para obtener admin.id

    cats = {}
    for nombre, desc in [("Planchas", "Planchas lisas, LAF, LAC y galvanizadas"),
                         ("Perfiles", "Angulares, canales, vigas y pletinas"),
                         ("Tubos", "Tubos redondos, cuadrados y rectangulares"),
                         ("Varillas", "Fierro de construcción corrugado y liso"),
                         ("Soldadura", "Electrodos, alambre MIG y accesorios"),
                         ("Herramientas", "Discos, amoladoras y equipos de protección")]:
        cats[nombre] = Categoria(nombre=nombre, descripcion=desc)
        db.session.add(cats[nombre])

    prov1 = Proveedor(razon_social="Aceros del Altiplano S.R.L.", nit="1020304050",
                      telefono="22801234", correo="ventas@acerosaltiplano.bo", direccion="Zona Industrial, El Alto")
    prov2 = Proveedor(razon_social="Distribuidora Fierro Andino", nit="2030405060",
                      telefono="22456789", correo="contacto@fierroandino.bo", direccion="Av. 6 de Marzo, El Alto")
    db.session.add_all([prov1, prov2])

    catalogo = [
        ("PL-001", "Plancha LAF 1/8\" 1.22x2.44 m", "Planchas", 620, 25, 5, prov1),
        ("PL-002", "Plancha galvanizada 0.5 mm", "Planchas", 185, 40, 10, prov1),
        ("PF-001", "Angular 1\" x 1/8\" (6 m)", "Perfiles", 95, 60, 15, prov2),
        ("PF-002", "Canal U 100 mm (6 m)", "Perfiles", 310, 8, 10, prov1),
        ("TB-001", "Tubo cuadrado 40x40 mm 1.5 mm", "Tubos", 140, 45, 10, prov2),
        ("TB-002", "Tubo redondo 2\" 2 mm", "Tubos", 175, 4, 8, prov2),
        ("VR-001", "Fierro corrugado 12 mm (12 m)", "Varillas", 78, 200, 50, prov1),
        ("VR-002", "Fierro corrugado 8 mm (12 m)", "Varillas", 42, 180, 50, prov1),
        ("SD-001", "Electrodo 6011 1/8\" (kg)", "Soldadura", 38, 90, 20, prov2),
        ("SD-002", "Alambre MIG 0.8 mm (15 kg)", "Soldadura", 420, 12, 5, prov2),
        ("HR-001", "Disco de corte 7\"", "Herramientas", 18, 150, 30, prov2),
        ("HR-002", "Careta fotosensible", "Herramientas", 260, 3, 5, prov2),
    ]
    productos = []
    for codigo, nombre, cat, precio, stock, minimo, prov in catalogo:
        p = Producto(codigo=codigo, nombre=nombre, descripcion=f"{nombre}. Material de primera calidad.",
                     precio=Decimal(precio), stock=0, stock_minimo=minimo,
                     categoria=cats[cat], proveedor=prov)
        db.session.add(p)
        registrar_movimiento(p, "entrada", stock, "Inventario inicial", admin.id)
        productos.append(p)

    # Pedidos de los últimos 6 meses para que el panel tenga datos
    random.seed(16)
    hoy = datetime.now()
    for i in range(18):
        fecha = hoy - timedelta(days=random.randint(0, 170))
        pedido = Pedido(fecha=fecha, estado=random.choice(["confirmado", "entregado"]),
                        direccion_entrega=cliente.direccion)
        total = Decimal("0")
        for prod in random.sample(productos, k=random.randint(1, 3)):
            cant = min(random.randint(1, 4), prod.stock - 1)
            if cant < 1:
                continue
            sub = prod.precio * cant
            total += sub
            pedido.detalles.append(DetallePedido(producto=prod, cantidad=cant,
                                                 precio_unitario=prod.precio, subtotal=sub))
            registrar_movimiento(prod, "salida", cant, "Venta (demo)", admin.id)
        if not pedido.detalles:
            continue
        pedido.total = total
        pedido.cliente = cliente
        db.session.add(pedido)
        if i == 0:
            pedido.estado, pedido.fecha = "pendiente", hoy
            continue
        db.session.add(Pago(pedido=pedido, metodo=random.choice(Pago.METODOS), monto=total, fecha=fecha))
    db.session.commit()
