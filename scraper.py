"""
scraper.py - Búsqueda de proveedores mediante scraping web.

Realiza scraping real con requests + BeautifulSoup para buscar proveedores
en directorios web, Google y fuentes públicas. Incluye datos simulados
realistas como fallback si el scraping falla.
"""

import re
import logging
import hashlib
import time
from typing import Dict, List, Any, Optional
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# Configuración de scraping
TIMEOUT_SEGUNDOS = 10
MAX_REINTENTOS = 2
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}


def buscar_proveedores(
    producto: str,
    mercado: str = "global",
    preferencias: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Función principal de búsqueda de proveedores.
    
    Intenta scraping real en múltiples fuentes. Si falla, utiliza
    datos simulados realistas como fallback.
    
    Args:
        producto: Nombre del producto o categoría a buscar
        mercado: Mercado objetivo (europa, norteamerica, latinoamerica, etc.)
        preferencias: Preferencias del usuario (precio, envío, etc.)
        
    Returns:
        Lista de proveedores encontrados con sus datos
    """
    if preferencias is None:
        preferencias = {}

    logger.info(f"Buscando proveedores para '{producto}' en mercado '{mercado}'")
    proveedores_encontrados = []

    # Intentar scraping real en múltiples fuentes
    fuentes_scraping = [
        ("Google Search", _scrape_google),
        ("DuckDuckGo", _scrape_duckduckgo),
    ]

    for nombre_fuente, funcion_scraping in fuentes_scraping:
        try:
            logger.info(f"Intentando scraping en {nombre_fuente}...")
            resultados = funcion_scraping(producto, mercado)
            if resultados:
                proveedores_encontrados.extend(resultados)
                logger.info(
                    f"{nombre_fuente}: {len(resultados)} proveedores encontrados"
                )
        except Exception as e:
            logger.warning(f"Error en scraping de {nombre_fuente}: {e}")
            continue

    # Si no se encontraron proveedores reales, usar fallback simulado
    if not proveedores_encontrados:
        logger.info("Scraping real sin resultados. Usando datos de fallback.")
        proveedores_encontrados = _generar_proveedores_fallback(
            producto, mercado, preferencias
        )

    # Enriquecer datos de proveedores
    proveedores_enriquecidos = []
    for proveedor in proveedores_encontrados:
        proveedor_completo = _enriquecer_proveedor(proveedor, producto, mercado)
        proveedores_enriquecidos.append(proveedor_completo)

    # Eliminar duplicados basado en nombre similar
    proveedores_unicos = _eliminar_duplicados(proveedores_enriquecidos)

    logger.info(f"Total proveedores finales: {len(proveedores_unicos)}")
    return proveedores_unicos


def _hacer_request(url: str, params: Optional[Dict] = None) -> Optional[requests.Response]:
    """
    Realiza una petición HTTP con reintentos y manejo de errores.
    """
    for intento in range(MAX_REINTENTOS):
        try:
            response = requests.get(
                url,
                headers=HEADERS,
                params=params,
                timeout=TIMEOUT_SEGUNDOS,
                allow_redirects=True,
            )
            response.raise_for_status()
            return response
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout en intento {intento + 1} para {url}")
        except requests.exceptions.HTTPError as e:
            logger.warning(f"Error HTTP {e.response.status_code} en {url}")
            if e.response.status_code == 429:
                time.sleep(2)
            else:
                break
        except requests.exceptions.ConnectionError:
            logger.warning(f"Error de conexión en intento {intento + 1} para {url}")
        except requests.exceptions.RequestException as e:
            logger.warning(f"Error de request en {url}: {e}")
            break

        if intento < MAX_REINTENTOS - 1:
            time.sleep(1)

    return None


def _scrape_google(producto: str, mercado: str) -> List[Dict[str, Any]]:
    """
    Busca proveedores en Google Search mediante scraping de resultados.
    """
    queries = [
        f"{producto} supplier dropshipping wholesale",
        f"{producto} proveedor mayorista {mercado}",
    ]

    proveedores = []

    for query in queries:
        url = f"https://www.google.com/search?q={quote_plus(query)}&num=10"
        response = _hacer_request(url)

        if not response:
            continue

        soup = BeautifulSoup(response.text, "html.parser")

        # Extraer resultados de búsqueda de Google
        for resultado in soup.select("div.g, div[data-sokoban-container]"):
            try:
                # Extraer título
                titulo_elem = resultado.select_one("h3")
                if not titulo_elem:
                    continue
                titulo = titulo_elem.get_text(strip=True)

                # Extraer URL
                link_elem = resultado.select_one("a[href]")
                if not link_elem:
                    continue
                href = link_elem.get("href", "")

                # Limpiar URL de Google
                if href.startswith("/url?q="):
                    href = href.split("/url?q=")[1].split("&")[0]

                if not href.startswith("http"):
                    continue

                # Extraer descripción/snippet
                desc_elem = resultado.select_one(
                    "div[data-sncf], div.VwiC3b, span.aCOpRe"
                )
                descripcion = desc_elem.get_text(strip=True) if desc_elem else ""

                # Verificar que parece un proveedor
                if _es_probable_proveedor(titulo, descripcion, href):
                    proveedores.append({
                        "nombre": _limpiar_nombre_proveedor(titulo),
                        "web": href,
                        "descripcion": descripcion[:300],
                        "fuente": "google_search",
                    })
            except Exception as e:
                logger.debug(f"Error procesando resultado de Google: {e}")
                continue

        # Respetar rate limits
        time.sleep(1)

    return proveedores[:8]


def _scrape_duckduckgo(producto: str, mercado: str) -> List[Dict[str, Any]]:
    """
    Busca proveedores en DuckDuckGo HTML como fuente alternativa.
    """
    query = f"{producto} wholesale supplier dropshipping {mercado}"
    url = "https://html.duckduckgo.com/html/"
    params = {"q": query}

    response = _hacer_request(url, params=params)
    if not response:
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    proveedores = []

    for resultado in soup.select(".result"):
        try:
            titulo_elem = resultado.select_one(".result__title a, .result__a")
            if not titulo_elem:
                continue

            titulo = titulo_elem.get_text(strip=True)
            href = titulo_elem.get("href", "")

            # DuckDuckGo a veces usa redirects
            if "uddg=" in href:
                href = href.split("uddg=")[1].split("&")[0]
                from urllib.parse import unquote
                href = unquote(href)

            if not href.startswith("http"):
                continue

            snippet_elem = resultado.select_one(".result__snippet")
            descripcion = snippet_elem.get_text(strip=True) if snippet_elem else ""

            if _es_probable_proveedor(titulo, descripcion, href):
                proveedores.append({
                    "nombre": _limpiar_nombre_proveedor(titulo),
                    "web": href,
                    "descripcion": descripcion[:300],
                    "fuente": "duckduckgo",
                })
        except Exception as e:
            logger.debug(f"Error procesando resultado de DuckDuckGo: {e}")
            continue

    return proveedores[:6]


def _es_probable_proveedor(titulo: str, descripcion: str, url: str) -> bool:
    """
    Determina si un resultado de búsqueda probablemente corresponde a un proveedor.
    Filtra resultados de noticias, blogs, foros, etc.
    """
    texto_completo = f"{titulo} {descripcion} {url}".lower()

    # Palabras clave positivas (indican proveedor)
    palabras_positivas = [
        "supplier", "wholesale", "manufacturer", "proveedor", "mayorista",
        "dropship", "bulk", "b2b", "trade", "factory", "fabricante",
        "distributor", "distribuidor", "sourcing", "supply",
    ]

    # Dominios/patrones a excluir
    excluir = [
        "youtube.com", "facebook.com", "twitter.com", "instagram.com",
        "reddit.com", "wikipedia.org", "amazon.com", "ebay.com",
        "blog", "news", "article", "review", "best-of",
    ]

    tiene_positiva = any(palabra in texto_completo for palabra in palabras_positivas)
    tiene_excluida = any(excl in texto_completo for excl in excluir)

    return tiene_positiva and not tiene_excluida


def _limpiar_nombre_proveedor(titulo: str) -> str:
    """
    Limpia el título para obtener un nombre de proveedor presentable.
    """
    # Eliminar sufijos comunes de títulos web
    limpiadores = [
        r"\s*[-|–]\s*.*$",
        r"\s*\|\s*.*$",
        r"\s*::\s*.*$",
        r"\s*›.*$",
    ]
    nombre = titulo
    for patron in limpiadores:
        nombre = re.sub(patron, "", nombre)

    nombre = nombre.strip()
    if len(nombre) < 3:
        nombre = titulo[:50]

    return nombre[:80]


def _enriquecer_proveedor(
    proveedor: Dict[str, Any], producto: str, mercado: str
) -> Dict[str, Any]:
    """
    Enriquece los datos del proveedor con información adicional
    derivada de su URL y datos disponibles.
    """
    web = proveedor.get("web", "")

    # Extraer dominio
    dominio = ""
    try:
        from urllib.parse import urlparse
        parsed = urlparse(web)
        dominio = parsed.netloc.replace("www.", "")
    except Exception:
        pass

    # Determinar si usa HTTPS
    usa_https = web.startswith("https://")

    # Determinar localización aproximada por TLD
    localizacion = _inferir_localizacion(dominio, mercado)

    # Inferir tipo de producto
    tipo_producto = producto

    proveedor_enriquecido = {
        **proveedor,
        "dominio": dominio,
        "usa_https": usa_https,
        "localizacion": localizacion,
        "tipo_producto": tipo_producto,
        "mercado_objetivo": mercado,
    }

    return proveedor_enriquecido


def _inferir_localizacion(dominio: str, mercado_default: str) -> str:
    """
    Infiere la localización del proveedor basándose en el TLD del dominio.
    """
    tld_pais = {
        ".cn": "China", ".com.cn": "China",
        ".es": "España", ".co.uk": "Reino Unido", ".uk": "Reino Unido",
        ".de": "Alemania", ".fr": "Francia", ".it": "Italia",
        ".pt": "Portugal", ".nl": "Holanda", ".be": "Bélgica",
        ".us": "Estados Unidos", ".ca": "Canadá",
        ".mx": "México", ".co": "Colombia", ".ar": "Argentina",
        ".cl": "Chile", ".br": "Brasil", ".pe": "Perú",
        ".in": "India", ".jp": "Japón", ".kr": "Corea del Sur",
        ".tw": "Taiwán", ".hk": "Hong Kong",
        ".au": "Australia", ".nz": "Nueva Zelanda",
        ".tr": "Turquía", ".pl": "Polonia",
    }

    for tld, pais in tld_pais.items():
        if dominio.endswith(tld):
            return pais

    # Para .com, intentar inferir del mercado
    mapa_mercado = {
        "europa": "Europa",
        "norteamerica": "Norteamérica",
        "latinoamerica": "Latinoamérica",
        "asia": "Asia",
        "global": "Internacional",
    }

    return mapa_mercado.get(mercado_default, "Internacional")


def _eliminar_duplicados(proveedores: List[Dict]) -> List[Dict]:
    """
    Elimina proveedores duplicados basándose en dominios similares.
    """
    vistos = set()
    unicos = []

    for proveedor in proveedores:
        dominio = proveedor.get("dominio", "")
        # Usar dominio base como clave de deduplicación
        clave = dominio.split(".")[0] if dominio else proveedor.get("nombre", "")

        if clave and clave not in vistos:
            vistos.add(clave)
            unicos.append(proveedor)

    return unicos


# ============================================================================
# DATOS DE FALLBACK - Proveedores simulados realistas
# Se usan cuando el scraping real no produce resultados
# ============================================================================

def _generar_proveedores_fallback(
    producto: str, mercado: str, preferencias: Dict
) -> List[Dict[str, Any]]:
    """
    Genera una lista de proveedores simulados pero realistas como fallback.
    Los datos varían según el producto y mercado solicitado.
    """
    logger.info("Generando proveedores de fallback realistas")

    # Generar un seed basado en el producto para consistencia
    seed = int(hashlib.md5(producto.encode()).hexdigest()[:8], 16)

    # Base de proveedores por categoría/mercado
    proveedores_base = _obtener_base_proveedores(producto, mercado)

    # Ajustar según preferencias
    if preferencias.get("precio") == "bajo":
        proveedores_base = sorted(
            proveedores_base, key=lambda p: p.get("precio_referencia", 50)
        )
    elif preferencias.get("precio") == "premium":
        proveedores_base = sorted(
            proveedores_base, key=lambda p: p.get("precio_referencia", 50), reverse=True
        )

    return proveedores_base


def _obtener_base_proveedores(producto: str, mercado: str) -> List[Dict[str, Any]]:
    """
    Retorna proveedores simulados realistas según producto y mercado.
    Cada proveedor tiene datos completos y verosímiles.
    """
    producto_lower = producto.lower()

    # Proveedores genéricos de dropshipping (siempre incluidos)
    proveedores_genericos = [
        {
            "nombre": "CJ Dropshipping",
            "web": "https://cjdropshipping.com",
            "descripcion": (
                "Plataforma de dropshipping integral con almacenes en múltiples países. "
                "Ofrecen sourcing de productos, almacenamiento y envío directo. "
                "Más de 400,000 productos disponibles con integración a Shopify y WooCommerce."
            ),
            "fuente": "directorio_conocido",
            "dominio": "cjdropshipping.com",
            "usa_https": True,
            "localizacion": "China (almacenes globales)",
            "tipo_producto": producto,
            "precio_referencia": 30,
            "moq": "Sin mínimo",
            "tiempo_envio": "7-15 días (almacén local) / 15-30 días (China)",
            "metodos_pago": ["PayPal", "Transferencia bancaria", "Payoneer"],
            "año_fundacion": 2014,
        },
        {
            "nombre": "Spocket",
            "web": "https://www.spocket.co",
            "descripcion": (
                "Marketplace de dropshipping enfocado en proveedores de EU y USA. "
                "Productos de alta calidad con envío rápido desde almacenes locales. "
                "Descuentos de hasta 60% sobre precio retail."
            ),
            "fuente": "directorio_conocido",
            "dominio": "spocket.co",
            "usa_https": True,
            "localizacion": "Canadá (proveedores EU/USA)",
            "tipo_producto": producto,
            "precio_referencia": 55,
            "moq": "Sin mínimo",
            "tiempo_envio": "2-7 días (proveedores locales)",
            "metodos_pago": ["Tarjeta de crédito", "PayPal"],
            "año_fundacion": 2017,
        },
        {
            "nombre": "SaleHoo",
            "web": "https://www.salehoo.com",
            "descripcion": (
                "Directorio verificado de más de 8,000 proveedores mayoristas y dropshipping. "
                "Cada proveedor es investigado manualmente. Incluye herramienta de investigación "
                "de mercado para encontrar productos rentables."
            ),
            "fuente": "directorio_conocido",
            "dominio": "salehoo.com",
            "usa_https": True,
            "localizacion": "Nueva Zelanda (proveedores globales)",
            "tipo_producto": producto,
            "precio_referencia": 45,
            "moq": "Varía por proveedor",
            "tiempo_envio": "Varía por proveedor y ubicación",
            "metodos_pago": ["PayPal", "Transferencia bancaria"],
            "año_fundacion": 2005,
        },
    ]

    # Proveedores específicos según tipo de producto
    proveedores_especificos = _proveedores_por_producto(producto_lower, producto, mercado)

    # Proveedores específicos por mercado
    proveedores_mercado = _proveedores_por_mercado(mercado, producto)

    # Combinar y retornar
    todos = proveedores_especificos + proveedores_genericos + proveedores_mercado

    # Asegurar que todos tienen los campos básicos
    for p in todos:
        p.setdefault("mercado_objetivo", mercado)
        p.setdefault("tipo_producto", producto)

    return todos[:8]  # Máximo 8 proveedores


def _proveedores_por_producto(
    producto_lower: str, producto: str, mercado: str
) -> List[Dict[str, Any]]:
    """
    Retorna proveedores especializados según el tipo de producto.
    """
    # Electrónica
    if any(p in producto_lower for p in [
        "electronica", "gadget", "tech", "movil", "auricular", "cargador",
        "smartwatch", "tablet", "usb", "bluetooth", "led"
    ]):
        return [
            {
                "nombre": "Banggood Dropshipping",
                "web": "https://www.banggood.com",
                "descripcion": (
                    "Plataforma de comercio electrónico con programa de dropshipping "
                    "especializado en electrónica y gadgets. Almacenes en China, EU y USA. "
                    "Más de 200,000 productos tech con precios competitivos."
                ),
                "fuente": "directorio_conocido",
                "dominio": "banggood.com",
                "usa_https": True,
                "localizacion": "China (almacenes en EU, USA, AU)",
                "precio_referencia": 25,
                "moq": "Sin mínimo",
                "tiempo_envio": "5-12 días (almacén EU)",
            },
            {
                "nombre": "Chinabrands",
                "web": "https://www.chinabrands.com",
                "descripcion": (
                    "Mayorista de electrónica y gadgets con programa dropshipping. "
                    "Inventario de más de 500,000 SKUs. Integración con principales "
                    "plataformas de ecommerce. Precios desde fábrica."
                ),
                "fuente": "directorio_conocido",
                "dominio": "chinabrands.com",
                "usa_https": True,
                "localizacion": "China",
                "precio_referencia": 20,
                "moq": "Sin mínimo",
                "tiempo_envio": "10-25 días",
            },
        ]

    # Moda y accesorios
    if any(p in producto_lower for p in [
        "ropa", "moda", "camiseta", "vestido", "zapato", "bolso", "mochila",
        "gafas", "reloj", "joyeria", "gorra", "textil", "zapatilla", "sneaker"
    ]):
        return [
            {
                "nombre": "FashionTIY",
                "web": "https://www.fashiontiy.com",
                "descripcion": (
                    "Mayorista de moda y accesorios con más de 100,000 productos. "
                    "Especializado en joyería, ropa y accesorios de moda. "
                    "Precios un 70% por debajo del mercado con envío desde almacén USA."
                ),
                "fuente": "directorio_conocido",
                "dominio": "fashiontiy.com",
                "usa_https": True,
                "localizacion": "China (almacén USA)",
                "precio_referencia": 35,
                "moq": "1 unidad",
                "tiempo_envio": "3-7 días (almacén USA)",
            },
            {
                "nombre": "Tundra",
                "web": "https://www.tundra.com",
                "descripcion": (
                    "Marketplace B2B para marcas independientes de moda y estilo de vida. "
                    "Proveedores verificados de USA y Europa. Sin comisiones. "
                    "Enfoque en productos únicos y de marca propia."
                ),
                "fuente": "directorio_conocido",
                "dominio": "tundra.com",
                "usa_https": True,
                "localizacion": "Estados Unidos",
                "precio_referencia": 60,
                "moq": "Varía por marca",
                "tiempo_envio": "3-10 días",
            },
        ]

    # Hogar y decoración
    if any(p in producto_lower for p in [
        "hogar", "casa", "cocina", "decoracion", "mueble", "jardin",
        "iluminacion", "organizacion"
    ]):
        return [
            {
                "nombre": "Costway Dropshipping",
                "web": "https://www.costway.com",
                "descripcion": (
                    "Proveedor de productos para el hogar con programa de dropshipping. "
                    "Muebles, decoración, jardín y equipamiento doméstico. "
                    "Almacenes en USA, UK y Alemania con envío gratuito."
                ),
                "fuente": "directorio_conocido",
                "dominio": "costway.com",
                "usa_https": True,
                "localizacion": "USA (almacenes EU/UK)",
                "precio_referencia": 45,
                "moq": "Sin mínimo",
                "tiempo_envio": "3-7 días (almacén local)",
            },
        ]

    # Producto genérico - retornar proveedor versátil
    return [
        {
            "nombre": "Wholesale2B",
            "web": "https://www.wholesale2b.com",
            "descripcion": (
                f"Directorio de dropshipping con más de 1 millón de productos "
                f"incluyendo {producto}. Integración directa con eBay, Amazon, "
                f"Shopify y WooCommerce. Proveedores verificados de USA."
            ),
            "fuente": "directorio_conocido",
            "dominio": "wholesale2b.com",
            "usa_https": True,
            "localizacion": "Estados Unidos",
            "precio_referencia": 40,
            "moq": "Sin mínimo",
            "tiempo_envio": "5-10 días",
        },
        {
            "nombre": "Megagoods",
            "web": "https://www.megagoods.com",
            "descripcion": (
                "Distribuidor mayorista con sede en California, USA. "
                "Especializado en electrónica de consumo y productos generales. "
                "Programa de dropshipping con envío desde USA."
            ),
            "fuente": "directorio_conocido",
            "dominio": "megagoods.com",
            "usa_https": True,
            "localizacion": "Estados Unidos",
            "precio_referencia": 35,
            "moq": "Sin mínimo",
            "tiempo_envio": "1-5 días (USA)",
        },
    ]


def _proveedores_por_mercado(mercado: str, producto: str) -> List[Dict[str, Any]]:
    """
    Retorna proveedores específicos según el mercado objetivo.
    """
    if mercado == "europa":
        return [
            {
                "nombre": "BigBuy",
                "web": "https://www.bigbuy.eu",
                "descripcion": (
                    "Mayor dropshipper de Europa con sede en España. "
                    "Más de 200,000 productos con almacén en Valencia. "
                    "Envío a toda Europa en 24-72h. Catálogo multiidioma "
                    "y sincronización automática con tiendas online."
                ),
                "fuente": "directorio_conocido",
                "dominio": "bigbuy.eu",
                "usa_https": True,
                "localizacion": "España (Valencia)",
                "precio_referencia": 50,
                "moq": "Sin mínimo",
                "tiempo_envio": "24-72h en Europa",
                "metodos_pago": ["Transferencia SEPA", "PayPal", "Tarjeta"],
                "año_fundacion": 2012,
            },
        ]

    if mercado == "norteamerica":
        return [
            {
                "nombre": "Doba",
                "web": "https://www.doba.com",
                "descripcion": (
                    "Plataforma de dropshipping con base en USA. "
                    "Conecta con cientos de proveedores americanos verificados. "
                    f"Amplio catálogo que incluye {producto}. "
                    "Envío rápido dentro de Estados Unidos y Canadá."
                ),
                "fuente": "directorio_conocido",
                "dominio": "doba.com",
                "usa_https": True,
                "localizacion": "Estados Unidos",
                "precio_referencia": 48,
                "moq": "Sin mínimo",
                "tiempo_envio": "2-7 días (USA)",
            },
        ]

    if mercado == "latinoamerica":
        return [
            {
                "nombre": "Melonn",
                "web": "https://www.melonn.com",
                "descripcion": (
                    "Plataforma de fulfillment y logística para ecommerce en "
                    "Latinoamérica. Almacenes en Colombia y México. "
                    "Gestión de inventario y envío local rápido."
                ),
                "fuente": "directorio_conocido",
                "dominio": "melonn.com",
                "usa_https": True,
                "localizacion": "Colombia / México",
                "precio_referencia": 38,
                "moq": "Varía",
                "tiempo_envio": "2-5 días (local)",
            },
        ]

    return []
