"""
api.py - API REST con FastAPI para el AI Sourcing Agent.

Define los endpoints de la API:
- POST /analyze: Analiza una consulta del usuario y retorna proveedores recomendados
- GET /health: Endpoint de salud para verificar que el servicio está activo
"""

import logging
import time
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from brain import analyze_request

logger = logging.getLogger(__name__)


# ============================================================================
# Modelos de datos (Request / Response)
# ============================================================================

class AnalyzeRequest(BaseModel):
    """Modelo de entrada para el endpoint de análisis."""
    query: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Consulta del usuario describiendo qué producto quiere vender",
        examples=["quiero vender mochilas en europa"],
    )


class SupplierResponse(BaseModel):
    """Modelo de un proveedor en la respuesta."""
    nombre: str
    web: Optional[str] = None
    descripcion: Optional[str] = None
    localizacion: Optional[str] = None
    trust_score: int = 0
    pros: list = []
    contras: list = []
    nivel_confianza: Optional[str] = None
    tiempo_envio: Optional[str] = None
    moq: Optional[str] = None


class AnalyzeResponse(BaseModel):
    """Modelo de respuesta del endpoint de análisis."""
    status: str
    best_supplier: Optional[dict] = None
    alternatives: list = []
    reasoning: str = ""
    scores: dict = {}
    interpretacion: dict = {}
    total_proveedores_analizados: int = 0
    resumen: str = ""
    tiempo_procesamiento: Optional[float] = None


class HealthResponse(BaseModel):
    """Modelo de respuesta del endpoint de salud."""
    status: str = "ok"
    servicio: str = "AI Sourcing Agent"
    version: str = "1.0.0"


# ============================================================================
# Crear aplicación FastAPI
# ============================================================================

def crear_app() -> FastAPI:
    """
    Crea y configura la aplicación FastAPI con todos los middlewares y rutas.
    """
    app = FastAPI(
        title="AI Sourcing Agent API",
        description=(
            "API inteligente para encontrar y evaluar proveedores de dropshipping. "
            "Analiza tu idea de producto y encuentra los mejores proveedores."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Configurar CORS para permitir peticiones desde el frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # -----------------------------------------------------------------------
    # Endpoint: POST /analyze
    # -----------------------------------------------------------------------
    @app.post("/analyze", response_model=AnalyzeResponse)
    async def analyze(request: AnalyzeRequest):
        """
        Analiza una consulta del usuario para encontrar los mejores proveedores.
        
        Recibe una descripción en lenguaje natural de lo que el usuario quiere
        vender y retorna un análisis completo con proveedores recomendados,
        scores de confianza y razonamiento.
        """
        logger.info(f"Recibida consulta: '{request.query}'")
        inicio = time.time()

        try:
            resultado = analyze_request(request.query)

            tiempo = round(time.time() - inicio, 2)
            resultado["tiempo_procesamiento"] = tiempo

            logger.info(f"Consulta procesada en {tiempo}s")
            return AnalyzeResponse(**resultado)

        except Exception as e:
            logger.error(f"Error procesando consulta: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail={
                    "error": "Error interno procesando la consulta",
                    "mensaje": str(e),
                },
            )

    # -----------------------------------------------------------------------
    # Endpoint: GET /health
    # -----------------------------------------------------------------------
    @app.get("/health", response_model=HealthResponse)
    async def health():
        """
        Endpoint de salud. Retorna el estado del servicio.
        """
        return HealthResponse()

    return app
