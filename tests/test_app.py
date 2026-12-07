from app.models import Producto, Pedido, MovimientoInventario
from tests.conftest import login


def test_landing_publico(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Forjamos".encode() in r.data


def test_catalogo_y_busqueda(client):
    assert client.get("/catalogo/").status_code == 200
    r = client.get("/catalogo/?q=tubo")
    assert "Tubo".encode() in r.data


def test_admin_requiere_login(client):
    r = client.get("/admin/")
    assert r.status_code == 302 and "/auth/login" in r.headers["Location"]


def test_cliente_no_entra_al_panel(client):
    login(client, "cliente", "cliente123")
    assert client.get("/admin/").status_code == 403


def test_flujo_de_compra_descuenta_stock(client, app):
    login(client, "cliente", "cliente123")
    p = Producto.query.filter_by(codigo="TB-001").first()
    stock_antes = p.stock
    r = client.post(f"/catalogo/carrito/agregar/{p.id}", data={"cantidad": 3},
                    headers={"X-Requested-With": "fetch"})
    assert r.json["ok"] and r.json["items"] == 3
    r = client.post("/catalogo/carrito/confirmar", data={"direccion": "Taller 1"}, follow_redirects=True)
    assert r.status_code == 200
    pedido = Pedido.query.order_by(Pedido.id.desc()).first()
    assert pedido.estado == "pendiente"
    assert app.extensions["sqlalchemy"].session.get(Producto, p.id).stock == stock_antes - 3
    assert MovimientoInventario.query.filter_by(producto_id=p.id, motivo="Venta").count() == 1


def test_admin_panel_y_pago(client):
    login(client, "admin", "admin123")
    assert client.get("/admin/").status_code == 200
    for url in ["/admin/productos", "/admin/crud/categorias", "/admin/crud/proveedores",
                "/admin/compras", "/admin/compras/nueva", "/admin/inventario", "/admin/usuarios",
                "/admin/productos/nuevo", "/pedidos/"]:
        assert client.get(url).status_code == 200, url
