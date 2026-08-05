"""
brain.py - Lógica principal y orquestación del flujo completo del AI Sourcing Agent.

Este módulo actúa como el "cerebro" del sistema. Recibe la consulta del usuario,
la interpreta, coordina la búsqueda de proveedores, su evaluación y la selección
del mejor candidato.
"""

import re
import logging
from typing import Dict, List, Optional, Any

from scraper import buscar_proveedores
from evaluator import evaluar_proveedores
from decision_engine import seleccionar_mejor_proveedor

logger = logging.getLogger(__name__)

# Diccionario de categorías de productos y sus palabras clave asociadas
CATEGORIAS_PRODUCTO = {
    "electronica": [
        "electronica", "gadgets", "tecnologia", "moviles", "celulares", "auriculares",
        "cargadores", "cables", "accesorios tech", "smartwatch", "tablet", "laptop",
        "powerbank", "led", "usb", "bluetooth", "wireless", "inalambrico"
    ],
    "moda": [
        "ropa", "moda", "camisetas", "vestidos", "zapatos", "bolsos", "mochilas",
        "gafas", "relojes", "joyeria", "pulseras", "collares", "anillos", "gorras",
        "sombreros", "cinturones", "carteras", "textil", "sneakers", "zapatillas"
    ],
    "hogar": [
        "hogar", "casa", "cocina", "decoracion", "muebles", "almacenamiento",
        "organizacion", "jardin", "iluminacion", "limpieza", "utensilios",
        "herramientas", "bano", "alfombras", "cortinas", "cojines"
    ],
    "deportes": [
        "deportes", "fitness", "gym", "yoga", "running", "ciclismo", "camping",
        "outdoor", "senderismo", "natacion", "ejercicio", "pesas", "bandas",
        "esterilla", "botella", "deporte"
    ],
    "belleza": [
        "belleza", "cosmeticos", "maquillaje", "skincare", "cuidado personal",
        "cremas", "serum", "mascarilla", "pelo", "cabello", "uñas", "perfume",
        "beauty", "salud"
    ],
    "juguetes": [
        "juguetes", "juegos", "niños", "bebes", "peluches", "puzzles",
        "educativos", "figuras", "muñecas", "construccion", "lego"
    ],
    "mascotas": [
        "mascotas", "perros", "gatos", "animales", "pet", "collar", "correa",
        "comedero", "cama mascota", "juguete mascota"
    ],
}

# Mercados conocidos y sus regiones
MERCADOS = {
    "europa": ["europa", "eu", "european", "spain", "españa", "francia", "alemania",
               "italia", "portugal", "uk", "reino unido", "holanda", "belgica"],
    "norteamerica": ["usa", "estados unidos", "eeuu", "canada", "norteamerica",
                     "america del norte", "us"],
    "latinoamerica": ["latinoamerica", "latam", "mexico", "colombia", "argentina",
                      "chile", "peru", "brasil", "america latina", "centroamerica"],
    "asia": ["asia", "china", "japon", "corea", "india", "tailandia", "vietnam",
             "indonesia", "filipinas"],
    "global": ["global", "mundial", "internacional", "worldwide", "todo el mundo"],
}


def interpretar_consulta(user_input: str) -> Dict[str, Any]:
    """
    Interpreta la consulta del usuario para extraer:
    - Tipo/categoría de producto
    - Producto específico mencionado
    - Mercado objetivo
    - Preferencias adicionales (precio, calidad, envío rápido, etc.)
    
    Args:
        user_input: Texto libre del usuario describiendo qué quiere vender
        
    Returns:
        Diccionario con la interpretación estructurada de la consulta
    """
    texto = user_input.lower().strip()
    logger.info(f"Interpretando consulta: {texto}")

    # Detectar categoría de producto
    categoria_detectada = "general"
    max_coincidencias = 0
    for categoria, palabras_clave in CATEGORIAS_PRODUCTO.items():
        coincidencias = sum(1 for palabra in palabras_clave if palabra in texto)
        if coincidencias > max_coincidencias:
            max_coincidencias = coincidencias
            categoria_detectada = categoria

    # Extraer producto específico mencionado
    producto_especifico = _extraer_producto(texto)

    # Detectar mercado objetivo
    mercado_detectado = "global"
    for mercado, palabras in MERCADOS.items():
        if any(palabra in texto for palabra in palabras):
            mercado_detectado = mercado
            break

    # Detectar preferencias adicionales
    preferencias = _extraer_preferencias(texto)

    resultado = {
        "producto": producto_especifico or categoria_detectada,
        "categoria": categoria_detectada,
        "mercado": mercado_detectado,
        "preferencias": preferencias,
        "consulta_original": user_input,
    }

    logger.info(f"Consulta interpretada: {resultado}")
    return resultado


def _extraer_producto(texto: str) -> Optional[str]:
    """
    Intenta extraer el nombre específico del producto de la consulta.
    Busca patrones como 'vender X', 'busco X', 'proveedores de X', etc.
    """
    patrones = [
        r"(?:vender|venta de|comercializar)\s+(.+?)(?:\s+en\s+|\s+para\s+|$)",
        r"(?:busco|necesito|quiero)\s+(?:proveedores?\s+de\s+)?(.+?)(?:\s+en\s+|\s+para\s+|$)",
        r"(?:proveedores?\s+de)\s+(.+?)(?:\s+en\s+|\s+para\s+|$)",
        r"(?:dropshipping\s+de)\s+(.+?)(?:\s+en\s+|\s+para\s+|$)",
        r"(?:importar|comprar)\s+(.+?)(?:\s+de\s+|\s+en\s+|\s+para\s+|$)",
    ]

    for patron in patrones:
        match = re.search(patron, texto)
        if match:
            producto = match.group(1).strip()
            # Limpiar el producto extraído
            producto = re.sub(r"\s+", " ", producto)
            # Eliminar palabras vacías al final
            producto = re.sub(
                r"\s+(de|en|para|con|que|el|la|los|las|un|una)$", "", producto
            )
            if len(producto) > 2:
                return producto

    return None


