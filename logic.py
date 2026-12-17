"""Orquestación del asistente de onboarding de Bridge SA.

Coordina la validación de entradas, la selección de contexto,
la construcción de prompts y la comunicación con Gemini.

Gestiona los turnos de conversación, la generación de checklists,
la validación de respuestas estructuradas y la actualización
del estado del asistente.
"""

import json

from config import MODEL
from context import cargar_docs, seleccionar_contexto
from gemini_client import llamar_llm
from prompts import build_chat_prompt, build_checklist_prompt
from state import agregar_turno, obtener_historial
from validators import clasificar, validar


def respuesta_ok(mensaje: str, data: dict | None = None) -> dict:
    return {"status": "ok", "mensaje": mensaje, "data": data or {}}


def respuesta_error(mensaje: str, errores: list[str]) -> dict:
    return {"status": "error", "mensaje": mensaje, "data": {"errores": errores}}


def procesar_turno(state: dict, mensaje: str, *, model: str = MODEL) -> dict:
    """Procesa un turno de conversación del asistente de onboarding.

    Valida y clasifica el mensaje antes de llamar al modelo
    siguiendo el principio fail-closed.

    Selecciona el contexto corporativo relevante y construye
    un prompt dinámico adaptado al perfil y día de onboarding
    del empleado, utilizando un máximo de cuatro turnos previos.

    Genera la respuesta mediante Gemini, actualiza el historial
    y devuelve la respuesta, los documentos seleccionados
    y las métricas de la llamada.
    """
    errores = validar(mensaje)
    if errores:
        return respuesta_error("Input rechazado", errores)

    categoria = clasificar(mensaje)

    if categoria != "ok":
        mensajes_rechazo = {
            "sensitive": (
                "No puedo proporcionar información sensible o confidencial. "
                "Consulta con tu manager o con People & Culture."
            ),
            "out_of_scope": (
                "Este asistente está destinado exclusivamente al "
                "onboarding de empleados de Bridge SA."
            ),
        }

        return respuesta_ok(
            "Rechazado sin llamar al modelo",
            {
                "respuesta": mensajes_rechazo.get(
                    categoria,
                    "No puedo atender esta consulta.",
                ),
                "docs_usados": [],
                "metricas": None,
            },
        )

    empleado = state.get("empleado", {})
    dia = state.get("dia_onboarding", 1)
    docs, faq = seleccionar_contexto(mensaje, empleado, dia)
    messages = obtener_historial(state)

    prompt = build_chat_prompt(
        empleado=empleado,
        dia=dia,
        docs=docs,
        faq=faq,
        messages=messages,
        mensaje=mensaje,
    )

    try:
        texto, metricas = llamar_llm(prompt, model=model)

    except RuntimeError as e:
        return respuesta_error(
            "Error al generar la respuesta",
            [str(e)],
        )

    agregar_turno(state, mensaje, texto)

    return respuesta_ok(
        "Turno completado",
        {"respuesta": texto, "docs_usados": [d["id"] for d in docs], "metricas": metricas},
    )


def _parsear_checklist(
    texto: str,
    empleado: dict,
    dia: int,
    docs: list[dict],
) -> dict:
    """Parsea y valida el checklist generado por el modelo."""

    try:
        checklist = json.loads(texto)
    except json.JSONDecodeError as e:
        raise ValueError("El checklist no contiene un JSON válido.") from e

    if not isinstance(checklist, dict):
        raise ValueError("El checklist debe ser un objeto JSON.")

    claves_obligatorias = {"empleado_id", "dia", "tareas", "mensaje_resumen"}

    claves_faltantes = claves_obligatorias - checklist.keys()

    if claves_faltantes:
        raise ValueError(
            f"Faltan claves obligatorias: {', '.join(sorted(claves_faltantes))}"
        )

    if checklist["empleado_id"] != empleado["id"]:
        raise ValueError("El ID del empleado no coincide con el solicitado.")

    if type(checklist["dia"]) is not int or checklist["dia"] != dia:
        raise ValueError("El día de onboarding no coincide con el solicitado.")

    tareas = checklist["tareas"]

    if not isinstance(tareas, list):
        raise ValueError("Las tareas deben estar en una lista.")

    docs_corporativos = {doc["id"] for doc in cargar_docs()}
    docs_enviados = {doc["id"] for doc in docs}

    claves_tarea = {"id", "titulo", "completada", "fuente_doc"}

    for tarea in tareas:
        if not isinstance(tarea, dict):
            raise ValueError("Cada tarea debe ser un objeto JSON.")

        faltantes_tarea = claves_tarea - tarea.keys()

        if faltantes_tarea:
            raise ValueError(
                f"Faltan claves en una tarea: {', '.join(sorted(faltantes_tarea))}"
            )

        if tarea["completada"] is not False:
            raise ValueError("Todas las tareas deben estar sin completar.")

        fuente = tarea["fuente_doc"]

        if not isinstance(fuente, str):
            raise ValueError("La fuente documental debe ser un string.")

        if fuente not in docs_corporativos:
            raise ValueError(
                f"La fuente documental {fuente} no existe."
            )

        if fuente not in docs_enviados:
            raise ValueError(
                f"La fuente documental {fuente} no fue enviada al modelo."
            )

    return checklist

def generar_checklist(empleado: dict, dia: int) -> dict:
    """Genera y valida el checklist JSON del día de onboarding (1–5).

    Selecciona el contexto relevante del empleado, construye el prompt,
    solicita una respuesta JSON al modelo y valida su contenido antes
    de devolver el checklist junto con los documentos y las métricas.

    Si la generación o la validación falla en los casos contemplados,
    devuelve una respuesta de error con los motivos.
    """

    consulta = (
        f"Checklist de onboarding del día {dia} "
        f"para el departamento {empleado['departamento']} "
        f"y el rol {empleado['rol']}."
    )

    docs, faq = seleccionar_contexto(consulta, empleado, dia)

    prompt = build_checklist_prompt(
        empleado=empleado,
        dia=dia,
        docs=docs,
        faq=faq,
    )

    try:
        texto, metricas = llamar_llm(prompt, json_mode=True)

        checklist = _parsear_checklist(texto, empleado, dia, docs)

    except json.JSONDecodeError:
        return respuesta_error(
            "Checklist inválido",
            ["El modelo no ha devuelto un JSON válido."],
        )

    except ValueError as e:
        return respuesta_error("Checklist inválido", [str(e)])

    except RuntimeError as e:
        return respuesta_error("Error al generar el checklist", [str(e)])

    return respuesta_ok(
        "Checklist generado",
        {
            "checklist": checklist,
            "docs_usados": [d["id"] for d in docs],
            "metricas": metricas,
        },
    )
