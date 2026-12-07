from functools import wraps
from flask import abort
from flask_login import current_user, login_required


def rol_requerido(*roles):
    """Restringe una vista a los roles indicados (admin, vendedor, cliente)."""
    def decorador(f):
        @wraps(f)
        @login_required
        def envoltura(*args, **kwargs):
            if not current_user.tiene_rol(*roles):
                abort(403)
            return f(*args, **kwargs)
        return envoltura
    return decorador
