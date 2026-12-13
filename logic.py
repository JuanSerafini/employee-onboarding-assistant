"""Orquestación del asistente de onboarding de Bridge SA.

Coordina la validación de entradas, la selección de contexto,
la construcción de prompts y la comunicación con Gemini.

Gestiona los turnos de conversación y la actualización
del estado del asistente.

La generación del checklist permanece provisionalmente como stub.
"""

from context import seleccionar_contexto
from gemini_client import llamar_llm
from prompts import build_chat_prompt
from state import agregar_turno, obtener_historial
from validators import clasificar, validar


def respuesta_ok(mensaje: str, data: dict | None = None) -> dict:
    return {"status": "ok", "mensaje": mensaje, "data": data or {}}


def respuesta_error(mensaje: str, errores: list[str]) -> dict:
    return {"status": "error", "mensaje": mensaje, "data": {"errores": errores}}


def procesar_turno(state: dict, mensaje: str) -> dict:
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
        texto, metricas = llamar_llm(prompt)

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


def generar_checklist(empleado: dict, dia: int) -> dict:
    """Genera el checklist JSON del día de onboarding (1–5).

    TODO (B, D4): pedir el JSON al modelo (json_mode=True), parsearlo y validarlo.
    STUB: checklist fijo con el formato del enunciado.
    """
    checklist = {
        "empleado_id": empleado.get("id"),
        "dia": dia,
        "tareas": [
            {
                "id": "t01",
                "titulo": "[stub] Unirse a los canales obligatorios de Slack",
                "completada": False,
                "fuente_doc": "doc_it_02",
            }
        ],
        "mensaje_resumen": "[stub] Checklist de prueba",
    }
    return respuesta_ok(
        "Checklist generado (stub)",
        {"checklist": checklist, "docs_usados": ["doc_it_02"], "metricas": None},
    )
