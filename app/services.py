"""
Lógica de negocio de transacciones (capa "service").

Mantener esta lógica separada de las rutas (routes.py) facilita que
otra persona del equipo (tu compañera) agregue después los reportes
y filtros (RF-04 a RF-07) sin tener que tocar este archivo.
"""

from datetime import datetime
from app.models import db, Transaccion, MetodoPago, Categoria


class ValorInvalidoError(Exception):
    """Se lanza cuando el monto ingresado no es válido (RF-01 / RF-02, Escenario 2)."""
    pass


def registrar_venta(usuario_id, monto, metodo_pago_nombre, categoria_nombre=None, descripcion=None):
    """
    RF-01 - Registrar Venta.
    Crea una transacción de tipo 'venta' y la suma al balance del día.
    """
    if monto is None or monto <= 0:
        raise ValorInvalidoError("El monto debe ser mayor a cero")

    metodo = _obtener_o_crear_metodo_pago(metodo_pago_nombre)
    categoria = _obtener_o_crear_categoria(categoria_nombre, tipo="ingreso") if categoria_nombre else None

    venta = Transaccion(
        tipo="venta",
        monto=monto,
        descripcion=descripcion,
        usuario_id=usuario_id,
        metodo_pago_id=metodo.id,
        categoria_id=categoria.id if categoria else None,
        estado="activa",
    )
    db.session.add(venta)
    db.session.commit()
    return venta


def registrar_gasto(usuario_id, monto, metodo_pago_nombre, categoria_nombre=None, descripcion=None):
    """
    RF-02 - Registrar Gasto.
    Crea una transacción de tipo 'gasto' y la resta al balance del día.
    """
    if monto is None or monto <= 0:
        raise ValorInvalidoError("El monto debe ser mayor a cero")

    metodo = _obtener_o_crear_metodo_pago(metodo_pago_nombre)
    categoria = _obtener_o_crear_categoria(categoria_nombre, tipo="gasto") if categoria_nombre else None

    gasto = Transaccion(
        tipo="gasto",
        monto=monto,
        descripcion=descripcion,
        usuario_id=usuario_id,
        metodo_pago_id=metodo.id,
        categoria_id=categoria.id if categoria else None,
        estado="activa",
    )
    db.session.add(gasto)
    db.session.commit()
    return gasto


def editar_venta(venta_id, nuevo_monto):
    """
    RF-03, Escenario 1 - Editar venta.
    """
    venta = Transaccion.query.get(venta_id)
    if venta is None or venta.tipo != "venta":
        return None
    if nuevo_monto is None or nuevo_monto <= 0:
        raise ValorInvalidoError("El monto debe ser mayor a cero")

    venta.monto = nuevo_monto
    venta.estado = "editada"
    db.session.commit()
    return venta


def anular_venta(venta_id):
    """
    RF-03, Escenario 2 - Eliminar/anular venta.
    No se borra físicamente de la base de datos (RNF-03: no se debe
    perder información), solo se marca como 'anulada' y se descuenta
    del balance.
    """
    venta = Transaccion.query.get(venta_id)
    if venta is None or venta.tipo != "venta":
        return None

    venta.estado = "anulada"
    db.session.commit()
    return venta


def calcular_balance_del_dia(usuario_id, fecha=None):
    """
    Calcula el balance neto del día: ventas activas - gastos - devoluciones.
    Esta es una versión simple para mostrar en pantalla. El cálculo más
    completo con SUM()/CASE de SQL (RF-06) y los filtros por
    semana/mes (RF-04, RF-07) quedan para la siguiente etapa.
    """
    fecha = fecha or datetime.utcnow().date()

    transacciones = Transaccion.query.filter(
        Transaccion.usuario_id == usuario_id,
        Transaccion.estado != "anulada",
        db.func.date(Transaccion.fecha) == fecha,
    ).all()

    total_ventas = sum(float(t.monto) for t in transacciones if t.tipo == "venta")
    total_gastos = sum(float(t.monto) for t in transacciones if t.tipo == "gasto")
    total_devoluciones = sum(float(t.monto) for t in transacciones if t.tipo == "devolucion")

    balance = total_ventas - total_gastos - total_devoluciones
    return {
        "ventas": total_ventas,
        "gastos": total_gastos,
        "devoluciones": total_devoluciones,
        "balance": balance,
    }


def _obtener_o_crear_metodo_pago(nombre):
    metodo = MetodoPago.query.filter_by(nombre=nombre).first()
    if metodo is None:
        metodo = MetodoPago(nombre=nombre)
        db.session.add(metodo)
        db.session.commit()
    return metodo


def _obtener_o_crear_categoria(nombre, tipo):
    categoria = Categoria.query.filter_by(nombre=nombre).first()
    if categoria is None:
        categoria = Categoria(nombre=nombre, tipo=tipo)
        db.session.add(categoria)
        db.session.commit()
    return categoria
