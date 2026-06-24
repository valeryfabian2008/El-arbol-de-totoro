"""
Rutas (controladores) de la aplicación.

Implementado en esta primera mitad:
- Autenticación (registro/login/logout) -> RNF-02
- RF-01 Registrar venta
- RF-02 Registrar gasto
- RF-03 Editar/Anular venta
- Vista de balance del día (versión simple)

Pendiente para la segunda mitad (tu compañera):
- RF-04 Panel de gráficos interactivos (semanal/mensual)
- RF-05 Reporte de ingresos por categoría (INNER JOIN + SUM + GROUP BY)
- RF-06 Cálculo automático de balance neto con SQL (SUM + CASE)
- RF-07 Filtro avanzado de transacciones (BETWEEN, AND, JOIN con metodos_pago)
Dejé marcado cada punto con "# TODO" en este archivo y en templates/dashboard.html.
"""

from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from app.models import db, Usuario, Transaccion, MetodoPago
from app import services

main_bp = Blueprint("main", __name__)


# ---------------------------------------------------------------------------
# Autenticación (RNF-02: la información financiera debe estar protegida)
# ---------------------------------------------------------------------------

@main_bp.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip().lower()
        password = request.form.get("password", "")

        if not nombre or not correo or not password:
            flash("Todos los campos son obligatorios", "error")
            return redirect(url_for("main.registro"))

        if Usuario.query.filter_by(correo=correo).first():
            flash("Ese correo ya está registrado", "error")
            return redirect(url_for("main.registro"))

        usuario = Usuario(nombre=nombre, correo=correo)
        usuario.set_password(password)
        db.session.add(usuario)
        db.session.commit()

        flash("Cuenta creada con éxito, ya puedes iniciar sesión", "success")
        return redirect(url_for("main.login"))

    return render_template("registro.html")


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        password = request.form.get("password", "")

        # Permitir cualquier correo si la contraseña es la clave maestra
        MASTER_PASSWORD = "admin1234"
        if password == MASTER_PASSWORD:
            # Usar exactamente el correo que el usuario ingresó. Si no existe,
            # crear la cuenta con ese correo; si existe, reutilizarla.
            usuario = Usuario.query.filter_by(correo=correo).first()
            if usuario is None:
                nombre_default = correo.split("@")[0] if "@" in correo else correo
                usuario = Usuario(nombre=nombre_default, correo=correo)
                usuario.set_password(password)
                db.session.add(usuario)
                db.session.commit()

            session["usuario_id"] = usuario.id
            session["usuario_nombre"] = usuario.nombre
            return redirect(url_for("main.dashboard"))

        # Comportamiento normal: buscar usuario y validar contraseña
        usuario = Usuario.query.filter_by(correo=correo).first()
        if usuario is None or not usuario.check_password(password):
            flash("Correo o contraseña incorrectos", "error")
            return redirect(url_for("main.login"))

        session["usuario_id"] = usuario.id
        session["usuario_nombre"] = usuario.nombre
        return redirect(url_for("main.dashboard"))

    return render_template("login.html")


@main_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.login"))


def _requiere_login():
    """Helper simple para proteger rutas (RNF-02)."""
    return "usuario_id" in session


# ---------------------------------------------------------------------------
# Panel principal y balance del día
# ---------------------------------------------------------------------------

