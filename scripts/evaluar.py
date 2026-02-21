"""
📊 Script de evaluación — Agente Jurídico

Evalúa la calidad del retrieval y las respuestas contra el dataset de preguntas.

Uso:
    python scripts/evaluar.py                    # Evalúa solo retrieval
    python scripts/evaluar.py --con-llm          # Evalúa retrieval + respuesta LLM
    python scripts/evaluar.py --pregunta CPC-001 # Evalúa una pregunta específica
"""

import json
import sys
import os
import time
import argparse

# Agregar src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Importar desde agente (funciones reutilizables)
# NOTA: Cuando se refactorice a módulos, importar desde módulos individuales
from agente import (
    crear_embeddings_model,
    cargar_base_vectorial,
    buscar_hibrido,
    consultar_llm,
)


def cargar_preguntas(ruta: str = None) -> list[dict]:
    """Carga el dataset de evaluación."""
    if ruta is None:
        ruta = os.path.join(os.path.dirname(__file__), '..', 'tests', 'preguntas_eval.json')
    with open(ruta, 'r', encoding='utf-8') as f:
        return json.load(f)


def evaluar_retrieval(pregunta: dict, contexto: str, fuentes: list[dict]) -> dict:
    """Evalúa si el retrieval encontró los fragmentos correctos."""
    esperado = pregunta["respuesta_esperada"]
    resultado = {
        "id": pregunta["id"],
        "pregunta": pregunta["pregunta"],
        "categoria": pregunta["categoria"],
        "retrieval_ok": True,
        "detalles": [],
    }

    # Verificar artículos esperados
    arts_esperados = esperado.get("articulos_esperados", [])
    if arts_esperados:
        contexto_lower = contexto.lower()
        for art in arts_esperados:
            encontrado = any(
                f"artículo {art}" in contexto_lower or
                f"articulo {art}" in contexto_lower
                for _ in [1]
            )
            if encontrado:
                resultado["detalles"].append(f"  ✅ Artículo {art} encontrado en contexto")
            else:
                resultado["detalles"].append(f"  ❌ Artículo {art} NO encontrado en contexto")
                resultado["retrieval_ok"] = False

    # Verificar páginas esperadas
    pags_esperadas = esperado.get("paginas_esperadas", [])
    if pags_esperadas:
        pags_encontradas = [f["pagina"] for f in fuentes]
        for pag in pags_esperadas:
            if pag in pags_encontradas:
                resultado["detalles"].append(f"  ✅ Página {pag} en fuentes")
            else:
                resultado["detalles"].append(f"  ❌ Página {pag} NO en fuentes (encontradas: {pags_encontradas})")
                resultado["retrieval_ok"] = False

    return resultado


def evaluar_respuesta(pregunta: dict, respuesta: str) -> dict:
    """Evalúa si la respuesta del LLM contiene lo esperado."""
    esperado = pregunta["respuesta_esperada"]
    resultado = {
        "respuesta_ok": True,
        "detalles": [],
    }

    respuesta_lower = respuesta.lower()

    # Verificar que mencione lo esperado
    for termino in esperado.get("debe_mencionar", []):
        if termino.lower() in respuesta_lower:
            resultado["detalles"].append(f"  ✅ Menciona '{termino}'")
        else:
            resultado["detalles"].append(f"  ❌ NO menciona '{termino}'")
            resultado["respuesta_ok"] = False

    # Verificar que NO mencione lo no deseado
    for termino in esperado.get("no_debe_mencionar", []):
        if termino.lower() in respuesta_lower:
            resultado["detalles"].append(f"  ⚠️  Menciona '{termino}' (no deseado)")
            resultado["respuesta_ok"] = False

    return resultado


def main():
    parser = argparse.ArgumentParser(description="Evaluar agente jurídico")
    parser.add_argument("--con-llm", action="store_true", help="Incluir evaluación de respuesta LLM")
    parser.add_argument("--pregunta", type=str, help="Evaluar solo una pregunta por ID")
    parser.add_argument("--dataset", type=str, help="Ruta al dataset de evaluación")
    args = parser.parse_args()

    print("\n📊 EVALUACIÓN DEL AGENTE JURÍDICO\n")

    # Cargar recursos
    preguntas = cargar_preguntas(args.dataset)
    emb_model = crear_embeddings_model()
    coleccion = cargar_base_vectorial()

    if coleccion is None:
        print("❌ No hay base vectorial. Ejecuta primero: python src/agente.py")
        sys.exit(1)

    # Filtrar si se pidió una pregunta específica
    if args.pregunta:
        preguntas = [p for p in preguntas if p["id"] == args.pregunta]
        if not preguntas:
            print(f"❌ Pregunta '{args.pregunta}' no encontrada en el dataset")
            sys.exit(1)

    # Evaluar
    resultados = []
    total_retrieval_ok = 0
    total_respuesta_ok = 0

    for pregunta in preguntas:
        print(f"\n{'='*60}")
        print(f"[{pregunta['id']}] {pregunta['pregunta']}")
        print(f"Categoría: {pregunta['categoria']}")
        print("-" * 60)

        # Retrieval
        inicio = time.time()
        contexto, fuentes = buscar_hibrido(pregunta["pregunta"], coleccion, emb_model)
        t_busqueda = time.time() - inicio

        eval_retrieval = evaluar_retrieval(pregunta, contexto, fuentes)
        for d in eval_retrieval["detalles"]:
            print(d)
        print(f"  ⏱️  Tiempo búsqueda: {t_busqueda:.2f}s")

        if eval_retrieval["retrieval_ok"]:
            total_retrieval_ok += 1
            print("  📋 Retrieval: ✅ PASS")
        else:
            print("  📋 Retrieval: ❌ FAIL")

        # Respuesta LLM (opcional)
        if args.con_llm and contexto:
            print("\n  🤔 Consultando LLM...")
            inicio = time.time()
            respuesta = consultar_llm(pregunta["pregunta"], contexto)
            t_llm = time.time() - inicio

            eval_resp = evaluar_respuesta(pregunta, respuesta)
            for d in eval_resp["detalles"]:
                print(d)
            print(f"  ⏱️  Tiempo LLM: {t_llm:.1f}s")

            if eval_resp["respuesta_ok"]:
                total_respuesta_ok += 1
                print("  📋 Respuesta: ✅ PASS")
            else:
                print("  📋 Respuesta: ❌ FAIL")

            eval_retrieval.update(eval_resp)
            eval_retrieval["respuesta"] = respuesta[:200] + "..."
            eval_retrieval["tiempo_llm"] = round(t_llm, 1)

        eval_retrieval["tiempo_busqueda"] = round(t_busqueda, 2)
        resultados.append(eval_retrieval)

    # Resumen
    total = len(preguntas)
    print(f"\n{'='*60}")
    print(f"📊 RESUMEN")
    print(f"{'='*60}")
    print(f"  Total preguntas: {total}")
    print(f"  Retrieval OK: {total_retrieval_ok}/{total} ({total_retrieval_ok/total*100:.0f}%)")
    if args.con_llm:
        print(f"  Respuesta OK: {total_respuesta_ok}/{total} ({total_respuesta_ok/total*100:.0f}%)")
    print()

    # Guardar resultados
    ruta_resultado = os.path.join(os.path.dirname(__file__), '..', 'tests', 'resultados_eval.json')
    with open(ruta_resultado, 'w', encoding='utf-8') as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    print(f"📁 Resultados guardados en: {ruta_resultado}")


if __name__ == "__main__":
    main()
