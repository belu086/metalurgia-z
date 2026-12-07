import pytest
from app import create_app
from app.extensions import db
from app.commands import cargar_datos_demo


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        cargar_datos_demo()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, usuario, clave):
    return client.post("/auth/login", data={"usuario": usuario, "password": clave}, follow_redirects=True)
