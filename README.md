# AI Sourcing Agent para Dropshipping

Aplicación SaaS que utiliza inteligencia artificial para encontrar, evaluar y recomendar los mejores proveedores de dropshipping según tu idea de producto.

## Características

- **Búsqueda inteligente de proveedores**: Scraping web real con fallback de datos curados
- **Evaluación multi-criterio**: Trust Score (0-100) basado en 8 criterios ponderados
- **Motor de decisión avanzado**: No solo ranking por score, aplica lógica de negocio y detecta red flags
- **Interpretación de lenguaje natural**: Describe tu idea en español y el sistema la interpreta
- **Interfaz tipo chat**: Frontend minimalista y profesional con tema oscuro
- **API REST completa**: Documentación automática con Swagger/OpenAPI

## Estructura del Proyecto

```
ai-sourcing-agent/
├── brain.py              # Orquestación del pipeline completo
├── scraper.py            # Búsqueda de proveedores (scraping web)
├── evaluator.py          # Evaluación de calidad (trust_score)
├── decision_engine.py    # Comparación y selección del mejor proveedor
├── api.py                # API REST con FastAPI
├── server.py             # Servidor principal (punto de entrada)
├── requirements.txt      # Dependencias
├── README.md             # Este archivo
├── static/
│   ├── index.html        # Interfaz tipo chat
│   ├── style.css         # Estilos (dark theme)
│   └── app.js            # Lógica del frontend
└── tests/
    └── test_pipeline.py  # Tests unitarios e integración
```

## Instalación

### Requisitos previos
- Python 3.9 o superior
- pip (gestor de paquetes de Python)

### Pasos

1. **Clonar o descargar el proyecto**

2. **Crear entorno virtual** (recomendado):
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

3. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

## Uso

### Iniciar el servidor

```bash
python server.py
```

El servidor arrancará en `http://localhost:8000`.

### Acceder a la interfaz

- **Frontend**: http://localhost:8000/static/index.html (o http://localhost:8000)
- **Documentación API**: http://localhost:8000/docs
- **Health check**: http://localhost:8000/health

### Usar la API directamente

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
  "alternatives": [...],
  "reasoning": "BigBuy es la mejor opción con un score de 82/100...",
  "scores": {"BigBuy": 82, "CJ Dropshipping": 71, ...}
}
```

## Ejecutar Tests

```bash
pytest tests/test_pipeline.py -v
```

## Criterios de Evaluación

El sistema evalúa cada proveedor con 8 criterios ponderados:

| Criterio | Peso | Descripción |
|----------|------|-------------|
| Seguridad web (HTTPS) | 1.0 | Uso de conexión segura |
| Calidad del dominio | 1.0 | TLD profesional, longitud adecuada |
| Información completa | 1.2 | Cantidad y calidad de datos disponibles |
| Antigüedad del negocio | 1.1 | Años de experiencia |
| Envío y logística | 1.3 | Tiempos de envío, almacenes locales |
| Pedido mínimo (MOQ) | 1.0 | Compatibilidad con dropshipping |
| Métodos de pago | 0.9 | Opciones seguras de pago |
| Coherencia de datos | 0.8 | Señales de legitimidad |

## Variables de Entorno

| Variable | Default | Descripción |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Host del servidor |
| `PORT` | `8000` | Puerto del servidor |
| `LOG_LEVEL` | `INFO` | Nivel de logging |

## Tecnologías

- **Backend**: Python, FastAPI, Uvicorn
- **Scraping**: Requests, BeautifulSoup4
- **Frontend**: HTML5, CSS3, JavaScript (vanilla)
- **Testing**: Pytest
