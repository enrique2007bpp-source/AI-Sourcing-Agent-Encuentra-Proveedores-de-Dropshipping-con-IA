"""
evaluator.py - Evaluación de calidad de proveedores.

Evalúa cada proveedor encontrado según múltiples criterios para generar
un trust_score (0-100) y una lista de pros y contras. El sistema es
extensible para añadir nuevos criterios de evaluación fácilmente.
"""

import logging
from typing import Dict, List, Any, Callable, Tuple
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


# ============================================================================
# SISTEMA DE CRITERIOS EXTENSIBLE
# Cada criterio es una función que recibe un proveedor y retorna
# (puntos, max_puntos, pros, contras)
# ============================================================================

CriterioResult = Tuple[float, float, List[str], List[str]]
CriterioFunc = Callable[[Dict[str, Any]], CriterioResult]


def criterio_https(proveedor: Dict[str, Any]) -> CriterioResult:
    """
    Evalúa si el proveedor usa HTTPS en su sitio web.
    HTTPS indica inversión en seguridad y profesionalismo.
    """
    max_puntos = 10.0
    pros = []
    contras = []

    if proveedor.get("usa_https", False):
        puntos = max_puntos
        pros.append("Sitio web con conexión segura (HTTPS)")
    else:
        puntos = 2.0
        contras.append("El sitio no usa HTTPS - posible riesgo de seguridad")

    return puntos, max_puntos, pros, contras


def criterio_dominio(proveedor: Dict[str, Any]) -> CriterioResult:
    """
    Evalúa la calidad del dominio del proveedor.
    Un dominio profesional y bien establecido genera más confianza.
    """
    max_puntos = 15.0
    pros = []
    contras = []
    puntos = 5.0  # Base

    dominio = proveedor.get("dominio", "")

    if not dominio:
        contras.append("No se pudo verificar el dominio del proveedor")
        return 0.0, max_puntos, pros, contras

    # Verificar TLD profesional
    tlds_profesionales = [".com", ".eu", ".co", ".io", ".net", ".org"]
    tlds_sospechosos = [".xyz", ".top", ".buzz", ".click", ".loan", ".work"]

    if any(dominio.endswith(tld) for tld in tlds_profesionales):
        puntos += 5.0
        pros.append(f"Dominio profesional ({dominio})")
    elif any(dominio.endswith(tld) for tld in tlds_sospechosos):
        puntos -= 3.0
        contras.append(f"Dominio con TLD poco confiable ({dominio})")

    # Verificar longitud del dominio (dominios muy largos son sospechosos)
    nombre_dominio = dominio.split(".")[0]
    if len(nombre_dominio) <= 15:
        puntos += 3.0
    elif len(nombre_dominio) > 30:
        puntos -= 2.0
        contras.append("Nombre de dominio excesivamente largo")

    # Verificar si contiene números excesivos (señal de spam)
    numeros = sum(1 for c in nombre_dominio if c.isdigit())
    if numeros > 3:
        puntos -= 2.0
        contras.append("Dominio con muchos números - posible señal de baja calidad")

    return max(0, min(puntos, max_puntos)), max_puntos, pros, contras


def criterio_informacion_completa(proveedor: Dict[str, Any]) -> CriterioResult:
    """
    Evalúa qué tan completa es la información disponible del proveedor.
    Más información = más transparencia = más confianza.
    """
    max_puntos = 20.0
    pros = []
    contras = []
    puntos = 0.0

    # Verificar campos informativos
    campos_valor = {
        "descripcion": 4.0,
        "localizacion": 3.0,
        "tiempo_envio": 3.0,
        "moq": 2.0,
        "metodos_pago": 3.0,
        "año_fundacion": 3.0,
        "precio_referencia": 2.0,
    }

    campos_presentes = 0
    for campo, valor in campos_valor.items():
        dato = proveedor.get(campo)
        if dato and str(dato).strip():
            puntos += valor
            campos_presentes += 1

    if campos_presentes >= 5:
        pros.append("Información del proveedor muy completa y transparente")
    elif campos_presentes >= 3:
        pros.append("Información del proveedor razonablemente completa")
    else:
        contras.append("Poca información disponible sobre el proveedor")

    # Bonus por tener descripción detallada
    desc = proveedor.get("descripcion", "")
    if len(desc) > 100:
        pros.append("Descripción detallada del negocio disponible")
    elif len(desc) < 30:
        contras.append("Descripción del negocio muy escasa")

    return min(puntos, max_puntos), max_puntos, pros, contras


