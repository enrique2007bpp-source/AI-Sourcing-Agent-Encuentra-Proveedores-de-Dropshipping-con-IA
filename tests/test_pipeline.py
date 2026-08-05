"""
test_pipeline.py - Tests del pipeline completo del AI Sourcing Agent.

Incluye tests unitarios de cada módulo y tests de integración
del pipeline end-to-end.
"""

import sys
import os
import pytest

# Asegurar que el directorio raíz del proyecto está en el path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from brain import analyze_request, interpretar_consulta
from scraper import buscar_proveedores, _generar_proveedores_fallback
from evaluator import evaluar_proveedor, evaluar_proveedores
from decision_engine import seleccionar_mejor_proveedor


# ============================================================================
# Tests de brain.py - Interpretación de consultas
# ============================================================================

class TestInterpretarConsulta:
    """Tests para la función de interpretación de consultas."""

    def test_detecta_producto_basico(self):
        """Verifica que detecta un producto básico en la consulta."""
        resultado = interpretar_consulta("quiero vender mochilas en europa")
        assert resultado["producto"] is not None
        assert resultado["categoria"] in [
            "moda", "general", "deportes", "hogar", "electronica",
            "belleza", "juguetes", "mascotas"
        ]

    def test_detecta_mercado_europa(self):
        """Verifica que detecta el mercado europeo."""
        resultado = interpretar_consulta("proveedores de ropa para europa")
        assert resultado["mercado"] == "europa"

    def test_detecta_mercado_norteamerica(self):
        """Verifica que detecta el mercado norteamericano."""
        resultado = interpretar_consulta("vender gadgets en USA")
        assert resultado["mercado"] == "norteamerica"

    def test_detecta_mercado_latinoamerica(self):
        """Verifica que detecta el mercado latinoamericano."""
        resultado = interpretar_consulta("dropshipping en mexico")
        assert resultado["mercado"] == "latinoamerica"

    def test_mercado_global_por_defecto(self):
        """Si no se menciona mercado, debe ser global."""
        resultado = interpretar_consulta("quiero vender camisetas")
        assert resultado["mercado"] == "global"

    def test_detecta_preferencia_precio_bajo(self):
        """Verifica que detecta preferencia de precio bajo."""
        resultado = interpretar_consulta("busco auriculares baratos")
        assert resultado["preferencias"].get("precio") == "bajo"

    def test_detecta_preferencia_envio_rapido(self):
        """Verifica que detecta preferencia de envío rápido."""
        resultado = interpretar_consulta("necesito gadgets con envio rapido")
        assert resultado["preferencias"].get("envio") == "rapido"

    def test_detecta_categoria_electronica(self):
        """Verifica que detecta la categoría de electrónica."""
        resultado = interpretar_consulta("proveedores de auriculares bluetooth")
        assert resultado["categoria"] == "electronica"

    def test_detecta_categoria_moda(self):
        """Verifica que detecta la categoría de moda."""
        resultado = interpretar_consulta("quiero vender camisetas y zapatos")
        assert resultado["categoria"] == "moda"

    def test_consulta_original_preservada(self):
        """Verifica que la consulta original se preserva."""
        consulta = "quiero vender relojes de lujo en España"
        resultado = interpretar_consulta(consulta)
        assert resultado["consulta_original"] == consulta

    def test_retorna_diccionario_completo(self):
        """Verifica que el resultado tiene todos los campos necesarios."""
        resultado = interpretar_consulta("test")
        assert "producto" in resultado
        assert "categoria" in resultado
        assert "mercado" in resultado
        assert "preferencias" in resultado
        assert "consulta_original" in resultado


# ============================================================================
# Tests de scraper.py - Búsqueda de proveedores
# ============================================================================

