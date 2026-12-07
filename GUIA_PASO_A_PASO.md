# Metalurgia Z: guía paso a paso

Sistema web de gestión y venta de insumos metalúrgicos (Flask + PostgreSQL + Bootstrap 5).
Esta guía te lleva desde descomprimir el proyecto hasta tenerlo publicado en Render.

---

## 0. Qué trae el proyecto

| Parte | Qué hace |
|---|---|
| Landing page | Hero con video de fondo, chispas de soldadura animadas, cifras que cuentan solas, categorías con efecto 3D, productos destacados, pasos y llamado a la acción |
| Autenticación | Registro de clientes (valida usuario, correo y CI/NIT duplicados), login, roles administrador / vendedor / cliente |
| Catálogo | Búsqueda, filtro por categoría, detalle, agregar al carrito sin recargar la página (con animación hacia el carrito) |
| Carrito y pedidos | Cantidades, subtotal + envío, confirmar pedido (descuenta stock y registra movimiento), línea de tiempo del estado |
| Pagos | El vendedor registra pagos (efectivo, QR, transferencia) y puede anularlos |
| Gestión | CRUD de productos (con imagen), categorías, proveedores, usuarios y roles |
| Compras | Registro de compras a proveedores con varias líneas; al guardar sube el stock |
| Inventario | Historial de entradas, salidas y ajustes; alerta de stock bajo |
| Panel | Ingresos, ventas, pendientes, gráfico de ventas por mes (Chart.js) y ranking de más vendidos |

Las 12 tablas del documento están en `app/models/__init__.py`.

### Estructura

```
metalurgia_z/
├── run.py                 # punto de entrada
├── config.py              # configuración por entorno
├── requirements.txt
├── render.yaml            # despliegue automático en Render
├── build.sh               # comandos de construcción para Render
├── herramientas/          # scripts para comprimir el video
├── tests/                 # pruebas con pytest
└── app/
    ├── __init__.py        # create_app()  (Application Factory)
    ├── extensions.py      # db, migrate, login_manager, csrf
    ├── models/            # las 12 tablas
    ├── commands.py        # flask init-db / flask seed
    ├── decorators.py      # @rol_requerido(...)
    ├── main/              # blueprint: landing
    ├── auth/              # blueprint: login, registro
    ├── catalogo/          # blueprint: catálogo y carrito
    ├── pedidos/           # blueprint: pedidos y pagos
    ├── admin/             # blueprint: panel, CRUD, compras, inventario, usuarios
    ├── templates/         # Jinja2 + Bootstrap 5
    └── static/
        ├── css/app.css    # estilos y animaciones
        ├── js/app.js      # interacciones (sin librerías extra)
        ├── vendor/        # Bootstrap, iconos y Chart.js incluidos (funciona sin internet)
        ├── img/           # hero-poster.jpg, favicon
        └── video/         # aquí va hero.mp4
```

---

## 1. Instalar lo necesario (una sola vez)

1. **Python 3.11 o 3.12**: https://www.python.org/downloads/ (en Windows marca *Add Python to PATH*).
2. **Git**: https://git-scm.com/downloads
3. **VS Code** (recomendado): https://code.visualstudio.com/
4. **ffmpeg** (solo para comprimir el video): https://ffmpeg.org/download.html  (en Windows también `winget install ffmpeg`).
5. Una cuenta en **GitHub** y otra en **Render** (puedes entrar a Render con tu cuenta de GitHub).

Comprueba en una terminal:

```bash
python --version
git --version
```

---

## 2. Ejecutar el proyecto en tu computadora

1. Descomprime `metalurgia_z.zip` y abre la carpeta `metalurgia_z` en VS Code.
2. Abre la terminal (Ctrl + ñ) y crea un entorno virtual:

   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # Mac / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```
   Verás `(venv)` al inicio de la línea.

3. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
4. Copia el archivo de configuración:
   ```bash
   # Windows
   copy .env.example .env
   # Mac / Linux
   cp .env.example .env
   ```
   Sin `DATABASE_URL` se usa SQLite (un archivo `metalurgia_z.db`), ideal para desarrollar.

5. Crea las tablas y carga datos de ejemplo:
   ```bash
   flask --app run.py init-db
   flask --app run.py seed
   ```
6. Arranca el servidor:
   ```bash
   flask --app run.py run --debug
   ```
7. Abre http://127.0.0.1:5000

### Usuarios de prueba

| Rol | Usuario | Contraseña |
|---|---|---|
| Administrador | `admin` | `admin123` |
| Vendedor | `vendedor` | `vendedor123` |
| Cliente | `cliente` | `cliente123` |

Cambia estas contraseñas antes de mostrar el sistema en público (Gestión > Usuarios, o crea otros).

