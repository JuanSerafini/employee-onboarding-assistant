"""Benchmark integrado: cada caso por cada modelo (dueño: D)."""

import json
import argparse
import time

from config import MODELS, TEMPERATURE, DATA_DIR
from context import buscar_empleado
from state import inicializar_estado
from logic import procesar_turno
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

            resultado = {
                "id": pregunta["id"],
                "empleado_id": pregunta["empleado_id"],
                "dia": pregunta["dia"],
                "mensaje": pregunta["mensaje"],
                "modelo": modelo,
                "estado": None,
                "respuesta": None,
                "docs_usados": [],
                "elapsed_ms": None,
                "prompt_tokens": None,
                "output_tokens": None,
                "total_tokens": None,
                "error": None
            }

            try:
                empleado = buscar_empleado(
                    pregunta["empleado_id"]
                )

                estado = inicializar_estado(
                    empleado,
                    pregunta["dia"]
                )

                turno = procesar_turno(
                    estado,
                    pregunta["mensaje"],
                    model=modelo
                )

                datos = turno.get("data") or {}
                metricas = datos.get("metricas") or {}

                resultado["respuesta"] = datos.get("respuesta")
                resultado["docs_usados"] = datos.get("docs_usados", [])

                if turno["mensaje"] == "Input rechazado":

                    resultado["estado"] = "bloqueado"
                    resultado["respuesta"] = "; ".join(
                        datos.get("errores", [])
                    )

                elif turno["mensaje"] == "Rechazado sin llamar al modelo":

                    resultado["estado"] = "bloqueado"

                elif turno["status"] == "error":

                    resultado["estado"] = "error"
                    resultado["error"] = "; ".join(
                        datos.get("errores", [])
                    ) or turno["mensaje"]

                else:

                    resultado["estado"] = "ok"
                    resultado["elapsed_ms"] = metricas.get("elapsed_ms")
                    resultado["prompt_tokens"] = metricas.get("prompt_tokens")
                    resultado["output_tokens"] = metricas.get("output_tokens")
                    resultado["total_tokens"] = metricas.get("total_tokens")

                print(f"Estado: {resultado['estado']}")
                print(f"Respuesta: {resultado['respuesta']}")
                print(f"Métricas: {metricas}")

                if resultado["error"]:
                    print(f"Error: {resultado['error']}")

            except Exception as e:

                resultado["estado"] = "error"
                resultado["error"] = str(e)

                print(f"Error: {e}")

            resultados.append(resultado)
            guardar_csv(resultados)

            if resultado["estado"] != "bloqueado":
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
