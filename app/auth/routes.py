from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

from app.extensions import db
from app.models import Usuario, Cliente, Rol

bp = Blueprint("auth", __name__)


def destino_por_rol(usuario):
    if usuario.tiene_rol("administrador", "vendedor"):
        return url_for("admin.panel")
    return url_for("catalogo.index")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(destino_por_rol(current_user))
    if request.method == "POST":
        ident = request.form.get("usuario", "").strip()
        clave = request.form.get("password", "")
        u = Usuario.query.filter((Usuario.username == ident) | (Usuario.email == ident)).first()
        if u and u.check_password(clave):
            if not u.activo:
                flash("Tu cuenta está desactivada.", "danger")
            else:
                login_user(u, remember=bool(request.form.get("recordar")))
                flash(f"¡Bienvenido, {u.username}!", "success")
                siguiente = request.args.get("next")
                if siguiente and siguiente.startswith("/") and not siguiente.startswith("//"):
                    return redirect(siguiente)
                return redirect(destino_por_rol(u))
        else:
            flash("Usuario o contraseña incorrectos.", "danger")
    return render_template("auth/login.html")


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for("catalogo.index"))
    datos = request.form
    if request.method == "POST":
        campos = ["nombre", "apellido", "ci_nit", "telefono", "email", "username", "password"]
        faltan = [c for c in campos if not datos.get(c, "").strip()]
        errores = []
        if faltan:
            errores.append("Completa todos los campos obligatorios.")
        if len(datos.get("password", "")) < 6:
            errores.append("La contraseña debe tener al menos 6 caracteres.")
        if datos.get("password") != datos.get("password2"):
            errores.append("Las contraseñas no coinciden.")
        if Usuario.query.filter_by(username=datos.get("username", "").strip()).first():
            errores.append("Ese nombre de usuario ya existe.")
        if Usuario.query.filter_by(email=datos.get("email", "").strip().lower()).first():
            errores.append("Ese correo ya está registrado.")
        if Cliente.query.filter_by(ci_nit=datos.get("ci_nit", "").strip()).first():
            errores.append("Ese CI/NIT ya está registrado.")
        if errores:
            for e in errores:
                flash(e, "danger")
        else:
            rol = Rol.query.filter_by(nombre="cliente").first()
            u = Usuario(username=datos["username"].strip(), email=datos["email"].strip().lower(), rol=rol)
            u.set_password(datos["password"])
            c = Cliente(usuario=u, nombre=datos["nombre"].strip(), apellido=datos["apellido"].strip(),
                        ci_nit=datos["ci_nit"].strip(), telefono=datos["telefono"].strip(),
                        direccion=datos.get("direccion", "").strip())
            db.session.add_all([u, c])
            db.session.commit()
            login_user(u)
            flash("Cuenta creada. ¡Ya puedes comprar!", "success")
            return redirect(url_for("catalogo.index"))
    return render_template("auth/registro.html", datos=datos)


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("main.index"))