### Verlo en tu celular (misma red Wi-Fi)

```bash
flask --app run.py run --debug --host 0.0.0.0
```
Busca la IP de tu PC (`ipconfig` en Windows, `ifconfig` en Mac/Linux), por ejemplo `192.168.1.15`, y abre en el celular `http://192.168.1.15:5000`. Si no carga, permite Python en el firewall de Windows.

### Pruebas automáticas

```bash
pip install pytest
pytest
```
Deben salir 6 pruebas en verde (landing, catálogo, permisos por rol, flujo de compra que descuenta stock y todas las páginas de gestión).

---

## 3. El video del landing

### ¿Se verá en el celular?
Sí, si se cumplen tres reglas que el proyecto ya aplica:
- El `<video>` tiene `autoplay muted loop playsinline`. **Sin `muted` y `playsinline`, iPhone y Android no lo reproducen solo.** Por eso el video no debe tener audio.
- Tiene un `poster` (imagen) que se ve mientras carga, y en celulares con *ahorro de datos* o con *reducir movimiento* activado se muestra solo la imagen.
- El video se pausa solo cuando sales del hero (ahorra batería y datos) y hay un botón para pausarlo.

### ¿Lo aguanta Render?
Sí, con un video liviano. Lo que importa es el **peso del archivo**:

| Peso | Recomendación |
|---|---|
| Menos de 4 MB | Ideal. Ponlo en `app/static/video/hero.mp4` y súbelo con el proyecto. |
| 4 a 8 MB | Funciona, pero tarda en datos móviles. Comprímelo más. |
| Más de 8 MB | Súbelo a un servicio externo (Cloudinary, gratis) y pon la URL en `HERO_VIDEO_URL`. |

Además, GitHub no acepta archivos de más de 100 MB, y cada visita descarga el video completo: un video pesado gasta el ancho de banda mensual de Render.

### Cómo prepararlo
1. Elige un clip de 8 a 15 segundos (soldadura, chispas, corte de metal, el local). Sin personas hablando: va sin audio.
2. Comprímelo con el script incluido (requiere ffmpeg). Desde la carpeta del proyecto:
   ```bash
   # Windows
   herramientas\comprimir_video.bat C:\ruta\a\mi_video.mp4
   # Mac / Linux
   ./herramientas/comprimir_video.sh ~/Descargas/mi_video.mp4
   ```
   Esto crea `app/static/video/hero.mp4` (720p, sin audio, H.264 con *faststart* para que empiece rápido) y `app/static/img/hero-poster.jpg` (primer fotograma).
3. Recarga la página. Si el archivo existe, el landing lo usa automáticamente; si no existe, muestra la imagen.
4. Si aún pesa mucho, sube `-crf 28` a `-crf 30` o `32` en el script (más número = menos peso).

### Opción con Cloudinary (video pesado)
1. Crea una cuenta gratis en https://cloudinary.com y sube el video en *Media Library*.
2. Copia la URL del video. Puedes agregar `q_auto` a la URL para que Cloudinary lo optimice: `.../video/upload/q_auto/mi_video.mp4`.
3. En Render > tu servicio > *Environment*, crea `HERO_VIDEO_URL` con esa URL. (En local, ponla en `.env`.)

---

## 4. Subir el código a GitHub

1. En GitHub crea un repositorio **público** llamado `metalurgia-z` (sin README, porque ya lo tienes).
2. En la terminal, dentro de la carpeta del proyecto:
   ```bash
   git init
   git add .
   git commit -m "Proyecto inicial Metalurgia Z"
   git branch -M main
   git remote add origin https://github.com/TU_USUARIO/metalurgia-z.git
   git push -u origin main
   ```
   El `.gitignore` ya evita subir `venv/`, `.env` y la base SQLite.

---

## 5. Publicar en Render

### Opción A: automática con `render.yaml` (recomendada)
1. Entra a https://dashboard.render.com > **New** > **Blueprint**.
2. Conecta tu repositorio `metalurgia-z`. Render lee `render.yaml` y crea:
   - una base de datos PostgreSQL gratis (`metalurgia-z-db`),
   - el servicio web con Gunicorn, una `SECRET_KEY` aleatoria y la `DATABASE_URL` conectada.
3. Si te pide `HERO_VIDEO_URL`, déjalo vacío (usa el video local) o pon la URL de Cloudinary.
4. Pulsa **Apply**. El primer despliegue tarda unos minutos: instala dependencias, crea las tablas y carga los datos de ejemplo (`build.sh`).
5. Abre la URL `https://metalurgia-z-xxxx.onrender.com`.

