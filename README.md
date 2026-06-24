# 🌳 El Árbol de Totoro — Sistema de Registrador de Flujos de Dinero

Proyecto basado en la Especificación de Requerimientos de Software (ERS) del curso.
Hecho en **Python + Flask** (backend) con **SQLite** como base de datos, listo para abrir en Visual Studio / VS Code.

## Cómo ejecutarlo

1. Abre la carpeta del proyecto en Visual Studio Code.
2. Crea un entorno virtual (recomendado):
   ```
   python -m venv venv
   venv\Scripts\activate        # Windows
   source venv/bin/activate     # Mac/Linux
   ```
3. Instala las dependencias:
   ```
   pip install -r requirements.txt
   ```
4. Ejecuta la aplicación:
   ```
   python run.py
   ```
5. Abre el navegador en `http://127.0.0.1:5000`

La base de datos SQLite (`database/totoro.db`) se crea automáticamente la primera vez que ejecutas el proyecto, no necesitas instalar nada más (no requiere MySQL/PostgreSQL).

## Estructura del proyecto

```
totoro_proyecto/
├── app/
│   ├── __init__.py        -> Application factory (crea la app Flask)
│   ├── models.py          -> Modelos de la base de datos (tablas)
│   ├── services.py        -> Lógica de negocio (registrar venta, gasto, etc.)
│   ├── routes.py          -> Rutas/controladores (las URLs de la app)
│   ├── templates/         -> Vistas HTML (Jinja2)
│   └── static/css/        -> Estilos
├── database/               -> Aquí se crea automáticamente totoro.db
├── requirements.txt
└── run.py                  -> Punto de entrada
```

## ✅ Lo que YA está implementado (primera mitad)

| Requerimiento | Descripción | Dónde está |
|---|---|---|
| RNF-02 | Login / registro de usuario (seguridad) | `routes.py` (registro, login, logout) |
| RF-01 | Registrar Venta | `services.registrar_venta()` + `/ventas/nueva` |
| RF-02 | Registrar Gasto | `services.registrar_gasto()` + `/gastos/nuevo` |
| RF-03 | Editar / Anular venta (devolución) | `services.editar_venta()`, `services.anular_venta()` |
| RNF-03 | No se pierde información | Las ventas anuladas se marcan como "anulada", nunca se borran de la BD |
| — | Panel con balance del día (ventas, gastos, devoluciones, neto) | `dashboard.html` |

Las validaciones de monto (no puede ser vacío o menor a cero) y los mensajes de error/éxito exactos del documento ("Venta registrada correctamente", "El monto debe ser mayor a cero", etc.) ya están implementados.

## 🚧 Lo que falta (segunda mitad, para tu compañera)

Busca los comentarios `# TODO` en `app/routes.py` y `app/templates/dashboard.html`, ahí están marcados los puntos exactos donde debe trabajar:

| Requerimiento | Descripción | Sugerencia |
|---|---|---|
| RF-04 | Panel de gráficos interactivos (semanal / mensual) | Usar Chart.js en el frontend, completar los endpoints `/api/balance-semanal` y `/api/balance-mensual` que ya están creados (devuelven error 501 "pendiente") |
| RF-05 | Reporte de ingresos por categoría | Completar `/reportes/categorias` con un INNER JOIN entre `transacciones` y `categorias`, SUM() y GROUP BY |
| RF-06 | Cálculo de balance neto con SQL puro | Mejorar `calcular_balance_del_dia()` en `services.py` usando SUM() + CASE en una sola consulta SQL |
| RF-07 | Filtro avanzado de transacciones | Completar `/transacciones/filtro` usando BETWEEN para fechas y JOIN con `metodos_pago` |

Las tablas `Categoria` y `MetodoPago` (en `models.py`) ya están listas para usarse en estos reportes, no hace falta crear nada nuevo en la base de datos.

## Notas técnicas

- El proyecto usa **Flask-SQLAlchemy** como ORM, así que las consultas se pueden hacer con sintaxis Python (`Transaccion.query...`) o con SQL puro si lo prefieren (`db.session.execute(text("SELECT ..."))`).
- Las contraseñas se guardan con hash (`werkzeug.security`), nunca en texto plano.
- Si necesitan reiniciar la base de datos desde cero, simplemente borren el archivo `database/totoro.db` y vuelvan a correr `python run.py`.