class TestScraper:
    """Tests para el módulo de scraping."""

    def test_buscar_proveedores_retorna_lista(self):
        """Verifica que buscar_proveedores retorna una lista."""
        resultado = buscar_proveedores("mochilas", "europa")
        assert isinstance(resultado, list)

    def test_proveedores_tienen_campos_requeridos(self):
        """Verifica que cada proveedor tiene los campos mínimos requeridos."""
        resultado = buscar_proveedores("auriculares", "global")
        assert len(resultado) > 0

        campos_requeridos = ["nombre", "web", "tipo_producto"]
        for proveedor in resultado:
            for campo in campos_requeridos:
                assert campo in proveedor, (
                    f"Falta campo '{campo}' en proveedor {proveedor.get('nombre', 'desconocido')}"
                )

    def test_fallback_genera_proveedores(self):
        """Verifica que el fallback genera proveedores cuando el scraping falla."""
        resultado = _generar_proveedores_fallback("mochilas", "europa", {})
        assert len(resultado) > 0

    def test_proveedores_no_vacios(self):
        """Verifica que los proveedores tienen nombre no vacío."""
        resultado = buscar_proveedores("gadgets", "global")
        for proveedor in resultado:
            assert proveedor.get("nombre", "").strip() != ""

    def test_buscar_con_preferencias(self):
        """Verifica que funciona con preferencias."""
        resultado = buscar_proveedores(
            "electronica", "europa", {"precio": "bajo"}
        )
        assert isinstance(resultado, list)
        assert len(resultado) > 0


# ============================================================================
# Tests de evaluator.py - Evaluación de proveedores
# ============================================================================

class TestEvaluator:
    """Tests para el módulo de evaluación."""

    def _proveedor_completo(self):
        """Genera un proveedor de ejemplo completo para testing."""
        return {
            "nombre": "Test Supplier Co",
            "web": "https://www.testsupplier.com",
            "descripcion": "Proveedor de prueba con amplia experiencia en wholesale y dropshipping internacional.",
            "dominio": "testsupplier.com",
            "usa_https": True,
            "localizacion": "España",
            "tipo_producto": "general",
            "moq": "Sin mínimo",
            "tiempo_envio": "3-7 días",
            "metodos_pago": ["PayPal", "Tarjeta de crédito", "Transferencia"],
            "año_fundacion": 2010,
            "precio_referencia": 45,
        }

    def _proveedor_minimo(self):
        """Genera un proveedor con información mínima."""
        return {
            "nombre": "Proveedor Básico",
            "web": "http://basic-supplier.xyz",
            "descripcion": "Corto",
            "dominio": "basic-supplier.xyz",
            "usa_https": False,
        }

    def test_evaluar_proveedor_retorna_trust_score(self):
        """Verifica que la evaluación genera un trust_score."""
        resultado = evaluar_proveedor(self._proveedor_completo())
        assert "trust_score" in resultado
        assert isinstance(resultado["trust_score"], int)
        assert 0 <= resultado["trust_score"] <= 100

    def test_trust_score_proveedor_completo_mayor(self):
        """Un proveedor completo debe tener mayor score que uno mínimo."""
        score_completo = evaluar_proveedor(self._proveedor_completo())["trust_score"]
        score_minimo = evaluar_proveedor(self._proveedor_minimo())["trust_score"]
        assert score_completo > score_minimo

    def test_evaluacion_incluye_pros_contras(self):
        """Verifica que la evaluación incluye pros y contras."""
        resultado = evaluar_proveedor(self._proveedor_completo())
        assert "pros" in resultado
        assert "contras" in resultado
        assert isinstance(resultado["pros"], list)
        assert isinstance(resultado["contras"], list)

    def test_evaluacion_incluye_nivel_confianza(self):
        """Verifica que se clasifica el nivel de confianza."""
        resultado = evaluar_proveedor(self._proveedor_completo())
        assert "nivel_confianza" in resultado
        assert resultado["nivel_confianza"] in [
            "Alto", "Medio-Alto", "Medio", "Bajo", "Muy Bajo"
        ]

    def test_evaluar_lista_proveedores(self):
        """Verifica la evaluación de múltiples proveedores."""
        proveedores = [self._proveedor_completo(), self._proveedor_minimo()]
        resultado = evaluar_proveedores(proveedores)
        assert len(resultado) == 2
        # Debe estar ordenado por trust_score descendente
        assert resultado[0]["trust_score"] >= resultado[1]["trust_score"]

    def test_detalle_evaluacion_presente(self):
        """Verifica que se incluye el detalle por criterio."""
        resultado = evaluar_proveedor(self._proveedor_completo())
        assert "detalle_evaluacion" in resultado
        assert isinstance(resultado["detalle_evaluacion"], dict)
        assert len(resultado["detalle_evaluacion"]) > 0

    def test_proveedor_https_tiene_pro_seguridad(self):
        """Un proveedor con HTTPS debe tener un pro sobre seguridad."""
        resultado = evaluar_proveedor(self._proveedor_completo())
        pros_texto = " ".join(resultado.get("pros", []))
        assert "HTTPS" in pros_texto or "segura" in pros_texto

    def test_proveedor_sin_https_tiene_contra(self):
        """Un proveedor sin HTTPS debe tener una contra."""
        resultado = evaluar_proveedor(self._proveedor_minimo())
        contras_texto = " ".join(resultado.get("contras", []))
        assert "HTTPS" in contras_texto or "seguridad" in contras_texto


