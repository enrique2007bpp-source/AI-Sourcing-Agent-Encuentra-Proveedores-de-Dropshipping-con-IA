"""
decision_engine.py - Motor de decisión para selección de proveedores.

Compara proveedores evaluados, aplica lógica adicional más allá del ranking
por score, penaliza red flags y genera explicaciones claras sobre por qué
se recomienda cada proveedor.
"""

import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

# Umbrales de decisión
SCORE_MINIMO_RECOMENDACION = 35  # Mínimo para recomendar un proveedor
SCORE_ALTO = 70  # Se considera proveedor de alta calidad
DIFERENCIA_SIGNIFICATIVA = 10  # Diferencia de score para considerar alternativa relevante
MAX_ALTERNATIVAS = 3  # Número máximo de alternativas a mostrar

# Red flags que penalizan independientemente del score
RED_FLAGS = {
    "sin_https": {
        "condicion": lambda p: not p.get("usa_https", False),
        "penalizacion": 15,
        "mensaje": "No usa conexión segura (HTTPS)",
    },
    "sin_informacion": {
        "condicion": lambda p: len(p.get("pros", [])) == 0 and len(p.get("descripcion", "")) < 20,
        "penalizacion": 20,
        "mensaje": "Información del proveedor muy insuficiente",
    },
    "dominio_sospechoso": {
        "condicion": lambda p: any(
            p.get("dominio", "").endswith(tld)
            for tld in [".xyz", ".top", ".buzz", ".click"]
        ),
        "penalizacion": 25,
        "mensaje": "Dominio web poco confiable",
    },
    "muchas_contras": {
        "condicion": lambda p: len(p.get("contras", [])) > 3,
        "penalizacion": 10,
        "mensaje": "Múltiples aspectos negativos detectados",
    },
}


def seleccionar_mejor_proveedor(
    proveedores_evaluados: List[Dict[str, Any]],
    preferencias: Optional[Dict[str, Any]] = None,
    mercado: str = "global",
) -> Dict[str, Any]:
    """
    Selecciona el mejor proveedor aplicando lógica avanzada de decisión.
    
    No es simplemente el de mayor score: aplica penalizaciones por red flags,
    bonificaciones por alineación con preferencias del usuario, y genera
    una explicación detallada de la decisión.
    
    Args:
        proveedores_evaluados: Lista de proveedores ya evaluados con trust_score
        preferencias: Preferencias del usuario (precio, envío, origen, etc.)
        mercado: Mercado objetivo del usuario
        
    Returns:
        Diccionario con best_supplier, alternatives y reasoning
    """
    if preferencias is None:
        preferencias = {}

    if not proveedores_evaluados:
        return {
            "best_supplier": None,
            "alternatives": [],
            "reasoning": "No hay proveedores disponibles para evaluar.",
        }

    logger.info(f"Motor de decisión: analizando {len(proveedores_evaluados)} proveedores")

    # Paso 1: Aplicar penalizaciones por red flags
    proveedores_ajustados = _aplicar_red_flags(proveedores_evaluados)

    # Paso 2: Aplicar bonificaciones por preferencias del usuario
    proveedores_ajustados = _aplicar_preferencias(
        proveedores_ajustados, preferencias, mercado
    )

    # Paso 3: Ordenar por score ajustado
    proveedores_ajustados.sort(
        key=lambda p: p.get("score_ajustado", p.get("trust_score", 0)),
        reverse=True,
    )

    # Paso 4: Seleccionar mejor proveedor
    mejor = proveedores_ajustados[0] if proveedores_ajustados else None

    # Paso 5: Seleccionar alternativas
    alternativas = _seleccionar_alternativas(proveedores_ajustados, mejor)

    # Paso 6: Generar razonamiento
    razonamiento = _generar_razonamiento(mejor, alternativas, preferencias, mercado)

    resultado = {
        "best_supplier": mejor,
        "alternatives": alternativas,
        "reasoning": razonamiento,
    }

    logger.info(f"Decisión tomada: {mejor.get('nombre', 'N/A') if mejor else 'Ninguno'}")
    return resultado


