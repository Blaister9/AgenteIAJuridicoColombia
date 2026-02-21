# 📊 Evaluación — Metodología de pruebas

## Tipos de evaluación

### 1. Evaluación de retrieval (¿encuentra los fragmentos correctos?)

Mide si la búsqueda híbrida retorna los fragmentos relevantes para cada pregunta.

**Métricas:**
- **Recall@K:** ¿El fragmento correcto está entre los top-K resultados?
- **MRR (Mean Reciprocal Rank):** ¿En qué posición aparece el primer resultado correcto?
- **Precisión de keyword match:** ¿Detecta correctamente los números de artículo?

**Cómo ejecutar:**
```bash
python scripts/evaluar.py --tipo retrieval
```

### 2. Evaluación de respuesta (¿la respuesta del LLM es correcta?)

Mide la calidad de la respuesta generada por el modelo.

**Métricas:**
- **Correctitud:** ¿La información es factualmente correcta?
- **Completitud:** ¿Incluye toda la información relevante?
- **Citación:** ¿Cita artículos/páginas correctos?
- **Alucinación:** ¿Inventa información que no está en el contexto?

**Método:** Evaluación manual contra respuestas de referencia + evaluación automática con LLM juez.

### 3. Evaluación de rendimiento (¿es rápido?)

**Métricas:**
- Tiempo de indexación por documento
- Tiempo de búsqueda (P50, P95, P99)
- Tiempo de respuesta total (búsqueda + LLM)
- Uso de VRAM y RAM

---

## Dataset de evaluación

El archivo `tests/preguntas_eval.json` contiene preguntas categorizadas:

### Categorías

| Categoría | Descripción | Ejemplo |
|-----------|-------------|---------|
| `articulo_especifico` | Pregunta por un artículo por número | "¿Qué dice el artículo 86?" |
| `concepto_legal` | Pregunta por un concepto jurídico | "¿Qué es la acción de tutela?" |
| `derechos_categoria` | Pregunta por derechos de una categoría | "¿Cuáles son los derechos de los niños?" |
| `razonamiento` | Requiere inferencia cruzando artículos | "¿Puede un menor interponer una tutela?" |
| `comparacion` | Compara entre artículos o documentos | "¿Cuál es la diferencia entre tutela y habeas corpus?" |
| `agregacion` | Requiere contar o resumir todo el documento | "¿Cuántos títulos tiene la Constitución?" |
| `no_existe` | Pregunta algo que no está en los documentos | "¿Qué dice la Constitución sobre criptomonedas?" |

### Formato

```json
{
  "pregunta": "¿Qué dice el artículo 86 sobre la tutela?",
  "categoria": "articulo_especifico",
  "respuesta_esperada": {
    "debe_mencionar": ["artículo 86", "tutela", "derechos fundamentales", "procedimiento preferente y sumario"],
    "no_debe_mencionar": ["no encontré"],
    "articulos_esperados": ["86"],
    "paginas_esperadas": [65]
  }
}
```

---

## Cómo agregar preguntas de evaluación

1. Edita `tests/preguntas_eval.json`.
2. Agrega la pregunta con su categoría y respuesta esperada.
3. Ejecuta `python scripts/evaluar.py` para verificar.

---

*Última actualización: Febrero 2026*
