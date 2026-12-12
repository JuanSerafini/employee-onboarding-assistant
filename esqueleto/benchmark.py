"""Benchmark: cada caso por cada modelo (dueño: D)."""

"""Benchmark: cada caso por cada modelo (dueño: D)."""

import json
from pathlib import Path
from config import MODELS, TEMPERATURE


def ejecutar_benchmark() -> list[dict]:

    ruta = Path(__file__).resolve().parent.parent / "data" / "preguntas_benchmark.json"

    with open(ruta, encoding="utf-8") as archivo:
        preguntas = json.load(archivo)

    print(f"Preguntas cargadas: {len(preguntas)}")
    print(f"Modelos disponibles: {MODELS}")
    print(f"Temperatura: {TEMPERATURE}")
    print(f"Total de pruebas: {len(preguntas) * len(MODELS)}")

    for pregunta in preguntas:
        for modelo in MODELS:
            print(f"Evaluando {pregunta['id']} con {modelo}")

    return []


if __name__ == "__main__":
    ejecutar_benchmark()