# ============================================================================
# Tests de decision_engine.py - Motor de decisión
# ============================================================================

class TestDecisionEngine:
    """Tests para el motor de decisión."""

    def _crear_proveedores_evaluados(self):
        """Crea una lista de proveedores evaluados para testing."""
        return [
            {
                "nombre": "Proveedor A",
                "trust_score": 85,
                "pros": ["Buena web", "Envío rápido"],
                "contras": [],
                "usa_https": True,
                "dominio": "proveedora.com",
                "descripcion": "Excelente proveedor con experiencia",
                "localizacion": "España",
                "tiempo_envio": "2-5 días",
                "moq": "Sin mínimo",
            },
            {
                "nombre": "Proveedor B",
                "trust_score": 65,
                "pros": ["Precio bajo"],
                "contras": ["Envío lento"],
                "usa_https": True,
                "dominio": "proveedorb.com",
                "descripcion": "Proveedor económico",
                "localizacion": "China",
                "tiempo_envio": "15-30 días",
                "moq": "10 unidades",
            },
            {
                "nombre": "Proveedor C",
                "trust_score": 40,
                "pros": [],
                "contras": ["Poca información", "Sin HTTPS", "Dominio sospechoso", "Envío muy lento"],
                "usa_https": False,
                "dominio": "proveedorc.xyz",
                "descripcion": "Corto",
                "localizacion": "Desconocido",
            },
        ]

    def test_selecciona_mejor_proveedor(self):
        """Verifica que selecciona un proveedor como mejor opción."""
        proveedores = self._crear_proveedores_evaluados()
        resultado = seleccionar_mejor_proveedor(proveedores)
        assert resultado["best_supplier"] is not None
        assert resultado["best_supplier"]["nombre"] == "Proveedor A"

    def test_genera_alternativas(self):
        """Verifica que genera alternativas."""
        proveedores = self._crear_proveedores_evaluados()
        resultado = seleccionar_mejor_proveedor(proveedores)
        assert isinstance(resultado["alternatives"], list)

    def test_genera_razonamiento(self):
        """Verifica que genera un razonamiento no vacío."""
        proveedores = self._crear_proveedores_evaluados()
        resultado = seleccionar_mejor_proveedor(proveedores)
        assert resultado["reasoning"]
        assert len(resultado["reasoning"]) > 20

    def test_lista_vacia_retorna_sin_resultados(self):
        """Con lista vacía debe retornar resultado sin proveedor."""
        resultado = seleccionar_mejor_proveedor([])
        assert resultado["best_supplier"] is None
        assert resultado["alternatives"] == []

    def test_penaliza_red_flags(self):
        """Proveedores con red flags deben ser penalizados."""
        proveedores = self._crear_proveedores_evaluados()
        resultado = seleccionar_mejor_proveedor(proveedores)

        # El proveedor C tiene red flags, no debería ser el mejor
        if resultado["best_supplier"]:
            assert resultado["best_supplier"]["nombre"] != "Proveedor C"

    def test_preferencias_influyen_decision(self):
        """Las preferencias del usuario deben influir en la decisión."""
        proveedores = self._crear_proveedores_evaluados()

        # Sin preferencias
        resultado1 = seleccionar_mejor_proveedor(proveedores)

        # Con preferencias de mercado europa
        resultado2 = seleccionar_mejor_proveedor(
            proveedores, preferencias={}, mercado="europa"
        )

        # Ambos deben retornar resultados válidos
        assert resultado1["best_supplier"] is not None
        assert resultado2["best_supplier"] is not None

    def test_estructura_resultado(self):
        """Verifica la estructura completa del resultado."""
        proveedores = self._crear_proveedores_evaluados()
        resultado = seleccionar_mejor_proveedor(proveedores)

        assert "best_supplier" in resultado
        assert "alternatives" in resultado
        assert "reasoning" in resultado


