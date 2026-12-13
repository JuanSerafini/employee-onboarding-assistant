"""Generación de informes del benchmark (dueño: D)."""

import csv
from statistics import mean
from config import OUTPUT_DIR


def guardar_csv(resultados: list[dict]):

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    ruta = OUTPUT_DIR / "benchmark.csv"

    columnas = [
        "id",
        "modelo",
        "respuesta",
        "elapsed_ms",
        "prompt_tokens",
        "output_tokens",
        "total_tokens",
        "error"
    ]

    with open(ruta, "w", encoding="utf-8-sig", newline="") as archivo:

        escritor = csv.DictWriter(
            archivo,
            fieldnames=columnas,
            delimiter=";"
        )

        escritor.writeheader()
        escritor.writerows(resultados)

    print(f"Resultados guardados en: {ruta}")

    return ruta


def generar_informe():

    ruta_csv = OUTPUT_DIR / "benchmark.csv"
    ruta_informe = OUTPUT_DIR / "informe_benchmark.md"

    with open(ruta_csv, encoding="utf-8-sig", newline="") as archivo:

        lector = csv.DictReader(archivo, delimiter=";")
        resultados = list(lector)

    modelos = sorted({fila["modelo"] for fila in resultados})

    lineas = [
        "# Informe del benchmark",
        "",
        f"Total de pruebas: {len(resultados)}",
        "",
        "| Modelo | Pruebas | Errores | Latencia media (ms) | Tokens medios |",
        "|---|---:|---:|---:|---:|"
    ]

    for modelo in modelos:

        pruebas = [
            fila for fila in resultados
            if fila["modelo"] == modelo
        ]

        correctas = [
            fila for fila in pruebas
            if not fila["error"]
        ]

        errores = len(pruebas) - len(correctas)

        latencias = [
            float(fila["elapsed_ms"])
            for fila in correctas
            if fila["elapsed_ms"]
        ]

        tokens = [
            int(fila["total_tokens"])
            for fila in correctas
            if fila["total_tokens"]
        ]

        latencia_media = (
            f"{mean(latencias):.2f}" if latencias else "N/D"
        )

        tokens_medios = (
            f"{mean(tokens):.2f}" if tokens else "N/D"
        )

        lineas.append(
            f"| {modelo} | {len(pruebas)} | {errores} | "
            f"{latencia_media} | {tokens_medios} |"
        )

    lineas.extend([
        "",
        "## Evaluación cualitativa",
        "",
        "Pendiente de aplicar la rúbrica del benchmark."
    ])

    with open(ruta_informe, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(lineas))

    print(f"Informe generado en: {ruta_informe}")

    return ruta_informe


if __name__ == "__main__":
    generar_informe()