def _extraer_preferencias(texto: str) -> Dict[str, Any]:
    """
    Extrae preferencias del usuario como precio bajo, calidad alta,
    envío rápido, proveedor local, etc.
    """
    preferencias = {}

    # Detectar preferencia de precio
    if any(p in texto for p in ["barato", "economico", "precio bajo", "low cost", "asequible"]):
        preferencias["precio"] = "bajo"
    elif any(p in texto for p in ["premium", "alta gama", "lujo", "calidad alta"]):
        preferencias["precio"] = "premium"

    # Detectar preferencia de envío
    if any(p in texto for p in ["rapido", "express", "urgente", "envio rapido"]):
        preferencias["envio"] = "rapido"

    # Detectar preferencia de origen
    if any(p in texto for p in ["local", "nacional", "domestico"]):
        preferencias["origen"] = "local"
    elif any(p in texto for p in ["china", "asiatico", "importar"]):
        preferencias["origen"] = "asia"

    # Detectar si busca proveedor con MOQ bajo
    if any(p in texto for p in ["sin minimo", "moq bajo", "pocas unidades", "sin pedido minimo"]):
        preferencias["moq"] = "bajo"

    return preferencias


def analyze_request(user_input: str) -> Dict[str, Any]:
    """
    Función principal del pipeline de análisis.
    
    Flujo completo:
    1. Interpretar la intención del usuario
    2. Buscar proveedores (scraping web)
    3. Evaluar la calidad de cada proveedor
    4. Seleccionar el mejor y generar explicación
    
    Args:
        user_input: Consulta del usuario en lenguaje natural
        
    Returns:
        Resultado estructurado con mejor proveedor, alternativas y razonamiento
    """
    logger.info(f"=== Iniciando análisis para: '{user_input}' ===")

    # Paso 1: Interpretar la consulta
    interpretacion = interpretar_consulta(user_input)
    logger.info(f"Paso 1 completado - Interpretación: {interpretacion}")

    # Paso 2: Buscar proveedores
    logger.info("Paso 2 - Buscando proveedores...")
    proveedores = buscar_proveedores(
        producto=interpretacion["producto"],
        mercado=interpretacion["mercado"],
        preferencias=interpretacion.get("preferencias", {}),
    )
    logger.info(f"Paso 2 completado - {len(proveedores)} proveedores encontrados")

    if not proveedores:
        return {
            "status": "sin_resultados",
            "mensaje": "No se encontraron proveedores para tu búsqueda. "
                      "Intenta con un producto diferente o amplía tu búsqueda.",
            "interpretacion": interpretacion,
            "best_supplier": None,
            "alternatives": [],
            "reasoning": "No se pudieron localizar proveedores relevantes.",
            "scores": {},
        }

    # Paso 3: Evaluar proveedores
    logger.info("Paso 3 - Evaluando proveedores...")
    proveedores_evaluados = evaluar_proveedores(proveedores)
    logger.info(f"Paso 3 completado - {len(proveedores_evaluados)} proveedores evaluados")

    # Paso 4: Seleccionar el mejor proveedor
    logger.info("Paso 4 - Seleccionando mejor proveedor...")
    decision = seleccionar_mejor_proveedor(
        proveedores_evaluados=proveedores_evaluados,
        preferencias=interpretacion.get("preferencias", {}),
        mercado=interpretacion["mercado"],
    )
    logger.info("Paso 4 completado - Decisión tomada")

    # Construir resultado final
    resultado = {
        "status": "completado",
        "interpretacion": interpretacion,
        "best_supplier": decision["best_supplier"],
        "alternatives": decision["alternatives"],
        "reasoning": decision["reasoning"],
        "scores": {
            p["nombre"]: p.get("trust_score", 0)
            for p in proveedores_evaluados
        },
        "total_proveedores_analizados": len(proveedores),
        "resumen": _generar_resumen(interpretacion, decision),
    }

    logger.info(f"=== Análisis completado para: '{user_input}' ===")
    return resultado


def _generar_resumen(interpretacion: Dict, decision: Dict) -> str:
    """
    Genera un resumen legible del análisis para mostrar al usuario.
    """
    producto = interpretacion.get("producto", "tu producto")
    mercado = interpretacion.get("mercado", "global")
    best = decision.get("best_supplier")

    if not best:
        return f"No encontramos proveedores ideales para {producto} en el mercado {mercado}."

    nombre = best.get("nombre", "Proveedor desconocido")
    score = best.get("trust_score", 0)

    resumen = (
        f"Para {producto} en el mercado {mercado}, "
        f"el mejor proveedor encontrado es **{nombre}** "
        f"con un score de confianza de {score}/100. "
    )

    num_alternativas = len(decision.get("alternatives", []))
    if num_alternativas > 0:
        resumen += f"También encontramos {num_alternativas} alternativa(s) viable(s)."

    return resumen