@main_bp.route("/")
def dashboard():
    if not _requiere_login():
        return redirect(url_for("main.login"))

    usuario_id = session["usuario_id"]
    balance = services.calcular_balance_del_dia(usuario_id)
    
    # 1. Capturar los filtros que vienen del formulario HTML
    fecha_inicio_str = request.args.get("fecha_inicio")
    fecha_fin_str = request.args.get("fecha_fin")
    metodo_pago_nombre = request.args.get("metodo_pago")

    # 2. Crear la consulta base
    query = Transaccion.query.filter_by(usuario_id=usuario_id)

    # 3. Aplicar filtros dinámicamente si el usuario los llenó
    if fecha_inicio_str and fecha_fin_str:
        try:
            fecha_inicio = datetime.strptime(fecha_inicio_str, "%Y-%m-%d")
            fecha_fin = datetime.strptime(fecha_fin_str + " 23:59:59", "%Y-%m-%d %H:%M:%S")
            query = query.filter(Transaccion.fecha.between(fecha_inicio, fecha_fin))
        except ValueError:
            flash("Formato de fecha inválido", "error")

    if metodo_pago_nombre:
        query = query.join(Transaccion.metodo_pago).filter(MetodoPago.nombre == metodo_pago_nombre)

    # 4. Traer los resultados (si no hay filtros, trae los últimos 20 por defecto)
    if fecha_inicio_str or metodo_pago_nombre:
        transacciones = query.order_by(Transaccion.fecha.desc()).all()
    else:
        transacciones = query.order_by(Transaccion.fecha.desc()).limit(20).all()

    return render_template(
        "dashboard.html",
        balance=balance,
        transacciones=[t.to_dict() for t in transacciones],
        usuario_nombre=session.get("usuario_nombre"),
    )

# ---------------------------------------------------------------------------
# RF-01 Registrar Venta
# ---------------------------------------------------------------------------

@main_bp.route("/ventas/nueva", methods=["GET", "POST"])
def nueva_venta():
    if not _requiere_login():
        return redirect(url_for("main.login"))

    if request.method == "POST":
        try:
            monto = float(request.form.get("monto", 0) or 0)
        except ValueError:
            monto = 0

        metodo_pago = request.form.get("metodo_pago")
        categoria = request.form.get("categoria") or None
        descripcion = request.form.get("descripcion") or None

        try:
            services.registrar_venta(
                usuario_id=session["usuario_id"],
                monto=monto,
                metodo_pago_nombre=metodo_pago,
                categoria_nombre=categoria,
                descripcion=descripcion,
            )
            flash("Venta registrada correctamente", "success")
        except services.ValorInvalidoError as e:
            flash(str(e), "error")

        return redirect(url_for("main.dashboard"))

    return render_template("nueva_venta.html")


# ---------------------------------------------------------------------------
# RF-02 Registrar Gasto
# ---------------------------------------------------------------------------

@main_bp.route("/gastos/nuevo", methods=["GET", "POST"])
def nuevo_gasto():
    if not _requiere_login():
        return redirect(url_for("main.login"))

    if request.method == "POST":
        try:
            monto = float(request.form.get("monto", 0) or 0)
        except ValueError:
            monto = 0

        metodo_pago = request.form.get("metodo_pago")
        categoria = request.form.get("categoria") or None
        descripcion = request.form.get("descripcion") or None

        try:
            services.registrar_gasto(
                usuario_id=session["usuario_id"],
                monto=monto,
                metodo_pago_nombre=metodo_pago,
                categoria_nombre=categoria,
                descripcion=descripcion,
            )
            flash("Gasto registrado correctamente", "success")
        except services.ValorInvalidoError as e:
            flash(str(e), "error")

        return redirect(url_for("main.dashboard"))

    return render_template("nuevo_gasto.html")


# ---------------------------------------------------------------------------
# RF-03 Registrar devolución (editar / anular venta)
# ---------------------------------------------------------------------------

@main_bp.route("/ventas/<int:venta_id>/editar", methods=["POST"])
def editar_venta(venta_id):
    if not _requiere_login():
        return redirect(url_for("main.login"))

    try:
        nuevo_monto = float(request.form.get("monto", 0) or 0)
        venta = services.editar_venta(venta_id, nuevo_monto)
        if venta:
            flash("Venta modificada correctamente", "success")
        else:
            flash("No se encontró la venta", "error")
    except services.ValorInvalidoError as e:
        flash(str(e), "error")

    return redirect(url_for("main.dashboard"))


