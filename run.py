"""
Punto de entrada del Sistema de Registrador de Flujos de Dinero.

Cómo ejecutar:
    1. python -m venv venv
    2. venv\\Scripts\\activate      (Windows)  /  source venv/bin/activate (Mac/Linux)
    3. pip install -r requirements.txt
    4. python run.py
    5. Abrir http://127.0.0.1:5000 en el navegador
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
