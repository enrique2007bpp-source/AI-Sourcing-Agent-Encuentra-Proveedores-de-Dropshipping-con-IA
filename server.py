"""
server.py - Punto de entrada principal del AI Sourcing Agent.

Configura logging, monta la aplicación FastAPI desde api.py,
sirve los archivos estáticos del frontend y arranca el servidor.
"""

import os
import logging
import sys

import uvicorn
from fastapi.staticfiles import StaticFiles

from api import crear_app

# ============================================================================
# Configuración de logging
# ============================================================================

def configurar_logging(nivel: str = "INFO") -> None:
    """
    Configura el sistema de logging para toda la aplicación.
    """
    formato = "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s"
    fecha_formato = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=getattr(logging, nivel.upper(), logging.INFO),
        format=formato,
        datefmt=fecha_formato,
        handlers=[
            logging.StreamHandler(sys.stdout),
        ],
    )

    # Reducir verbosidad de librerías externas
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


# ============================================================================
# Crear y configurar la aplicación
# ============================================================================

# Configurar logging antes de todo
configurar_logging(os.environ.get("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

# Crear la app FastAPI
app = crear_app()

# Montar archivos estáticos del frontend
directorio_static = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if os.path.exists(directorio_static):
    app.mount("/static", StaticFiles(directory=directorio_static, html=True), name="static")
    logger.info(f"Frontend montado desde: {directorio_static}")
else:
    logger.warning(f"Directorio de archivos estáticos no encontrado: {directorio_static}")


# Ruta raíz redirige al frontend
@app.get("/")
async def root():
    """Redirige a la interfaz del frontend."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/static/index.html")


# ============================================================================
# Punto de entrada
# ============================================================================

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))

    logger.info(f"Iniciando AI Sourcing Agent en http://{host}:{port}")
    logger.info(f"Documentación API en http://{host}:{port}/docs")
    logger.info(f"Frontend en http://{host}:{port}/static/index.html")

    uvicorn.run(
        "server:app",
        host=host,
        port=port,
        reload=True,
        log_level="info",
    )