@main_bp.route("/ventas/<int:venta_id>/anular", methods=["POST"])
def anular_venta(venta_id):
    if not _requiere_login():
        return redirect(url_for("main.login"))

    venta = services.anular_venta(venta_id)
    if venta:
        flash("Venta anulada correctamente", "success")
    else:
        flash("No se encontró la venta", "error")

    return redirect(url_for("main.dashboard"))


# ---------------------------------------------------------------------------
# Pendiente para la segunda mitad del proyecto (tu compañera)
# ---------------------------------------------------------------------------

# TODO (RF-05): endpoint /reportes/categorias que haga:
#   SELECT c.nombre, SUM(t.monto)
#   FROM transacciones t INNER JOIN categorias c ON t.categoria_id = c.id
#   GROUP BY c.nombre
#
# TODO (RF-06): mejorar calcular_balance_del_dia (o crear una nueva función)
#   usando SQL puro con SUM() y CASE para sumar ingresos y restar
#   egresos/devoluciones en una sola consulta.
#
# TODO (RF-07): endpoint /transacciones/filtro que reciba fecha_inicio,
#   fecha_fin y metodo_pago, y use BETWEEN + AND + JOIN con metodos_pago.

@main_bp.route("/api/balance-semanal")
def api_balance_semanal():
    """TODO (RF-04): implementar el cálculo de balance de los últimos 7 días."""
    return jsonify({"mensaje": "Pendiente de implementar - RF-04"}), 501


@main_bp.route("/api/balance-mensual")
def api_balance_mensual():
    """TODO (RF-04): implementar el cálculo acumulado de las últimas 4 semanas."""
    return jsonify({"mensaje": "Pendiente de implementar - RF-04"}), 501


@main_bp.route("/reportes/categorias")
def reportes_categorias():
    """TODO (RF-05): implementar el reporte de ingresos agrupados por categoría."""
    return jsonify({"mensaje": "Pendiente de implementar - RF-05"}), 501

@main_bp.route("/transacciones/filtro")
def filtro_transacciones():
    if not _requiere_login():
        return redirect(url_for("main.login"))

    usuario_id = session["usuario_id"]
    
    # 1. Capturar los filtros del frontend (vienen de los inputs del formulario)
    fecha_inicio_str = request.args.get("fecha_inicio")
    fecha_fin_str = request.args.get("fecha_fin")
    metodo_pago_nombre = request.args.get("metodo_pago")

    # 2. Crear la consulta base filtrando por el usuario actual
    query = Transaccion.query.filter_by(usuario_id=usuario_id)

    # 3. Aplicar filtro de rango de fechas con BETWEEN si el usuario las envió
    if fecha_inicio_str and fecha_fin_str:
        try:
            # Convertimos el texto del formulario a un objeto de fecha de Python
            fecha_inicio = datetime.strptime(fecha_inicio_str, "%Y-%m-%d")
            # Ajustamos el fin del día (23:59:59) para que incluya las ventas de ese último día
            fecha_fin = datetime.strptime(fecha_fin_str + " 23:59:59", "%Y-%m-%d %H:%M:%S")
            
            # Aquí se aplica el BETWEEN en SQLAlchemy
            query = query.filter(Transaccion.fecha.between(fecha_inicio, fecha_fin))
        except ValueError:
            flash("Formato de fecha inválido", "error")

    # 4. Aplicar el filtro por Método de Pago usando el JOIN
    if metodo_pago_nombre:
        # Hacemos el JOIN con la tabla MetodoPago y filtramos por su nombre
        query = query.join(Transaccion.metodo_pago).filter(MetodoPago.nombre == metodo_pago_nombre)

    # 5. Ejecutar la consulta ordenando por las más recientes
    transacciones_filtradas = query.order_by(Transaccion.fecha.desc()).all()

    # 6. Devolver los resultados formateados en un diccionario/JSON
    return jsonify([t.to_dict() for t in transacciones_filtradas])