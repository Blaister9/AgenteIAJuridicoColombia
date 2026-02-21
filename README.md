# ⚖️ Agente Jurídico IA — Colombia

**Sistema de consulta jurídica inteligente basado en RAG (Retrieval-Augmented Generation) con modelos de lenguaje locales.**

Permite a ciudadanos y profesionales del derecho consultar documentos legales colombianos mediante lenguaje natural, obteniendo respuestas precisas con citación de fuentes.

---

## 🎯 Visión

Crear un asistente jurídico accesible para el ciudadano colombiano que pueda:

- Responder preguntas sobre legislación colombiana citando artículos específicos
- Analizar documentos legales complejos (sentencias, tutelas, contratos)
- Razonar sobre casos jurídicos cruzando múltiples fuentes legales
- Funcionar como herramienta de consulta confiable para abogados y ciudadanos

> **Estado actual:** Prototipo funcional (v4) — consulta local con RAG híbrido sobre documentos PDF.

---

## 🏗️ Arquitectura

```
┌─────────────────────────────────────────────────────┐
│                   USUARIO                           │
│              (Terminal / API REST)                   │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│              CAPA DE BÚSQUEDA HÍBRIDA               │
│                                                     │
│  ┌─────────────────┐    ┌────────────────────────┐  │
│  │ Keyword Search   │    │ Semantic Search        │  │
│  │ (artículos,      │    │ (embeddings +          │  │
│  │  términos legales)│    │  similitud coseno)     │  │
│  └────────┬─────────┘    └───────────┬────────────┘  │
│           │         MERGE            │               │
│           └──────────┬───────────────┘               │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│              BASE VECTORIAL (ChromaDB)               │
│                                                     │
│  Chunks enriquecidos con:                           │
│  • Contexto legal (Título/Capítulo)                 │
│  • Número de artículo (metadata)                    │
│  • Texto limpio + embeddings multilingual           │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│              MODELO DE LENGUAJE (LLM)                │
│                                                     │
│  Local: Ollama (Qwen 2.5 14B)                      │
│  Producción: Claude API / GPT-4 (planificado)      │
│                                                     │
│  Prompt especializado en derecho colombiano          │
└─────────────────────────────────────────────────────┘
```

---

## 📋 Requisitos

### Hardware mínimo (desarrollo local)
| Componente | Mínimo | Recomendado |
|-----------|--------|-------------|
| GPU VRAM | 8 GB (modelo 7B) | 12+ GB (modelo 14B) |
| RAM | 16 GB | 32+ GB |
| Almacenamiento | 20 GB | 50+ GB |

### Hardware producción (100+ usuarios)
| Componente | Especificación |
|-----------|---------------|
| GPU | NVIDIA A100 40GB / 2x RTX 4090 |
| RAM | 64+ GB |
| CPU | 16+ cores |
| Almacenamiento | SSD NVMe 500+ GB |

