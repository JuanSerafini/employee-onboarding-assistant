"""Benchmark: cada caso por cada modelo (dueño: D)."""

import json
import argparse
import time

from config import MODELS, TEMPERATURE, DATA_DIR
from gemini_client import llamar_llm
from report import guardar_csv, generar_informe


def ejecutar_benchmark(piloto: bool = False) -> list[dict]:

    ruta = DATA_DIR / "preguntas_benchmark.json"

    with open(ruta, encoding="utf-8") as archivo:
        preguntas = json.load(archivo)

    print(f"Preguntas cargadas: {len(preguntas)}")
    print(f"Modelos disponibles: {MODELS}")
    print(f"Temperatura: {TEMPERATURE}")

    if piloto:
        preguntas = preguntas[:2]

    print(f"Total de pruebas: {len(preguntas) * len(MODELS)}")

    resultados = []

    for pregunta in preguntas:
        for modelo in MODELS:

            print(f"\nEvaluando {pregunta['id']} con {modelo}")

            try:
                texto, metricas = llamar_llm(
                    pregunta["prompt"],
                    model=modelo,
                    temperature=TEMPERATURE
                )

                resultado = {
                    "id": pregunta["id"],
                    "modelo": modelo,
                    "respuesta": texto,
                    "elapsed_ms": metricas["elapsed_ms"],
                    "prompt_tokens": metricas["prompt_tokens"],
                    "output_tokens": metricas["output_tokens"],
                    "total_tokens": metricas["total_tokens"],
                    "error": None
                }

                print(f"Respuesta: {texto}")
                print(f"Métricas: {metricas}")

            except Exception as e:

                resultado = {
                    "id": pregunta["id"],
                    "modelo": modelo,
                    "respuesta": None,
                    "elapsed_ms": None,
                    "prompt_tokens": None,
                    "output_tokens": None,
                    "total_tokens": None,
                    "error": str(e)
                }

                print(f"Error: {e}")

            resultados.append(resultado)
            guardar_csv(resultados)
            time.sleep(13)

    print(f"\nPruebas realizadas: {len(resultados)}")

    guardar_csv(resultados)
    generar_informe()

    return resultados


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    grupo = parser.add_mutually_exclusive_group(required=True)

    grupo.add_argument("--piloto", action="store_true")
    grupo.add_argument("--completo", action="store_true")

    args = parser.parse_args()

    ejecutar_benchmark(piloto=args.piloto)