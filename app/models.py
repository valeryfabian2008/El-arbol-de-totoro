from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class Usuario(db.Model):
    """Usuario autenticado del sistema (RNF-02)."""

    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    correo = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)

    transacciones = db.relationship("Transaccion", backref="usuario", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class MetodoPago(db.Model):
    """Métodos de pago disponibles (efectivo, transferencia, etc.)."""

    __tablename__ = "metodos_pago"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)

    transacciones = db.relationship("Transaccion", backref="metodo_pago", lazy=True)


class Categoria(db.Model):
    """
    Categorías financieras usadas para agrupar ingresos/gastos.
    Necesaria para RF-05 (Reporte de Ingresos por Categoría), que
    implementará tu compañera, pero la tabla se deja lista desde ya.
    """

    __tablename__ = "categorias"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # 'ingreso' o 'gasto'

    transacciones = db.relationship("Transaccion", backref="categoria", lazy=True)


class Transaccion(db.Model):
    """
    Tabla central de movimientos: ventas, gastos y devoluciones.

    tipo:
        'venta'       -> suma al balance (RF-01)
        'gasto'       -> resta al balance (RF-02)
        'devolucion'  -> anula/resta una venta existente (RF-03)

    estado:
        'activa'   -> transacción vigente
        'editada'  -> fue modificada (mantiene historial simple)
        'anulada'  -> fue eliminada lógicamente (no se borra de la BD,
                      así se respeta RNF-03: los datos no se pierden)
    """

    __tablename__ = "transacciones"

    id = db.Column(db.Integer, primary_key=True)
    tipo = db.Column(db.String(20), nullable=False)
    monto = db.Column(db.Numeric(12, 2), nullable=False)
    descripcion = db.Column(db.String(255), nullable=True)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    estado = db.Column(db.String(20), default="activa")

    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    metodo_pago_id = db.Column(db.Integer, db.ForeignKey("metodos_pago.id"), nullable=False)
    categoria_id = db.Column(db.Integer, db.ForeignKey("categorias.id"), nullable=True)

    # Si esta transacción es una devolución, referencia a la venta original
    venta_relacionada_id = db.Column(db.Integer, db.ForeignKey("transacciones.id"), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "tipo": self.tipo,
            "monto": float(self.monto),
            "descripcion": self.descripcion,
            "fecha": self.fecha.strftime("%Y-%m-%d %H:%M"),
            "estado": self.estado,
            "metodo_pago": self.metodo_pago.nombre if self.metodo_pago else None,
            "categoria": self.categoria.nombre if self.categoria else None,
        }
