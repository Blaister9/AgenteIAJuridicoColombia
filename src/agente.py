"""
⚖️ Agente Jurídico Local — ANDJE v4
Sin LangChain. Solo: ollama, chromadb, pypdf, sentence-transformers.

Mejoras v4:
  - BÚSQUEDA HÍBRIDA: semántica + keywords (encuentra artículos por número)
  - Comando 'buscar: X' para ver qué fragmentos encuentra sin consultar el LLM
  - Chunks enriquecidos con contexto legal
  - Modo directo para preguntas generales

Dependencias:
    pip install ollama chromadb pypdf sentence-transformers
"""

import os
import sys
import shutil
import re
import time
import ollama
import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

# --- Configuración ---
MODELO = "qwen2.5:14b"
CARPETA_DOCS = "./documentos"
CARPETA_DB = "./db_vectorial"
EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 250
TOP_K = 8
SIMILITUD_MINIMA = 0.55

# --- Prompts ---
SYSTEM_PROMPT = """Eres un asistente jurídico especializado en derecho colombiano.
Tu función es analizar documentos legales y responder con precisión.

REGLAS:
1. Responde basándote PRINCIPALMENTE en el contexto proporcionado.
2. Si la pregunta requiere información que NO está en el contexto (como conteos totales,
   comparaciones entre documentos completos, o datos estadísticos), dilo claramente
   y ofrece lo que SÍ puedes responder con el contexto disponible.
3. Cita artículos, secciones, numerales o páginas cuando sea posible.
4. Cuando enumeres artículos o derechos, sé lo más completo posible con el contexto dado.
5. Si el contexto es ambiguo, indica las posibles interpretaciones.
6. Responde en español."""

SYSTEM_PROMPT_DIRECTO = """Eres un asistente jurídico especializado en derecho colombiano.
Responde con tu conocimiento general sobre derecho colombiano.
Sé preciso y cita fuentes legales cuando sea posible.
Aclara que estás respondiendo con conocimiento general, no con documentos específicos.
Responde en español."""


# =============================================
#  1. EXTRACCIÓN DE PDFs
# =============================================

def limpiar_texto(texto: str) -> str:
    """Limpia texto extraído de PDFs."""
    texto = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', texto)
    texto = re.sub(r'[^\S\n]+', ' ', texto)
    texto = re.sub(r'\n{4,}', '\n\n\n', texto)
    return texto.strip()


def extraer_pdfs(carpeta: str) -> list[dict]:
    """Extrae texto de todos los PDFs."""
    paginas = []
    if not os.path.exists(carpeta):
        os.makedirs(carpeta)
        return paginas

    archivos = [f for f in os.listdir(carpeta) if f.lower().endswith(".pdf")]
    for archivo in archivos:
        ruta = os.path.join(carpeta, archivo)
        try:
            reader = PdfReader(ruta)
            for i, page in enumerate(reader.pages):
                texto = page.extract_text()
                if texto:
                    texto = limpiar_texto(texto)
                    if len(texto) > 20:
                        paginas.append({
                            "texto": texto,
                            "fuente": archivo,
                            "pagina": i + 1,
                        })
        except Exception as e:
            print(f"  ⚠️  Error leyendo {archivo}: {e}")

    print(f"✅ {len(paginas)} páginas extraídas de {len(archivos)} archivos")
    return paginas


# =============================================
#  2. CHUNKING CON CONTEXTO ENRIQUECIDO
# =============================================

def detectar_contexto_legal(texto: str) -> str:
    """Detecta título/capítulo/sección actual del texto."""
    partes = []
    titulo = re.search(r'(T[IÍ]TULO\s+[IVXLCDM\d]+[^\n]*)', texto, re.IGNORECASE)
    if titulo:
        partes.append(titulo.group(1).strip())
    capitulo = re.search(r'(CAP[IÍ]TULO\s+[IVXLCDM\d]+[^\n]*)', texto, re.IGNORECASE)
    if capitulo:
        partes.append(capitulo.group(1).strip())
    return " / ".join(partes) if partes else ""


