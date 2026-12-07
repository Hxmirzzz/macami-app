"""
Punto de entrada para uvicorn (construye los adaptadores reales):

    uvicorn src.interface_adapters.http.server:app --reload
"""
from src.interface_adapters.http.app import create_app

app = create_app()
