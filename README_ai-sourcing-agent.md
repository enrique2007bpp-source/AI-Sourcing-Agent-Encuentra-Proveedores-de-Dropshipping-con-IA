# AI Sourcing Agent — Encuentra Proveedores de Dropshipping con IA

> Describe qué quieres vender en lenguaje natural y el agente busca, evalúa y te recomienda el mejor proveedor de dropshipping con un Trust Score de 0 a 100.

---

## ¿Qué es esto?

AI Sourcing Agent es una aplicación backend + frontend que automatiza el proceso de encontrar proveedores para negocios de dropshipping. El usuario describe su producto en español (ej. *"quiero vender mochilas en Europa"*), y el sistema ejecuta un pipeline de 4 pasos: interpreta la intención, raspa la web en busca de proveedores relevantes, evalúa cada uno con 8 criterios ponderados y aplica un motor de decisión que detecta red flags antes de emitir una recomendación razonada.

No usa un LLM externo. Toda la inteligencia es un pipeline determinista en Python, lo que hace el sistema rápido, reproducible y sin coste de tokens.

---

## Pipeline de análisis

```
Consulta del usuario
        │
        ▼
  [1] brain.py — Interpretación NLP
      · Detecta categoría de producto (8 categorías)
      · Extrae producto específico con regex
      · Identifica mercado objetivo (Europa, LATAM, Asia, global…)
      · Infiere preferencias (precio bajo, envío rápido, MOQ bajo…)
        │
        ▼
  [2] scraper.py — Búsqueda de proveedores
      · Scraping web real (requests + BeautifulSoup4)
      · Fallback a catálogo curado si el scraping falla
      · Resultado: lista de proveedores candidatos
        │
        ▼
  [3] evaluator.py — Trust Score (0–100)
      · 8 criterios ponderados (ver tabla abajo)
      · Genera lista de pros y contras por proveedor
        │
        ▼
  [4] decision_engine.py — Selección final
      · Penalizaciones por red flags (sin HTTPS, dominio sospechoso…)
      · Bonificaciones por alineación con preferencias del usuario
      · Devuelve mejor proveedor + hasta 3 alternativas + razonamiento
```

---

## Criterios de evaluación (Trust Score)

| Criterio | Peso | Descripción |
|---|---|---|
| Seguridad web (HTTPS) | 1.0 | Uso de conexión segura |
| Calidad del dominio | 1.0 | TLD profesional, longitud adecuada |
| Información completa | 1.2 | Cantidad y calidad de datos disponibles |
| Antigüedad del negocio | 1.1 | Años de experiencia |
| Envío y logística | 1.3 | Tiempos de envío, almacenes locales |
| Pedido mínimo (MOQ) | 1.0 | Compatibilidad con dropshipping |
| Métodos de pago | 0.9 | Opciones seguras de pago |
| Coherencia de datos | 0.8 | Señales de legitimidad |

El motor de decisión aplica además penalizaciones automáticas por red flags independientemente del score (sin HTTPS: −15 pts, dominio `.xyz`/`.top`/`.buzz`: −25 pts, sin información: −20 pts).

---

## Stack

| Capa | Tecnología |
|---|---|
| Backend / API | Python 3.9+, FastAPI, Uvicorn |
| Scraping | Requests, BeautifulSoup4 |
| Frontend | HTML5 + CSS3 + JavaScript (vanilla, dark theme) |
| Tests | Pytest, HTTPX |
| Documentación API | Swagger / OpenAPI (automático) |

---

## Instalación

**Requisitos:** Python 3.9 o superior.

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/ai-sourcing-agent.git
cd ai-sourcing-agent

# 2. Crear entorno virtual
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt
```

---

## Uso

### Arrancar el servidor

```bash
python server.py
```

El servidor queda disponible en `http://localhost:8000`.

| URL | Descripción |
|---|---|
| `http://localhost:8000` | Interfaz de chat (frontend) |
| `http://localhost:8000/docs` | Documentación interactiva Swagger |
| `http://localhost:8000/health` | Health check |

### Llamar a la API directamente

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"query": "quiero vender mochilas en europa"}'
```

### Ejemplo de respuesta

```json
{
  "status": "completado",
  "best_supplier": {
    "nombre": "BigBuy",
    "web": "https://www.bigbuy.eu",
    "trust_score": 82,
    "pros": ["Envío rápido en Europa", "Sin pedido mínimo"],
    "contras": []
  },
  "alternatives": [
    { "nombre": "CJ Dropshipping", "trust_score": 71 }
  ],
  "reasoning": "BigBuy es la mejor opción con un score de 82/100...",
  "scores": { "BigBuy": 82, "CJ Dropshipping": 71 },
  "total_proveedores_analizados": 5
}
```

---

## Tests

```bash
pytest tests/test_pipeline.py -v
```

Los tests cubren el pipeline completo (unitarios + integración) con HTTPX como cliente de prueba.

---

## Variables de entorno

| Variable | Default | Descripción |
|---|---|---|
| `HOST` | `0.0.0.0` | Host del servidor |
| `PORT` | `8000` | Puerto del servidor |
| `LOG_LEVEL` | `INFO` | Nivel de logging (`DEBUG`, `INFO`, `WARNING`) |

---

## Estructura del proyecto

```
ai-sourcing-agent/
├── brain.py              # Orquestación del pipeline + interpretación NLP
├── scraper.py            # Búsqueda de proveedores (scraping web + fallback)
├── evaluator.py          # Trust Score con criterios ponderados
├── decision_engine.py    # Motor de decisión y detección de red flags
├── api.py                # Endpoints REST (FastAPI + Pydantic)
├── server.py             # Punto de entrada, logging y archivos estáticos
├── requirements.txt      # Dependencias
├── static/
│   ├── index.html        # Interfaz chat (dark theme)
│   ├── style.css         # Estilos
│   └── app.js            # Lógica frontend
└── tests/
    └── test_pipeline.py  # Tests unitarios e integración
```

---

## Roadmap

- [ ] Integración con un LLM real (Claude / GPT) para interpretación más robusta
- [ ] Base de datos persistente de proveedores evaluados
- [ ] Autenticación y historial de búsquedas por usuario
- [ ] Exportación de resultados a PDF / CSV
- [ ] Soporte para más mercados y categorías de nicho

---

## Licencia

MIT — libre para uso personal y comercial.

---

*Proyecto de portfolio. Pipeline 100% determinista en Python, sin dependencias de APIs de IA externas.*
