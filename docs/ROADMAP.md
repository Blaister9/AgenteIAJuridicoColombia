# 🗺️ Roadmap — Agente Jurídico IA Colombia

## Fase 1: Prototipo CLI ✅ Completado

**Objetivo:** Demostrar que RAG local funciona para consulta jurídica colombiana.

- [x] Extracción de texto de PDFs (PyPDF)
- [x] Chunking inteligente con separadores legales
- [x] Enriquecimiento de chunks con contexto (Título/Capítulo)
- [x] Base vectorial local (ChromaDB)
- [x] Embeddings multilingüe (paraphrase-multilingual-MiniLM-L12-v2)
- [x] Búsqueda híbrida (keyword + semántica)
- [x] Detección de artículos por número en metadata
- [x] Integración con Ollama (Qwen 2.5 14B)
- [x] Prompt especializado para derecho colombiano
- [x] Modo directo (sin RAG) para conocimiento general
- [x] Modo debug (`buscar:`) para inspeccionar retrieval
- [x] Constitución Política de 1991 como documento de prueba

---

## Fase 2: Refactorización + Testing 🔄 En progreso

**Objetivo:** Código modular, testeable y con evaluación de calidad medible.

### 2.1 Refactorización a módulos

- [ ] Separar `agente.py` monolítico en módulos (`extractor.py`, `chunker.py`, `vectordb.py`, `buscador.py`, `llm.py`)
- [ ] Archivo de configuración centralizado (`config.py` o `.env`)
- [ ] Logging estructurado (reemplazar prints por `logging`)
- [ ] Manejo de errores consistente

### 2.2 Suite de pruebas

- [ ] **Tests unitarios:** extracción de PDF, chunking, detección de artículos
- [ ] **Tests de retrieval:** dado pregunta X, ¿los fragmentos correctos están en top-K?
- [ ] **Tests de respuesta:** dado pregunta X, ¿la respuesta menciona los artículos esperados?
- [ ] **Dataset de evaluación:** JSON con 50+ preguntas categorizadas:
  - Artículo específico por número (ej: "¿Qué dice el art. 86?")
  - Concepto legal (ej: "¿Qué es la acción de tutela?")
  - Pregunta amplia (ej: "¿Cuáles son los derechos fundamentales?")
  - Razonamiento (ej: "¿Puede un menor interponer tutela?")
  - Multi-documento (ej: "¿Qué dice la Constitución vs el Código Sustantivo sobre...?")

### 2.3 Benchmark de rendimiento

- [ ] Medir: tiempo de indexación, tiempo de búsqueda, tiempo de respuesta
- [ ] Comparar: Qwen 7B vs 14B vs 32B (calidad vs velocidad)
- [ ] Medir: precisión de retrieval (Recall@K, MRR)

---

## Fase 3: Más documentos legales 📋 Planificado

**Objetivo:** Ampliar la base de conocimiento a los cuerpos legales más consultados.

### Documentos prioritarios

| Prioridad | Documento | Razón |
|-----------|-----------|-------|
| 🔴 Alta | Código Sustantivo del Trabajo | Consultas laborales son las más frecuentes |
| 🔴 Alta | Código General del Proceso | Procedimientos judiciales |
| 🟡 Media | Código Penal (Ley 599/2000) | Consultas penales comunes |
| 🟡 Media | Código Civil | Derecho de familia, contratos |
| 🟢 Baja | Estatuto Tributario | Consultas fiscales |
| 🟢 Baja | Sentencias hito Corte Constitucional | Jurisprudencia clave |

### Mejoras de ingesta

- [ ] Soporte para DOCX además de PDF
- [ ] OCR para PDFs escaneados (Tesseract)
- [ ] Detección automática de tipo de documento legal
- [ ] Chunking adaptativo según tipo de documento (sentencia vs ley vs decreto)
- [ ] Metadata enriquecida (fecha, autor, tipo de norma, vigencia)

---

## Fase 4: API REST 📋 Planificado