def _aplicar_red_flags(proveedores: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Aplica penalizaciones por red flags detectadas.
    Modifica el score ajustado sin alterar el trust_score original.
    """
    resultado = []

    for proveedor in proveedores:
        p = {**proveedor}
        score_base = p.get("trust_score", 0)
        penalizacion_total = 0
        flags_detectadas = []

        for flag_id, flag_config in RED_FLAGS.items():
            try:
                if flag_config["condicion"](p):
                    penalizacion_total += flag_config["penalizacion"]
                    flags_detectadas.append(flag_config["mensaje"])
                    logger.debug(
                        f"Red flag '{flag_id}' en {p.get('nombre')}: "
                        f"-{flag_config['penalizacion']} puntos"
                    )
            except Exception as e:
                logger.debug(f"Error evaluando red flag '{flag_id}': {e}")

        p["score_ajustado"] = max(0, score_base - penalizacion_total)
        p["red_flags"] = flags_detectadas
        p["penalizacion_total"] = penalizacion_total

        resultado.append(p)

    return resultado


def _aplicar_preferencias(
    proveedores: List[Dict[str, Any]],
    preferencias: Dict[str, Any],
    mercado: str,
) -> List[Dict[str, Any]]:
    """
    Aplica bonificaciones según las preferencias del usuario.
    """
    resultado = []

    for proveedor in proveedores:
        p = {**proveedor}
        bonus = 0
        razones_bonus = []

        # Bonus por envío rápido si el usuario lo prefiere
        if preferencias.get("envio") == "rapido":
            tiempo = str(p.get("tiempo_envio", "")).lower()
            if any(w in tiempo for w in ["1-", "2-", "3-", "24h", "48h", "72h"]):
                bonus += 10
                razones_bonus.append("Envío rápido (alineado con tu preferencia)")

        # Bonus por precio bajo si el usuario busca economía
        if preferencias.get("precio") == "bajo":
            precio = p.get("precio_referencia", 50)
            if precio <= 30:
                bonus += 8
                razones_bonus.append("Precio competitivo (alineado con tu preferencia)")
            elif precio <= 40:
                bonus += 4

        # Bonus por origen local si lo prefiere
        if preferencias.get("origen") == "local":
            loc = str(p.get("localizacion", "")).lower()
            if mercado == "europa" and any(w in loc for w in ["españa", "europa", "eu", "valencia"]):
                bonus += 12
                razones_bonus.append("Proveedor local/regional (alineado con tu preferencia)")
            elif mercado == "norteamerica" and any(w in loc for w in ["usa", "estados unidos", "canadá"]):
                bonus += 12
                razones_bonus.append("Proveedor local/regional")

        # Bonus por MOQ bajo si lo busca
        if preferencias.get("moq") == "bajo":
            moq = str(p.get("moq", "")).lower()
            if any(w in moq for w in ["sin minimo", "sin mínimo", "1 unidad", "no minimum"]):
                bonus += 8
                razones_bonus.append("Sin pedido mínimo (ideal para empezar)")

        # Bonus general por mercado alineado
        loc = str(p.get("localizacion", "")).lower()
        if mercado == "europa" and any(w in loc for w in ["europa", "eu", "españa", "alemania", "francia"]):
            bonus += 5
            razones_bonus.append("Presencia en tu mercado objetivo (Europa)")
        elif mercado == "norteamerica" and any(w in loc for w in ["usa", "estados unidos", "canadá"]):
            bonus += 5
            razones_bonus.append("Presencia en tu mercado objetivo (Norteamérica)")
        elif mercado == "latinoamerica" and any(w in loc for w in ["colombia", "méxico", "latam"]):
            bonus += 5
            razones_bonus.append("Presencia en tu mercado objetivo (Latinoamérica)")

        p["score_ajustado"] = p.get("score_ajustado", p.get("trust_score", 0)) + bonus
        p["bonus_preferencias"] = bonus
        p["razones_bonus"] = razones_bonus

        resultado.append(p)

    return resultado


def _seleccionar_alternativas(
    proveedores: List[Dict[str, Any]],
    mejor: Optional[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Selecciona las mejores alternativas al proveedor principal.
    Filtra por score mínimo y relevancia.
    """
    if not mejor or len(proveedores) <= 1:
        return []

    alternativas = []
    score_mejor = mejor.get("score_ajustado", mejor.get("trust_score", 0))

    for proveedor in proveedores[1:]:
        score = proveedor.get("score_ajustado", proveedor.get("trust_score", 0))

        # Solo incluir si tiene un score mínimo aceptable
        if score >= SCORE_MINIMO_RECOMENDACION:
            # Calcular relevancia respecto al mejor
            diferencia = score_mejor - score
            proveedor["diferencia_vs_mejor"] = diferencia

            alternativas.append(proveedor)

        if len(alternativas) >= MAX_ALTERNATIVAS:
            break

    return alternativas


def _generar_razonamiento(
    mejor: Optional[Dict[str, Any]],
    alternativas: List[Dict[str, Any]],
    preferencias: Dict[str, Any],
    mercado: str,
) -> str:
    """
    Genera una explicación clara y detallada de por qué se seleccionó
    este proveedor como el mejor.
    """
    if not mejor:
        return (
            "No se encontraron proveedores que cumplan los criterios mínimos "
            "de calidad para esta búsqueda."
        )

    nombre = mejor.get("nombre", "El proveedor seleccionado")
    score = mejor.get("score_ajustado", mejor.get("trust_score", 0))
    trust_original = mejor.get("trust_score", 0)
    pros = mejor.get("pros", [])
    contras = mejor.get("contras", [])
    razones_bonus = mejor.get("razones_bonus", [])

    # Construir razonamiento
    partes = []

    # Línea principal
    if score >= SCORE_ALTO:
        partes.append(
            f"**{nombre}** es la mejor opción con un score de confianza de "
            f"**{trust_original}/100**. Es un proveedor de alta calidad."
        )
    else:
        partes.append(
            f"**{nombre}** es la opción más recomendada con un score de "
            f"**{trust_original}/100**."
        )

    # Razones principales
    if pros:
        principales = pros[:4]
        partes.append("\n**Puntos fuertes:**")
        for pro in principales:
            partes.append(f"  - {pro}")

    # Alineación con preferencias
    if razones_bonus:
        partes.append("\n**Alineación con tus preferencias:**")
        for razon in razones_bonus:
            partes.append(f"  - {razon}")

    # Advertencias
    if contras:
        partes.append("\n**Aspectos a considerar:**")
        for contra in contras[:3]:
            partes.append(f"  - {contra}")

    # Red flags
    red_flags = mejor.get("red_flags", [])
    if red_flags:
        partes.append("\n**Advertencias:**")
        for flag in red_flags:
            partes.append(f"  - ⚠ {flag}")

    # Mención de alternativas
    if alternativas:
        partes.append(f"\nTambién hay **{len(alternativas)} alternativa(s)** viable(s) "
                      "que puedes considerar.")

    return "\n".join(partes)