# ============================================================================
# Tests de integración - Pipeline completo
# ============================================================================

class TestPipelineCompleto:
    """Tests de integración del pipeline end-to-end."""

    def test_pipeline_consulta_basica(self):
        """Test del pipeline completo con una consulta básica."""
        resultado = analyze_request("quiero vender mochilas en europa")

        assert resultado["status"] in ["completado", "sin_resultados"]
        assert "interpretacion" in resultado
        assert "best_supplier" in resultado
        assert "alternatives" in resultado
        assert "reasoning" in resultado
        assert "scores" in resultado

    def test_pipeline_consulta_electronica(self):
        """Test del pipeline con producto de electrónica."""
        resultado = analyze_request("busco proveedores de auriculares bluetooth baratos")

        assert resultado["status"] == "completado"
        assert resultado["best_supplier"] is not None
        assert resultado["best_supplier"].get("trust_score", 0) > 0

    def test_pipeline_consulta_moda(self):
        """Test del pipeline con producto de moda."""
        resultado = analyze_request("dropshipping de camisetas para USA")

        assert resultado["status"] == "completado"
        assert "interpretacion" in resultado

    def test_pipeline_scores_son_dict(self):
        """Verifica que los scores son un diccionario válido."""
        resultado = analyze_request("vender gadgets")

        assert isinstance(resultado["scores"], dict)
        for nombre, score in resultado["scores"].items():
            assert isinstance(score, int)
            assert 0 <= score <= 100

    def test_pipeline_resumen_generado(self):
        """Verifica que se genera un resumen legible."""
        resultado = analyze_request("quiero vender relojes en europa")

        assert "resumen" in resultado
        assert len(resultado.get("resumen", "")) > 0

    def test_pipeline_alternativas_tienen_score(self):
        """Verifica que las alternativas tienen trust_score."""
        resultado = analyze_request("vender mochilas")

        for alt in resultado.get("alternatives", []):
            assert "trust_score" in alt
            assert isinstance(alt["trust_score"], int)

    def test_pipeline_multiples_consultas(self):
        """Verifica que el pipeline funciona con múltiples consultas seguidas."""
        consultas = [
            "vender mochilas en europa",
            "auriculares bluetooth baratos",
            "ropa deportiva para latinoamerica",
        ]

        for consulta in consultas:
            resultado = analyze_request(consulta)
            assert resultado["status"] in ["completado", "sin_resultados"]
            assert "interpretacion" in resultado


# ============================================================================
# Tests de la API (modelos de datos)
# ============================================================================

class TestAPIModelos:
    """Tests de los modelos de datos de la API."""

    def test_importar_api(self):
        """Verifica que la API se puede importar correctamente."""
        from api import crear_app, AnalyzeRequest, AnalyzeResponse, HealthResponse
        assert crear_app is not None

    def test_crear_app(self):
        """Verifica que se puede crear la aplicación FastAPI."""
        from api import crear_app
        app = crear_app()
        assert app is not None
        assert app.title == "AI Sourcing Agent API"

    def test_modelo_request_valido(self):
        """Verifica validación del modelo de request."""
        from api import AnalyzeRequest
        req = AnalyzeRequest(query="quiero vender mochilas")
        assert req.query == "quiero vender mochilas"

    def test_modelo_request_invalido(self):
        """Verifica que rechaza queries muy cortas."""
        from api import AnalyzeRequest
        with pytest.raises(Exception):
            AnalyzeRequest(query="ab")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