def criterio_antiguedad(proveedor: Dict[str, Any]) -> CriterioResult:
    """
    Evalúa la antigüedad del proveedor si está disponible.
    Proveedores más establecidos tienden a ser más confiables.
    """
    max_puntos = 15.0
    pros = []
    contras = []

    año_fundacion = proveedor.get("año_fundacion")
    if not año_fundacion:
        return 5.0, max_puntos, pros, contras  # Puntuación neutra si no hay dato

    from datetime import datetime
    año_actual = datetime.now().year
    antiguedad = año_actual - año_fundacion

    if antiguedad >= 10:
        puntos = max_puntos
        pros.append(f"Empresa establecida ({antiguedad} años en el mercado)")
    elif antiguedad >= 5:
        puntos = 11.0
        pros.append(f"Empresa con experiencia ({antiguedad} años)")
    elif antiguedad >= 2:
        puntos = 7.0
        pros.append(f"Empresa relativamente nueva ({antiguedad} años)")
    else:
        puntos = 3.0
        contras.append(f"Empresa muy nueva ({antiguedad} año(s)) - mayor riesgo")

    return puntos, max_puntos, pros, contras


def criterio_envio(proveedor: Dict[str, Any]) -> CriterioResult:
    """
    Evalúa las opciones y tiempos de envío del proveedor.
    Para dropshipping, el tiempo de envío es crítico.
    """
    max_puntos = 15.0
    pros = []
    contras = []

    tiempo_envio = proveedor.get("tiempo_envio", "")
    if not tiempo_envio:
        return 5.0, max_puntos, pros, contras

    tiempo_lower = tiempo_envio.lower()

    # Buscar números de días en el texto
    import re
    numeros = re.findall(r"(\d+)", tiempo_lower)

    if numeros:
        dias_min = int(numeros[0])
        if dias_min <= 3:
            puntos = max_puntos
            pros.append(f"Envío muy rápido ({tiempo_envio})")
        elif dias_min <= 7:
            puntos = 12.0
            pros.append(f"Tiempo de envío razonable ({tiempo_envio})")
        elif dias_min <= 15:
            puntos = 8.0
            contras.append(f"Tiempo de envío moderado ({tiempo_envio})")
        else:
            puntos = 4.0
            contras.append(f"Tiempo de envío largo ({tiempo_envio})")
    else:
        puntos = 5.0

    # Bonus si menciona almacén local
    if any(w in tiempo_lower for w in ["local", "eu", "usa", "europa"]):
        puntos = min(puntos + 2.0, max_puntos)
        pros.append("Disponibilidad de almacén local/regional")

    return puntos, max_puntos, pros, contras


def criterio_moq(proveedor: Dict[str, Any]) -> CriterioResult:
    """
    Evalúa el pedido mínimo (MOQ) del proveedor.
    Para dropshipping, idealmente no hay MOQ o es muy bajo.
    """
    max_puntos = 10.0
    pros = []
    contras = []

    moq = str(proveedor.get("moq", "")).lower()

    if not moq:
        return 5.0, max_puntos, pros, contras

    if any(w in moq for w in ["sin minimo", "sin mínimo", "1 unidad", "no minimum"]):
        puntos = max_puntos
        pros.append("Sin pedido mínimo - ideal para dropshipping")
    elif "varía" in moq or "varies" in moq:
        puntos = 6.0
    else:
        # Intentar extraer número
        import re
        numeros = re.findall(r"(\d+)", moq)
        if numeros:
            cantidad = int(numeros[0])
            if cantidad <= 5:
                puntos = 9.0
                pros.append(f"MOQ bajo ({moq})")
            elif cantidad <= 50:
                puntos = 6.0
            else:
                puntos = 3.0
                contras.append(f"Pedido mínimo alto ({moq}) - poco viable para dropshipping")
        else:
            puntos = 5.0

    return puntos, max_puntos, pros, contras


def criterio_metodos_pago(proveedor: Dict[str, Any]) -> CriterioResult:
    """
    Evalúa los métodos de pago aceptados.
    Más opciones y métodos seguros = más confianza.
    """
    max_puntos = 10.0
    pros = []
    contras = []

    metodos = proveedor.get("metodos_pago", [])

    if not metodos:
        return 4.0, max_puntos, pros, contras

    puntos = 3.0

    # Métodos seguros que ofrecen protección al comprador
    metodos_seguros = ["paypal", "tarjeta de crédito", "tarjeta", "stripe"]
    metodos_str = " ".join(str(m).lower() for m in metodos)

    tiene_metodo_seguro = any(m in metodos_str for m in metodos_seguros)

    if tiene_metodo_seguro:
        puntos += 4.0
        pros.append("Acepta métodos de pago con protección al comprador")

    if len(metodos) >= 3:
        puntos += 3.0
        pros.append(f"Múltiples opciones de pago ({len(metodos)} métodos)")
    elif len(metodos) >= 2:
        puntos += 1.5

    # Penalizar si solo acepta transferencia bancaria
    if len(metodos) == 1 and "transferencia" in metodos_str:
        puntos -= 2.0
        contras.append("Solo acepta transferencia bancaria - sin protección")

    return max(0, min(puntos, max_puntos)), max_puntos, pros, contras


