# 🏗️ Arquitectura — Decisiones y justificación

## ADR-001: Sin LangChain

**Decisión:** No usar LangChain como framework de orquestación.

**Contexto:** LangChain es el framework más popular para aplicaciones RAG pero presenta problemas significativos para un proyecto a largo plazo.

**Razones:**
- LangChain cambia APIs frecuentemente entre versiones, rompiendo código existente.
- Para un RAG directo (PDF → chunks → embeddings → búsqueda → LLM), las abstracciones de LangChain agregan complejidad innecesaria.
- Las dependencias de LangChain son pesadas (~50+ paquetes transitivos).
- Debugging es difícil porque los errores se esconden detrás de capas de abstracción.

**Alternativa elegida:** Uso directo de librerías base: `ollama`, `chromadb`, `pypdf`, `sentence-transformers`. Total: 4 dependencias core.

**Consecuencias:**
- Más código propio (pero más simple y debuggeable).
- Control total sobre el flujo de datos.
- Actualizaciones más fáciles (cada lib se actualiza independientemente).

---

## ADR-002: Búsqueda híbrida (keyword + semántica)

**Decisión:** Implementar búsqueda en 3 capas: metadata exacta → texto contains → embeddings semánticos.

**Contexto:** La búsqueda puramente semántica (embeddings) falla para encontrar artículos específicos por número. El embedding de "artículo 86" no es semánticamente cercano al texto real del artículo 86.

**Razones:**
- Documentos legales se consultan frecuentemente por número de artículo.
- La búsqueda por keywords es determinista y precisa para matches exactos.
- La semántica complementa para preguntas conceptuales ("¿qué es la tutela?").

**Implementación:**
1. Extraer keywords legales de la pregunta (números de artículo, términos como "tutela").
2. Buscar primero por metadata exacta (`articulo: "86"`).
3. Buscar por texto contains (`$contains: "ARTÍCULO 86"`).
4. Buscar por similitud semántica (embeddings coseno).
5. Combinar: keywords primero (más precisos) + semánticos después.

---

## ADR-003: Chunks enriquecidos con contexto legal

**Decisión:** Prepend el contexto legal (Título/Capítulo) al inicio de cada chunk.

**Contexto:** Los fragmentos de texto pierden su ubicación dentro de la estructura del documento. Un chunk que dice "Toda persona tiene derecho a la vida" no indica que pertenece al Título II, Capítulo 1 sobre derechos fundamentales.

**Implementación:**
```
ANTES:  "Toda persona tiene derecho a la vida. No habrá pena de muerte."
DESPUÉS: "[TITULO II / CAPITULO 1 - DE LOS DERECHOS FUNDAMENTALES]
          Toda persona tiene derecho a la vida. No habrá pena de muerte."
```

**Beneficio:** El embedding del chunk ahora captura tanto el contenido como su contexto estructural, mejorando el retrieval para preguntas como "¿cuáles son los derechos fundamentales?".

---

## ADR-004: ChromaDB como base vectorial inicial

**Decisión:** Usar ChromaDB para almacenamiento vectorial.

**Contexto:** Necesitamos una base vectorial que sea fácil de instalar, funcione localmente, y persista en disco.

**Razones para ChromaDB:**
- Instalación trivial (`pip install chromadb`).
- Persistencia local en disco.
- Soporta metadata filtering (`where` clauses) necesario para búsqueda por keywords.
- Sin dependencias externas (no requiere servidor separado).

**Limitaciones conocidas:**
- No escala bien para 100+ usuarios concurrentes.
- Sin replicación ni alta disponibilidad.
- Rendimiento degrada con millones de documentos.

**Plan de migración (Fase 4):** Migrar a Qdrant cuando se necesite escala multi-usuario. La interfaz de consulta es similar, la migración será principalmente de configuración.

---

## ADR-005: Modelo de embeddings multilingüe

**Decisión:** Usar `paraphrase-multilingual-MiniLM-L12-v2` para embeddings.

**Contexto:** Los modelos de embeddings por defecto (en inglés) tienen mal rendimiento para texto jurídico en español.

**Razones:**
- Soporta español nativamente (entrenado en 50+ idiomas).
- Tamaño pequeño (420MB) — no compite con la VRAM del LLM.
- Buen balance calidad/velocidad para retrieval.
- Genera embeddings de 384 dimensiones (eficiente en almacenamiento).

**Alternativas consideradas:**
- `all-MiniLM-L6-v2`: más rápido pero solo inglés.
- `multilingual-e5-large`: mejor calidad pero 3x más lento.
- Embeddings de Ollama: evitaría una dependencia pero calidad inferior para retrieval.

---

## ADR-006: Ollama como runtime de LLM local

**Decisión:** Usar Ollama para ejecutar modelos de lenguaje localmente.

**Razones:**
- Instalación simple (un ejecutable).
- Gestión automática de VRAM y cuantización.
- API HTTP estándar + librería Python oficial.
- Soporta múltiples modelos simultáneamente.
- Comunidad activa y modelos actualizados frecuentemente.

**Modelo elegido: Qwen 2.5 14B**
- Mejor calidad en español que Llama 3.1 8B para texto jurídico.
- Cabe en 12GB VRAM (cuantizado Q4).
- Balance razonable entre calidad y velocidad (~15s por respuesta).

---

*Última actualización: Febrero 2026*