### Software
- Python 3.10+
- [Ollama](https://ollama.com/) (para modelos locales)
- NVIDIA drivers + CUDA (para GPU)

---

## 🚀 Instalación

### 1. Clonar repositorio

```bash
git clone https://github.com/TU_USUARIO/agente-juridico-colombia.git
cd agente-juridico-colombia
```

### 2. Crear entorno virtual

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Instalar Ollama y modelo

```bash
# Descargar e instalar Ollama desde https://ollama.com/

# Descargar modelo (elegir según VRAM disponible)
ollama pull qwen2.5:14b    # 12+ GB VRAM
# o
ollama pull qwen2.5:7b     # 8+ GB VRAM
```

### 5. Agregar documentos

```bash
mkdir -p documentos
# Coloca tus PDFs legales en la carpeta ./documentos
```

### 6. Ejecutar

```bash
python src/agente.py
```

---

## 📁 Estructura del proyecto

```
agente-juridico-colombia/
├── src/                        # Código fuente
│   ├── agente.py               # Agente principal (CLI)
│   ├── config.py               # Configuración centralizada
│   ├── extractor.py            # Extracción de texto de PDFs
│   ├── chunker.py              # Chunking con contexto legal
│   ├── vectordb.py             # Manejo de ChromaDB
│   ├── buscador.py             # Búsqueda híbrida
│   └── llm.py                  # Interfaz con Ollama/APIs
│
├── tests/                      # Tests
│   ├── test_extractor.py
│   ├── test_chunker.py
│   ├── test_buscador.py
│   ├── test_integracion.py
│   └── preguntas_eval.json     # Preguntas de evaluación con respuestas esperadas
│
├── docs/                       # Documentación
│   ├── ARQUITECTURA.md         # Decisiones de arquitectura
│   ├── ROADMAP.md              # Plan de desarrollo
│   ├── SEGURIDAD.md            # Consideraciones de seguridad
│   └── EVALUACION.md           # Metodología de evaluación
│
├── scripts/                    # Scripts utilitarios
│   ├── evaluar.py              # Evaluar calidad de respuestas
│   └── benchmark.py            # Benchmark de rendimiento
│
├── documentos/                 # PDFs legales (NO en git)
├── db_vectorial/               # Base vectorial (NO en git)
│
├── .gitignore
├── .env.example                # Variables de entorno ejemplo
├── requirements.txt
├── LICENSE
└── README.md
```

---

## 🔧 Uso

### Comandos disponibles

| Comando | Descripción |
|---------|-------------|
| *(escribir pregunta)* | Consulta RAG híbrida sobre documentos cargados |
| `directo: <pregunta>` | Consulta al LLM sin RAG (conocimiento general) |
| `buscar: <término>` | Ver fragmentos encontrados sin consultar LLM (debug) |
| `reindexar` | Recargar y reindexar todos los documentos |
| `status` | Ver estado de la base vectorial |
| `ayuda` | Mostrar comandos |
| `salir` | Terminar |

### Ejemplos

```
❓ Tu pregunta: ¿Qué dice el artículo 86 sobre la tutela?
   → Búsqueda híbrida: keyword match + semántica

❓ Tu pregunta: ¿Cuáles son los derechos fundamentales?
   → Búsqueda semántica

❓ Tu pregunta: directo: ¿cuántos artículos tiene la Constitución?
   → Respuesta con conocimiento general del LLM

❓ Tu pregunta: buscar: habeas corpus
   → Ver fragmentos encontrados (debug)
```

---

## 📊 Evaluación

### Métricas actuales (v4 — Constitución Política 1991)

| Tipo de pregunta | Precisión | Tiempo promedio |
|-----------------|-----------|-----------------|
| Artículo específico por número | ✅ Alta | ~15s |
| Concepto legal (tutela, habeas corpus) | ✅ Alta | ~15s |
| Derechos de una categoría | ⚠️ Parcial | ~18s |
| Conteo/agregación | ❌ No aplica RAG | ~6s |
| Razonamiento complejo multi-artículo | 🔄 Por evaluar | — |

### Limitaciones conocidas

1. **Preguntas de agregación** (conteos, "todos los artículos que...") no funcionan bien con RAG — requieren procesamiento del documento completo.
2. **Razonamiento complejo** limitado por el tamaño del modelo (14B). Modelos más grandes (70B+) o APIs (Claude) mejoran significativamente.
3. **Cobertura de respuestas amplias** limitada a TOP_K fragmentos — preguntas muy amplias pueden dar respuestas incompletas.
4. **PDFs con OCR deficiente** pueden producir texto corrupto.

---

## 🗺️ Roadmap

Ver [docs/ROADMAP.md](docs/ROADMAP.md) para el plan detallado.

### Resumen de fases

| Fase | Estado | Descripción |
|------|--------|-------------|
| 1. Prototipo CLI | ✅ Completado | RAG híbrido local con Ollama |
| 2. Testing y evaluación | 🔄 En progreso | Suite de pruebas, benchmark |
| 3. API REST | 📋 Planificado | FastAPI para backend multi-usuario |
| 4. Más documentos | 📋 Planificado | Código Sustantivo del Trabajo, sentencias |
| 5. Modelo de producción | 📋 Planificado | Claude API / modelo 70B+ |
| 6. Frontend web/móvil | 📋 Planificado | Interfaz para ciudadanos |

---

## 🔒 Seguridad

Ver [docs/SEGURIDAD.md](docs/SEGURIDAD.md) para detalles completos.

- Los documentos legales se procesan localmente.
- No se envían datos a servicios externos (en modo local).
- La base vectorial se almacena cifrada en disco (planificado).
- Rate limiting y autenticación para modo API (planificado).

---

## 🤝 Contribuir

1. Fork el repositorio
2. Crea una rama (`git checkout -b feature/nueva-funcionalidad`)
3. Commit (`git commit -m 'Agrega nueva funcionalidad'`)
4. Push (`git push origin feature/nueva-funcionalidad`)
5. Abre un Pull Request

---

## 📄 Licencia

MIT License — ver [LICENSE](LICENSE) para detalles.

---

## ⚠️ Disclaimer

Este sistema es una **herramienta de consulta** y **no constituye asesoría jurídica profesional**. Las respuestas generadas por IA pueden contener errores o interpretaciones incorrectas. Siempre consulte con un abogado para decisiones legales importantes.

---

*Desarrollado con 🇨🇴 para el ciudadano colombiano.*