def hacer_chunks(paginas: list[dict]) -> list[dict]:
    """Divide páginas en fragmentos con contexto legal enriquecido."""
    patron_legal = re.compile(
        r'\n(?=ART[IÍ]CULO|CONSIDERANDO|RESUELVE|PAR[AÁ]GRAFO|'
        r'NUMERAL|HECHOS|PRETENSIONES|PRUEBAS|'
        r'CAP[IÍ]TULO|T[IÍ]TULO)',
        re.IGNORECASE
    )

    chunks = []
    contexto_actual = ""

    for pag in paginas:
        texto = pag["texto"]

        nuevo_contexto = detectar_contexto_legal(texto)
        if nuevo_contexto:
            contexto_actual = nuevo_contexto

        secciones = patron_legal.split(texto)

        for seccion in secciones:
            seccion = seccion.strip()
            if not seccion or len(seccion) < 20:
                continue

            # Detectar número de artículo si existe
            art_match = re.match(
                r'(?:ART[IÍ]CULO)\s*(\d+[A-Za-z]?)',
                seccion, re.IGNORECASE
            )
            num_articulo = art_match.group(1) if art_match else ""

            if contexto_actual:
                texto_enriquecido = f"[{contexto_actual}]\n{seccion}"
            else:
                texto_enriquecido = seccion

            if len(texto_enriquecido) <= CHUNK_SIZE:
                chunks.append({
                    "texto": texto_enriquecido,
                    "fuente": pag["fuente"],
                    "pagina": pag["pagina"],
                    "contexto": contexto_actual,
                    "articulo": num_articulo,
                })
            else:
                sub_chunks = _dividir_texto(seccion, CHUNK_SIZE, CHUNK_OVERLAP)
                for idx, sc in enumerate(sub_chunks):
                    if contexto_actual:
                        sc_enriquecido = f"[{contexto_actual}]\n{sc}"
                    else:
                        sc_enriquecido = sc
                    chunks.append({
                        "texto": sc_enriquecido,
                        "fuente": pag["fuente"],
                        "pagina": pag["pagina"],
                        "contexto": contexto_actual,
                        "articulo": num_articulo if idx == 0 else "",
                    })

    print(f"✅ {len(chunks)} fragmentos creados (con contexto legal enriquecido)")

    # Mostrar estadísticas de artículos detectados
    arts = [c["articulo"] for c in chunks if c["articulo"]]
    if arts:
        print(f"   → {len(arts)} fragmentos con artículo identificado (ej: Art. {', '.join(arts[:5])}...)")

    return chunks