### Opción B: manual
1. **New > PostgreSQL**, plan Free. Copia la *Internal Database URL*.
2. **New > Web Service**, elige el repositorio y configura:
   - Runtime: Python 3
   - Build Command: `./build.sh`
   - Start Command: `gunicorn run:app --workers 2 --timeout 60`
3. En *Environment* agrega:
   - `FLASK_ENV_NAME` = `production`
   - `SECRET_KEY` = una frase larga cualquiera
   - `DATABASE_URL` = la URL interna de la base
   - `PYTHON_VERSION` = `3.12.7`
4. **Create Web Service**.

### Cada vez que cambies algo
```bash
git add .
git commit -m "Describe tu cambio"
git push
```
Render vuelve a desplegar solo.

### Lo que debes saber del plan gratis de Render
- El servicio **se duerme tras 15 minutos sin visitas** y tarda cerca de **1 minuto en despertar**. Antes de presentar, abre la página un par de minutos antes.
- La **base PostgreSQL gratis vence a los 30 días** de creada (hay 14 días de gracia). Para la entrega, crea la base cerca de la fecha o crea una nueva y vuelve a correr `seed`.
- El disco es **temporal**: las imágenes de productos que subas desde el panel **se borran** al redesplegar o cuando el servicio se duerme. Para la demo, guarda las imágenes dentro de `app/static/img/` y súbelas con Git, o en una mejora futura guárdalas en Cloudinary.
- El video y los archivos estáticos sí se mantienen, porque vienen en el repositorio.

Fuente: https://render.com/docs/free

---

## 6. Plan de trabajo sugerido (cómo ir haciéndolo)

Repártanse las fases entre las 3 integrantes. Cada fase se prueba en local antes de hacer `git push`.

| Fase | Qué hacer | Archivos principales |
|---|---|---|
| 1. Arranque | Correr el proyecto en local, crear el repo y desplegar en Render tal cual. Así confirman desde el día 1 que el despliegue funciona. | todo |
| 2. Identidad | Cambiar textos, teléfono, dirección y colores (variables `--ember`, `--bg` al inicio de `app.css`). | `partials/footer.html`, `main/index.html`, `static/css/app.css` |
| 3. Video | Grabar o conseguir el clip, comprimirlo y probarlo en el celular. | `static/video/`, `static/img/` |
| 4. Datos reales | Cargar categorías, proveedores y productos reales con fotos. Ajustar `commands.py` si quieren otros datos de ejemplo. | `app/commands.py` |
| 5. Pruebas | Recorrer el flujo completo: registro > carrito > pedido > pago > entrega; compra a proveedor; ajuste de inventario. Revisar el panel. Correr `pytest`. | `tests/` |
| 6. Migraciones (opcional) | Si cambian columnas de una tabla: `flask --app run.py db init` (una vez), `db migrate -m "mensaje"`, `db upgrade`. | `migrations/` |
| 7. Postman | Probar endpoints, por ejemplo `POST /catalogo/carrito/agregar/<id>` con cabecera `X-Requested-With: fetch` (responde JSON). | |
| 8. Entrega | Reemplazar los wireframes del documento por capturas reales (PC y celular), y poner el enlace de GitHub y de Render. | documento |

### Dónde tocar cada animación
- **Aparición al hacer scroll**: agrega `data-reveal="up"` (o `left`, `right`, `zoom`, `fade`) a cualquier elemento. Para escalonar: `style="--d: 200ms"`.
- **Contadores**: `<div data-count="150">0</div>` (con `data-prefix="Bs. "` y `data-decimals="2"` si es dinero).
- **Efecto 3D**: clase `tilt` en una tarjeta (solo se activa con mouse; en celular queda quieta para no molestar).
- **Botón magnético**: clase `magnetic`.
- **Chispas**: `<canvas id="sparks">` en el hero; en celular usa menos partículas.
- Todas las animaciones se apagan solas si el usuario tiene activado *reducir movimiento* en su teléfono o computadora.

---

## 7. Problemas comunes

| Problema | Solución |
|---|---|
| `flask` no se reconoce | Activa el entorno virtual (`venv\Scripts\activate`). |
| En PowerShell no deja activar el venv | Ejecuta una vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `./build.sh: Permission denied` en Render | En tu PC: `git update-index --chmod=+x build.sh`, luego commit y push. |
| El video no se reproduce en iPhone | Verifica que sea `.mp4` H.264 (usa el script) y que el tag tenga `muted playsinline`. |
| Render muestra error 500 | Revisa *Logs* en Render. Lo más común: falta `DATABASE_URL` o `SECRET_KEY`. |
| Quiero reiniciar los datos en local | Borra `metalurgia_z.db` y corre de nuevo `init-db` y `seed`. |
| CSRF token missing | Todo formulario POST necesita `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`. |