**Objetivo:** Backend multi-usuario con API para consumo desde web/móvil.

### Stack planificado

- **Framework:** FastAPI
- **Auth:** JWT + rate limiting
- **Cola de tareas:** Celery + Redis (para consultas concurrentes)
- **Base vectorial:** Qdrant (escala mejor que ChromaDB para multi-usuario)
- **Caché:** Redis (cachear respuestas frecuentes)
- **Monitoreo:** Prometheus + Grafana

### Endpoints planificados

```
POST /api/v1/consultar          # Consulta RAG
POST /api/v1/consultar/directo  # Consulta sin RAG
POST /api/v1/documentos/subir   # Subir documento (admin)
GET  /api/v1/documentos         # Listar documentos disponibles
GET  /api/v1/status             # Estado del sistema
POST /api/v1/feedback           # Feedback del usuario sobre respuesta
```

### Seguridad API

- [ ] Autenticación JWT
- [ ] Rate limiting por usuario (10 consultas/minuto free tier)
- [ ] Validación de entrada (sanitización de preguntas)
- [ ] CORS configurado
- [ ] Logs de auditoría
- [ ] HTTPS obligatorio

---

## Fase 5: Modelo de producción 📋 Planificado

**Objetivo:** Calidad de respuesta nivel profesional para razonamiento legal complejo.

### Opciones evaluadas

| Opción | Pros | Contras | Costo estimado |
|--------|------|---------|----------------|
| Qwen 2.5 72B local | Sin costo por query, privacidad total | Requiere A100 40GB+, lento | Hardware: ~$8K-15K |
| Claude API (Sonnet) | Excelente razonamiento, rápido | Costo por token, datos salen | ~$0.01-0.05 por consulta |
| Híbrido (local + API) | Balance costo/calidad | Complejidad de routing | Variable |

### Estrategia recomendada

1. **Retrieval local** (ChromaDB/Qdrant) — siempre local, sin costo
2. **Modelo pequeño local** para preguntas simples (artículo específico, definiciones)
3. **API (Claude)** para razonamiento complejo (análisis de caso, interpretación cruzada)
4. **Router inteligente** que clasifica la complejidad de la pregunta y elige el modelo

### Mejoras de calidad

- [ ] Re-ranking de resultados (cross-encoder después del retrieval)
- [ ] Multi-query: reformular pregunta del usuario en 3 variantes para mejor cobertura
- [ ] Respuestas con cadena de razonamiento (Chain of Thought)
- [ ] Verificación de respuesta (¿la respuesta es consistente con los fragmentos?)

---

## Fase 6: Frontend Web/Móvil 📋 Planificado

**Objetivo:** Interfaz accesible para el ciudadano colombiano.

### Web

- **Framework:** Next.js o React
- **Diseño:** Mobile-first, accesible (WCAG 2.1)
- **Funcionalidades:** Chat, historial, documentos disponibles, feedback

### Móvil

- **Framework:** React Native o Flutter
- **Funcionalidades:** Mismas que web + notificaciones, modo offline parcial

### Experiencia de usuario

- [ ] Chat conversacional con historial
- [ ] Citación visual de fuentes (click para ver artículo completo)
- [ ] Selector de documentos legales ("Consultar sobre: Constitución / Código del Trabajo / ...")
- [ ] Modo oscuro
- [ ] Idioma: español colombiano
- [ ] Accesibilidad (lectores de pantalla, alto contraste)

---

## Métricas de éxito por fase

| Fase | Métrica | Objetivo |
|------|---------|----------|
| 2 | Recall@5 en retrieval | > 85% |
| 2 | Precisión de respuesta (evaluación manual) | > 80% |
| 3 | Documentos indexados | 5+ cuerpos legales |
| 4 | Consultas concurrentes | 100+ usuarios simultáneos |
| 4 | Tiempo de respuesta P95 | < 10 segundos |
| 5 | Precisión en razonamiento complejo | > 75% |
| 6 | Usuarios activos mensuales | 1,000+ |

---

*Última actualización: Febrero 2026*