def criterio_coherencia_datos(proveedor: Dict[str, Any]) -> CriterioResult:
    """
    Evalúa la coherencia general de los datos del proveedor.
    Busca señales de legitimidad o red flags.
    """
    max_puntos = 5.0
    pros = []
    contras = []
    puntos = 3.0

    web = proveedor.get("web", "")
    nombre = proveedor.get("nombre", "")
    descripcion = proveedor.get("descripcion", "")

    # Verificar que la web coincide con el nombre
    if nombre and web:
        nombre_limpio = nombre.lower().replace(" ", "")
        if any(part in web.lower() for part in nombre_limpio.split() if len(part) > 3):
            puntos += 1.0

    # Red flags en la descripción
    red_flags = ["100% guarantee", "get rich", "free money", "instant profit"]
    if any(flag in descripcion.lower() for flag in red_flags):
        puntos -= 2.0
        contras.append("Lenguaje promocional sospechoso en la descripción")

    # Señales positivas
    señales_positivas = [
        "verificado", "certified", "registered", "established",
        "warehouse", "almacén", "integración", "integration"
    ]
    if any(s in descripcion.lower() for s in señales_positivas):
        puntos += 1.0
        pros.append("Señales de legitimidad en la descripción del negocio")

    return max(0, min(puntos, max_puntos)), max_puntos, pros, contras


# Registro de todos los criterios disponibles con su peso
CRITERIOS_EVALUACION: List[Tuple[str, CriterioFunc, float]] = [
    ("Seguridad web (HTTPS)", criterio_https, 1.0),
    ("Calidad del dominio", criterio_dominio, 1.0),
    ("Información completa", criterio_informacion_completa, 1.2),
    ("Antigüedad del negocio", criterio_antiguedad, 1.1),
    ("Envío y logística", criterio_envio, 1.3),
    ("Pedido mínimo (MOQ)", criterio_moq, 1.0),
    ("Métodos de pago", criterio_metodos_pago, 0.9),
    ("Coherencia de datos", criterio_coherencia_datos, 0.8),
]


def evaluar_proveedor(proveedor: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evalúa un proveedor individual aplicando todos los criterios registrados.
    
    Args:
        proveedor: Diccionario con los datos del proveedor
        
    Returns:
        Proveedor original enriquecido con trust_score, pros, contras y detalle
    """
    nombre = proveedor.get("nombre", "Desconocido")
    logger.info(f"Evaluando proveedor: {nombre}")

    total_puntos = 0.0
    total_max = 0.0
    todos_pros = []
    todos_contras = []
    detalle_criterios = {}

    for nombre_criterio, funcion, peso in CRITERIOS_EVALUACION:
        try:
            puntos, max_puntos, pros, contras = funcion(proveedor)

            # Aplicar peso
            puntos_ponderados = puntos * peso
            max_ponderado = max_puntos * peso

            total_puntos += puntos_ponderados
            total_max += max_ponderado
            todos_pros.extend(pros)
            todos_contras.extend(contras)

            detalle_criterios[nombre_criterio] = {
                "puntos": round(puntos, 1),
                "max_puntos": round(max_puntos, 1),
                "peso": peso,
                "porcentaje": round((puntos / max_puntos * 100) if max_puntos > 0 else 0, 1),
            }

        except Exception as e:
            logger.warning(f"Error en criterio '{nombre_criterio}' para {nombre}: {e}")
            continue

    # Calcular trust_score final (0-100)
    if total_max > 0:
        trust_score = round((total_puntos / total_max) * 100)
    else:
        trust_score = 0

    # Limitar al rango 0-100
    trust_score = max(0, min(100, trust_score))

    # Eliminar pros/contras duplicados
    todos_pros = list(dict.fromkeys(todos_pros))
    todos_contras = list(dict.fromkeys(todos_contras))

    # Construir resultado
    resultado = {
        **proveedor,
        "trust_score": trust_score,
        "pros": todos_pros,
        "contras": todos_contras,
        "detalle_evaluacion": detalle_criterios,
        "nivel_confianza": _clasificar_confianza(trust_score),
    }

    logger.info(f"Proveedor {nombre}: trust_score = {trust_score}/100")
    return resultado


def _clasificar_confianza(score: int) -> str:
    """
    Clasifica el nivel de confianza según el trust_score.
    """
    if score >= 80:
        return "Alto"
    elif score >= 60:
        return "Medio-Alto"
    elif score >= 40:
        return "Medio"
    elif score >= 20:
        return "Bajo"
    else:
        return "Muy Bajo"


def evaluar_proveedores(proveedores: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Evalúa una lista completa de proveedores.
    
    Args:
        proveedores: Lista de diccionarios con datos de proveedores
        
    Returns:
        Lista de proveedores evaluados, ordenados por trust_score descendente
    """
    logger.info(f"Evaluando {len(proveedores)} proveedores...")

    evaluados = []
    for proveedor in proveedores:
        evaluado = evaluar_proveedor(proveedor)
        evaluados.append(evaluado)

    # Ordenar por trust_score descendente
    evaluados.sort(key=lambda p: p.get("trust_score", 0), reverse=True)

    logger.info("Evaluación de proveedores completada")
    return evaluados