def _dividir_texto(texto: str, tam: int, overlap: int) -> list[str]:
    """Divide texto largo en fragmentos con overlap."""
    MAX_TEXTO = 50_000
    if len(texto) > MAX_TEXTO:
        texto = texto[:MAX_TEXTO]

    fragmentos = []
    inicio = 0
    max_iter = (len(texto) // max(tam - overlap, 1)) + 10

    for _ in range(max_iter):
        if inicio >= len(texto):
            break
        fin = min(inicio + tam, len(texto))
        if fin < len(texto):
            mejor_corte = -1
            for sep in [". ", "\n\n", "\n", " "]:
                pos = texto.rfind(sep, inicio + (tam // 2), fin)
                if pos > inicio:
                    mejor_corte = pos + len(sep)
                    break
            if mejor_corte > inicio:
                fin = mejor_corte
        fragmento = texto[inicio:fin].strip()
        if fragmento:
            fragmentos.append(fragmento)
        nuevo_inicio = fin - overlap
        if nuevo_inicio <= inicio:
            nuevo_inicio = inicio + max(tam // 2, 1)
        inicio = nuevo_inicio

    return fragmentos


# =============================================
#  3. BASE VECTORIAL (ChromaDB)
# =============================================

def crear_embeddings_model():
    """Carga el modelo de embeddings."""
    print(f"📦 Cargando modelo de embeddings ({EMBEDDING_MODEL})...")
    modelo = SentenceTransformer(EMBEDDING_MODEL)
    print("✅ Modelo de embeddings listo")
    return modelo


def crear_base_vectorial(chunks: list[dict], emb_model: SentenceTransformer) -> chromadb.Collection:
    """Crea la base vectorial desde cero."""
    if os.path.exists(CARPETA_DB):
        shutil.rmtree(CARPETA_DB)

    client = chromadb.PersistentClient(path=CARPETA_DB)
    coleccion = client.get_or_create_collection(
        name="documentos_juridicos",
        metadata={"hnsw:space": "cosine"},
    )

    BATCH = 32
    textos = [c["texto"] for c in chunks]
    print(f"🔨 Generando embeddings ({len(textos)} fragmentos)...")

    for i in range(0, len(textos), BATCH):
        lote_textos = textos[i:i + BATCH]
        lote_chunks = chunks[i:i + BATCH]

        embeddings = emb_model.encode(lote_textos).tolist()

        coleccion.add(
            ids=[f"chunk_{i+j}" for j in range(len(lote_textos))],
            embeddings=embeddings,
            documents=lote_textos,
            metadatas=[{
                "fuente": c["fuente"],
                "pagina": c["pagina"],
                "contexto": c.get("contexto", ""),
                "articulo": c.get("articulo", ""),
            } for c in lote_chunks],
        )
        print(f"   → {min(i + BATCH, len(textos))}/{len(textos)} procesados")

    print(f"✅ Base vectorial creada con {coleccion.count()} fragmentos")
    return coleccion


def cargar_base_vectorial() -> chromadb.Collection | None:
    """Carga base vectorial existente."""
    if not os.path.exists(CARPETA_DB):
        return None
    client = chromadb.PersistentClient(path=CARPETA_DB)
    try:
        coleccion = client.get_collection("documentos_juridicos")
        print(f"📂 Base vectorial cargada — {coleccion.count()} fragmentos")
        return coleccion
    except Exception:
        return None


# =============================================
#  4. BÚSQUEDA HÍBRIDA (semántica + keywords)
# =============================================

def extraer_keywords_legales(pregunta: str) -> dict:
    """Extrae keywords legales de la pregunta para búsqueda por palabras clave.
    
    Retorna dict con:
      - 'articulos': lista de números de artículo mencionados
      - 'terminos': términos legales clave para buscar en texto
    """
    resultado = {"articulos": [], "terminos": []}

    # Detectar números de artículo: "artículo 86", "art. 86", "art 86"
    arts = re.findall(
        r'(?:art[ií]culo|art\.?)\s*(\d+[A-Za-z]?)',
        pregunta, re.IGNORECASE
    )
    resultado["articulos"] = [a.strip() for a in arts]

    # Detectar términos legales clave para búsqueda por texto
    terminos_legales = [
        "tutela", "habeas corpus", "habeas data", "acción popular",
        "acción de cumplimiento", "acción de grupo", "derecho de petición",
        "debido proceso", "libertad", "igualdad", "dignidad",
        "estado de excepción", "referendo", "plebiscito",
        "impedimento", "recusación", "nulidad",
    ]
    pregunta_lower = pregunta.lower()
    for termino in terminos_legales:
        if termino in pregunta_lower:
            resultado["terminos"].append(termino)

    return resultado


def buscar_por_keywords(
    coleccion: chromadb.Collection,
    keywords: dict,
    max_results: int = 5,
) -> list[dict]:
    """Busca fragmentos por palabras clave (artículos y términos legales).
    
    Esta búsqueda complementa la semántica:
    - Si preguntas "artículo 86", busca fragmentos que CONTENGAN "86" en metadata
    - Si preguntas "tutela", busca fragmentos que contengan la palabra "tutela"
    """
    resultados_keyword = []

    # 1. Buscar por número de artículo (metadata exacta)
    for num_art in keywords["articulos"]:
        try:
            res = coleccion.get(
                where={"articulo": num_art},
                include=["documents", "metadatas"],
            )
            for i, doc in enumerate(res["documents"]):
                resultados_keyword.append({
                    "id": res["ids"][i],
                    "texto": doc,
                    "fuente": res["metadatas"][i]["fuente"],
                    "pagina": res["metadatas"][i]["pagina"],
                    "contexto": res["metadatas"][i].get("contexto", ""),
                    "match_tipo": f"artículo {num_art}",
                    "distancia": 0.0,  # Match exacto = máxima relevancia
                })
        except Exception:
            pass

    # 2. Buscar por número de artículo en el TEXTO del documento
    #    (para casos donde el artículo no se detectó en metadata)
    for num_art in keywords["articulos"]:
        variantes = [
            f"ARTÍCULO {num_art}",
            f"ARTICULO {num_art}",
            f"Artículo {num_art}",
            f"Articulo {num_art}",
        ]
        for variante in variantes:
            try:
                res = coleccion.get(
                    where_document={"$contains": variante},
                    include=["documents", "metadatas"],
                    limit=max_results,
                )
                for i, doc in enumerate(res["documents"]):
                    # Evitar duplicados
                    if res["ids"][i] not in [r["id"] for r in resultados_keyword]:
                        resultados_keyword.append({
                            "id": res["ids"][i],
                            "texto": doc,
                            "fuente": res["metadatas"][i]["fuente"],
                            "pagina": res["metadatas"][i]["pagina"],
                            "contexto": res["metadatas"][i].get("contexto", ""),
                            "match_tipo": f"texto contiene '{variante}'",
                            "distancia": 0.05,  # Casi exacto
                        })
            except Exception:
                pass

    # 3. Buscar por términos legales en el texto
    for termino in keywords["terminos"]:
        try:
            res = coleccion.get(
                where_document={"$contains": termino},
                include=["documents", "metadatas"],
                limit=max_results,
            )
            for i, doc in enumerate(res["documents"]):
                if res["ids"][i] not in [r["id"] for r in resultados_keyword]:
                    resultados_keyword.append({
                        "id": res["ids"][i],
                        "texto": doc,
                        "fuente": res["metadatas"][i]["fuente"],
                        "pagina": res["metadatas"][i]["pagina"],
                        "contexto": res["metadatas"][i].get("contexto", ""),
                        "match_tipo": f"contiene '{termino}'",
                        "distancia": 0.1,
                    })
        except Exception:
            pass

    return resultados_keyword[:max_results]


def buscar_semantico(
    pregunta: str,
    coleccion: chromadb.Collection,
    emb_model: SentenceTransformer,
) -> list[dict]:
    """Búsqueda semántica estándar por embeddings."""
    embedding = emb_model.encode([pregunta]).tolist()

    resultados = coleccion.query(
        query_embeddings=embedding,
        n_results=TOP_K,
        include=["documents", "metadatas", "distances"],
    )

    items = []
    for i, doc in enumerate(resultados["documents"][0]):
        meta = resultados["metadatas"][0][i]
        distancia = resultados["distances"][0][i]

        if distancia > (1 - SIMILITUD_MINIMA):
            continue

        items.append({
            "id": resultados["ids"][0][i],
            "texto": doc,
            "fuente": meta["fuente"],
            "pagina": meta["pagina"],
            "contexto": meta.get("contexto", ""),
            "match_tipo": "semántico",
            "distancia": round(distancia, 4),
        })

    return items


def buscar_hibrido(
    pregunta: str,
    coleccion: chromadb.Collection,
    emb_model: SentenceTransformer,
) -> tuple[str, list[dict]]:
    """Búsqueda híbrida: keywords primero, luego semántica, sin duplicados."""

    # 1. Extraer keywords de la pregunta
    keywords = extraer_keywords_legales(pregunta)

    # 2. Búsqueda por keywords
    resultados_kw = buscar_por_keywords(coleccion, keywords)

    # 3. Búsqueda semántica
    resultados_sem = buscar_semantico(pregunta, coleccion, emb_model)

    # 4. Combinar: keywords primero (más precisos), luego semánticos
    ids_vistos = set()
    combinados = []

    # Primero los de keyword (match exacto)
    for r in resultados_kw:
        if r["id"] not in ids_vistos:
            ids_vistos.add(r["id"])
            combinados.append(r)

    # Luego los semánticos que no sean duplicados
    for r in resultados_sem:
        if r["id"] not in ids_vistos:
            ids_vistos.add(r["id"])
            combinados.append(r)

    # Limitar a TOP_K total
    combinados = combinados[:TOP_K]

    # Armar contexto
    contexto_partes = []
    fuentes = []
    for i, r in enumerate(combinados):
        etiqueta = f"[Fragmento {i+1} — {r['fuente']}, pág. {r['pagina']} | match: {r['match_tipo']}]"
        contexto_partes.append(f"{etiqueta}\n{r['texto']}")
        fuentes.append({
            "fuente": r["fuente"],
            "pagina": r["pagina"],
            "distancia": r["distancia"],
            "contexto": r.get("contexto", ""),
            "match_tipo": r["match_tipo"],
        })

    contexto = "\n\n---\n\n".join(contexto_partes)

    if keywords["articulos"] or keywords["terminos"]:
        kw_info = []
        if keywords["articulos"]:
            kw_info.append(f"artículos: {keywords['articulos']}")
        if keywords["terminos"]:
            kw_info.append(f"términos: {keywords['terminos']}")
        print(f"   🔑 Keywords detectados: {', '.join(kw_info)}")
        print(f"   → {len(resultados_kw)} por keyword + {len(resultados_sem)} semánticos → {len(combinados)} total")
    else:
        print(f"   → {len(combinados)} fragmentos por búsqueda semántica")

    return contexto, fuentes


# =============================================
#  5. CONSULTA AL LLM
# =============================================

def consultar_llm(pregunta: str, contexto: str) -> str:
    """Envía pregunta + contexto al modelo local via Ollama."""
    mensaje = f"""Contexto de los documentos:

{contexto}

---

Pregunta: {pregunta}

Respuesta:"""

    respuesta = ollama.chat(
        model=MODELO,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": mensaje},
        ],
        options={
            "temperature": 0.1,
            "num_ctx": 4096,
        },
    )
    return respuesta["message"]["content"]


def consultar_llm_directo(pregunta: str) -> str:
    """Consulta al LLM sin contexto RAG."""
    respuesta = ollama.chat(
        model=MODELO,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT_DIRECTO},
            {"role": "user", "content": pregunta},
        ],
        options={
            "temperature": 0.3,
            "num_ctx": 4096,
        },
    )
    return respuesta["message"]["content"]


# =============================================
#  6. INTERFAZ
# =============================================

def verificar_ollama():
    """Verifica Ollama y modelo."""
    try:
        modelos = ollama.list()
        nombres = [m.model for m in modelos.models]
        if not any(MODELO in n for n in nombres):
            print(f"❌ Modelo '{MODELO}' no encontrado. Disponibles: {nombres}")
            print(f"   Ejecuta: ollama pull {MODELO}")
            sys.exit(1)
        print(f"✅ Ollama activo — {MODELO} disponible")
    except Exception as e:
        print(f"❌ No se pudo conectar a Ollama: {e}")
        print("   Abre la app de Ollama o ejecuta 'ollama serve'")
        sys.exit(1)


def mostrar_fuentes(fuentes: list[dict]):
    """Muestra las fuentes consultadas."""
    if not fuentes:
        return
    vistos = set()
    print("\n📚 Fuentes consultadas:")
    for f in fuentes:
        clave = f"{f['fuente']}-{f['pagina']}-{f['match_tipo']}"
        if clave not in vistos:
            vistos.add(clave)
            ctx = f" [{f['contexto']}]" if f.get("contexto") else ""
            if f["match_tipo"] == "semántico":
                sim = f" (similitud: {1 - f['distancia']:.1%})"
            else:
                sim = f" ★ match por {f['match_tipo']}"
            print(f"  📄 {f['fuente']} — pág. {f['pagina']}{sim}{ctx}")


def imprimir_ayuda():
    print("""
╔══════════════════════════════════════════════════════════════╗
║  COMANDOS                                                    ║
╠══════════════════════════════════════════════════════════════╣
║  salir       → Terminar                                      ║
║  reindexar   → Recargar todos los documentos                 ║
║  status      → Ver estado de la base                         ║
║  directo: X  → Preguntar sin RAG (conocimiento general)      ║
║  buscar: X   → Ver qué fragmentos encuentra (sin LLM)        ║
║  ayuda       → Mostrar esta ayuda                            ║
╚══════════════════════════════════════════════════════════════╝

💡 TIPS:
  • "¿Qué dice el artículo 86?" → búsqueda híbrida (keyword + semántica)
  • "¿Cuáles son los derechos fundamentales?" → búsqueda semántica
  • "directo: ¿cuántos artículos tiene la Constitución?" → sin RAG
  • "buscar: tutela" → ver fragmentos sin consultar el LLM (debug)
""")


def main():
    print("\n" + "=" * 60)
    print("⚖️   AGENTE JURÍDICO LOCAL — ANDJE  v4")
    print(f"    Modelo: {MODELO}")
    print(f"    Embeddings: {EMBEDDING_MODEL}")
    print(f"    Búsqueda: HÍBRIDA (semántica + keywords)")
    print("=" * 60 + "\n")

    verificar_ollama()
    emb_model = crear_embeddings_model()

    coleccion = cargar_base_vectorial()

    if coleccion is None:
        paginas = extraer_pdfs(CARPETA_DOCS)
        if paginas:
            chunks = hacer_chunks(paginas)
            coleccion = crear_base_vectorial(chunks, emb_model)
        else:
            print(f"\n⚠️  No hay PDFs en '{CARPETA_DOCS}'.")
            print("   Coloca documentos ahí y escribe 'reindexar'.\n")
            if not os.path.exists(CARPETA_DOCS):
                os.makedirs(CARPETA_DOCS)

    imprimir_ayuda()
    print("✅ Agente listo. Escribe tu pregunta.\n")

    while True:
        try:
            pregunta = input("❓ Tu pregunta: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n👋 ¡Hasta luego!")
            break

        if not pregunta:
            continue

        cmd = pregunta.lower()

        if cmd == "salir":
            print("\n👋 ¡Hasta luego!")
            break

        elif cmd == "reindexar":
            print("\n🔄 Reindexando...")
            paginas = extraer_pdfs(CARPETA_DOCS)
            if paginas:
                chunks = hacer_chunks(paginas)
                coleccion = crear_base_vectorial(chunks, emb_model)
                print("✅ Listo.\n")
            else:
                print(f"⚠️  No hay PDFs en '{CARPETA_DOCS}'.\n")
            continue

        elif cmd == "status":
            conteo = coleccion.count() if coleccion else 0
            pdfs = [f for f in os.listdir(CARPETA_DOCS) if f.lower().endswith(".pdf")] if os.path.exists(CARPETA_DOCS) else []
            print(f"\n📊 Estado:")
            print(f"   Modelo: {MODELO}")
            print(f"   Fragmentos en DB: {conteo}")
            print(f"   PDFs en carpeta: {len(pdfs)}")
            for p in sorted(pdfs):
                print(f"     → {p}")
            print()
            continue

        elif cmd == "ayuda":
            imprimir_ayuda()
            continue

        # --- Modo directo (sin RAG) ---
        elif cmd.startswith("directo:"):
            pregunta_directa = pregunta[8:].strip()
            if not pregunta_directa:
                print("⚠️  Escribe la pregunta después de 'directo:'\n")
                continue
            print("\n🧠 Consultando Qwen 14B (conocimiento general)...\n")
            inicio = time.time()
            try:
                respuesta = consultar_llm_directo(pregunta_directa)
                print(f"⚖️  Respuesta:\n{respuesta}")
                print(f"\n⏱️  Tiempo: {time.time() - inicio:.1f}s")
            except Exception as e:
                print(f"❌ Error: {e}")
            print("\n" + "-" * 60 + "\n")
            continue

        # --- Modo buscar (debug — sin LLM) ---
        elif cmd.startswith("buscar:"):
            termino = pregunta[7:].strip()
            if not termino:
                print("⚠️  Escribe qué buscar después de 'buscar:'\n")
                continue
            if coleccion is None or coleccion.count() == 0:
                print("⚠️  No hay documentos indexados.\n")
                continue

            print(f"\n🔍 Buscando '{termino}' (sin consultar LLM)...\n")
            contexto, fuentes = buscar_hibrido(termino, coleccion, emb_model)

            if not fuentes:
                print("   No se encontraron fragmentos relevantes.\n")
            else:
                print(f"\n📄 Fragmentos encontrados:\n")
                for i, f in enumerate(fuentes):
                    print(f"--- Fragmento {i+1} [{f['match_tipo']}] pág. {f['pagina']} ---")
                # Mostrar los textos también
                for i, parte in enumerate(contexto.split("\n\n---\n\n")):
                    print(f"\n{'='*40} Fragmento {i+1} {'='*40}")
                    # Mostrar solo primeras 300 chars de cada fragmento
                    texto_preview = parte[:300]
                    if len(parte) > 300:
                        texto_preview += "..."
                    print(texto_preview)
                print()

            print("-" * 60 + "\n")
            continue

        # --- Consulta RAG híbrida ---
        if coleccion is None or coleccion.count() == 0:
            print("⚠️  No hay documentos indexados. Coloca PDFs y escribe 'reindexar'.\n")
            continue

        print("\n🔍 Buscando en documentos (híbrido)...")
        inicio = time.time()

        try:
            contexto, fuentes = buscar_hibrido(pregunta, coleccion, emb_model)

            if not fuentes:
                print("⚠️  No se encontraron fragmentos relevantes.")
                print("   Intenta reformular o usa 'directo: tu pregunta'.\n")
                continue

            t_busqueda = time.time() - inicio
            print(f"   ⏱️  Búsqueda: {t_busqueda:.1f}s")
            print(f"🤔 Consultando Qwen 14B...\n")

            respuesta = consultar_llm(pregunta, contexto)
            elapsed = time.time() - inicio

            print(f"⚖️  Respuesta:\n{respuesta}")
            mostrar_fuentes(fuentes)
            print(f"\n⏱️  Tiempo total: {elapsed:.1f}s")

        except Exception as e:
            print(f"❌ Error: {e}")
            print("   Verifica que Ollama esté corriendo.")

        print("\n" + "-" * 60 + "\n")


if __name__ == "__main__":
    main()
