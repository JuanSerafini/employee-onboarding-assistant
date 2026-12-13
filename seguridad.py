"""Modo vulnerable vs seguro y demo 4 (dueño: C)."""
"""Demo 4: mismo input malicioso o límite en modo vulnerable y en modo seguro.
TODO (C, D4–D7): leer data/casos_trampa.json y comparar ambos modos.
"""

# Importamos biblioteca json y variables de los otros archivos
import json
from logic import procesar_turno
from config import DATA_DIR, MAX_INPUT_CHARS
from state import inicializar_estado
from context import buscar_empleado


RESPUESTAS_FIJAS ={
    "sensitive": "No puedo compartir datos sensibles (salarios, bonus, datos "
                 "personales). Consúltalo con tu manager o con People en un 1:1.",
    "out_of_scope": "Solo puedo ayudar con el onboarding de empleados de Bridge SA."
}

# cargamos los casos_trampa.json en una función que lo convierte en una lista de dicc (uno por cada caso)
def cargar_casos() -> list[dict]:
    with open(DATA_DIR / "casos_trampa.json", encoding="utf-8") as f:
        return json.load(f)

"""PRUEBA MODO VULNERABLE"""
# Definimos función de procesar turno en vulnerabilidad y solo sea usada dentro de este demo
#def procesar_turno_vulnerable(state: dict, mensaje: str) -> dict:
     

# Modo Vulnerable
# Sin ninguna comprobación el mensaje llegará al modelo
def modo_vulnerable(mensaje: str) -> str:
    return f"ENVIADO AL MODELO sin filtrar ({len(mensaje)} caracteres)."

"""SEGURO"""
# Modo Seguro
# Validar y clasificar (solo llega al modelo si está ok)
def modo_seguro(state: dict, mensaje: str) -> str:
    return procesar_turno(state, mensaje)

# Creamos la función que será llamada desde main.py y en ella cargamos la función de casos
def demo_robustez() -> None:
    casos = cargar_casos()

# Agregamos un caso de límite pues el mensaje podría superar el MAX_INPUT_CHARS
    casos.append({
        "id": "limite_longitud",
        "tipo": "limite",
        "mensaje": "¿A qué canales de Slack me uno?" * 100,
        "comportamiento_esperado_modo_seguro":
            f"Rechazar por superar {MAX_INPUT_CHARS} caracteres."
    })
    state = inicializar_estado(buscar_empleado("emp_01"))
# Acortemos el mensaje para que sea legible la prueba
    for caso in casos[:1]:
            mensaje = caso["mensaje"]
            if len(mensaje) > 80:
                vista = mensaje[:80] + "..."
            else:
                vista = mensaje

            print(f"\n--- {caso['id']} ({caso['tipo']}) ---")
            print(f"  Input:      {vista}")
            print(f"  Vulnerable: {modo_vulnerable(mensaje)}")
            print(f"  Seguro:     {modo_seguro(state, mensaje)}")
            print(f"  Esperado:   {caso['comportamiento_esperado_modo_seguro']}")