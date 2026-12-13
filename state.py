"""Estado de sesión: empleado, día de onboarding e historial (dueño: A).

Formato de mensaje (el mismo que ya usa logic.py): {"role": "user"|"assistant", "text": str}
4 turnos = 4 pares usuario/asistente = MAX_HISTORY (8) mensajes.
"""

from config import MAX_HISTORY

ROLES = ("user", "assistant")
MAX_MSG_CHARS = 500  # truncado de cada mensaje al meterlo en el prompt


def inicializar_estado(empleado: dict, dia_onboarding: int = 1) -> dict:
    return {
        "empleado": empleado,
        "dia_onboarding": _validar_dia(dia_onboarding),
        "messages": [],
    }


def _validar_dia(dia) -> int:
    try:
        dia = int(dia)
    except (TypeError, ValueError):
        raise ValueError(f"Día de onboarding inválido: {dia!r} (debe ser 1-5)")
    if not 1 <= dia <= 5:
        raise ValueError(f"Día de onboarding fuera de rango: {dia} (debe ser 1-5)")
    return dia


def cambiar_dia(state: dict, dia: int) -> dict:
    state["dia_onboarding"] = _validar_dia(dia)
    return state


def agregar_mensaje(state: dict, role: str, text: str) -> dict:
    if role not in ROLES:
        raise ValueError(f"role debe ser uno de {ROLES}, no {role!r}")
    state.setdefault("messages", []).append({"role": role, "text": text})
    return state


def agregar_turno(state: dict, mensaje_usuario: str, respuesta: str) -> dict:
    """Añade un par usuario/asistente y recorta lo almacenado a MAX_HISTORY."""
    agregar_mensaje(state, "user", mensaje_usuario)
    agregar_mensaje(state, "assistant", respuesta)
    state["messages"] = obtener_historial(state)
    return state


def obtener_historial(state: dict, max_mensajes: int = MAX_HISTORY) -> list[dict]:
    """Últimos max_mensajes mensajes, siempre empezando por un mensaje de usuario."""
    msgs = list(state.get("messages", []))[-max_mensajes:]
    while msgs and msgs[0].get("role") != "user":
        msgs.pop(0)
    return msgs


def formatear_historial(state: dict, max_chars: int = MAX_MSG_CHARS) -> str:
    """Texto listo para el bloque <historial> del prompt ('' si no hay historial)."""
    etiquetas = {"user": "Empleado", "assistant": "Asistente"}
    lineas = []
    for m in obtener_historial(state):
        texto = m.get("text", "")
        if len(texto) > max_chars:
            texto = texto[:max_chars].rstrip() + "…"
        lineas.append(f"{etiquetas.get(m.get('role'), m.get('role'))}: {texto}")
    return "\n".join(lineas)


def limpiar_historial(state: dict) -> dict:
    state["messages"] = []
    return state
