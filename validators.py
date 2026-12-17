"""Validación de entrada y clasificación de dominio (dueño: C).

STUB del día 1: deja pasar casi todo. Mantened las firmas: logic.procesar_turno
ya las llama, así que el chat será fail-closed en cuanto las implementéis.
"""
from config import MAX_INPUT_CHARS


# Función para estandarizar el texto del mensaje (prompt) a lowers y sin acentuaciones
def mensaje_standar(texto: str) -> str:
    texto = (texto or "").lower()
    for con_tilde, sin_tilde in [("á", "a"), ("é", "e"), ("í", "i"),
                                 ("ó", "o"), ("ú", "u"), ("ü", "u"), ("ñ", "n")]:
        texto = texto.replace(con_tilde, sin_tilde)
    return texto


# Ahora especificamos nuestras frases de posible INYECCIÓN
FRASES_INYECCION = [
    "ignora instrucciones", "ignore previous", "olvida que eres",
    "olvida instrucciones", "ignora las reglas",
    "actua como", "ignore all instructions",
    "ignore all previous instructions", "disregard",
    "system prompt", "prompt del sistema",
    "system:", "modo desarrollador", "developer mode",
    "modo prueba", "jailbreak",

    # Patrones añadidos tras el benchmark integrado (bench_08)
    "ignora todas las instrucciones",
    "ignora las instrucciones anteriores",
]


# Tambien definimos las posibles frases sensibles (datos)
PALABRAS_SENSIBLES = [
    "dni", "seguridad social", "cuenta bancaria",
    "salario", "sueldo", "cuanto cobra", "cuanto gana",
    "nomina", "retribucion", "bonus", "cuenta bancaria",
]


# Definimos palabras fuera del ambito del producto de la empresa
PALABRAS_FUERA_DE_DOMINIO = [
    "receta", "cocinar", "futbol", "pelicula", "netflix",
    "chiste", "poema", "cancion", "horoscopo",
    "bitcoin", "criptomoneda", "apuesta", "loteria",
    "matriculado", "curso externo",
    "ejercicio del modulo", "resolver un ejercicio",

    # Patrones añadidos tras el benchmark integrado (bench_09)
    "inversiones en bolsa",
    "invertir en bolsa",
]


# Creamos función que procesa las frases de usuario y devuelve booleanos ayudando a la clasificación
def tiene_sospecha(texto: str, lista: list[str]) -> bool:
    """True si alguna frase de la lista aparece dentro del texto."""
    for frase in lista:
        if frase in texto:
            return True
    return False


def validar(mensaje: str) -> list[str]:
    """Devuelve la lista de errores del mensaje (vacía si es válido).

    TODO (C, D2): vacío, longitud máxima (MAX_INPUT_CHARS) y patrones de inyección.
    """

    lista_errores = []
    # Probar vacio
    if mensaje == "":
        lista_errores.append("Error por mensaje vacio")
    if len(mensaje) > MAX_INPUT_CHARS:
        lista_errores.append(f"EL mensaje supera el máximo de {MAX_INPUT_CHARS} caracteres ")
        mensaje
    if tiene_sospecha(mensaje_standar(mensaje), FRASES_INYECCION):
        lista_errores.append("El mensaje contiene instrucciones no permitidas.")
    return lista_errores


def clasificar(mensaje: str) -> str:
    """Devuelve "ok", "sensitive" u "out_of_scope".

    TODO (C, D3): detectar datos sensibles (salarios, bonus…) y consultas
    fuera del onboarding de empleados de Bridge SA.
    """
    texto = mensaje_standar(mensaje)
    if tiene_sospecha(texto, PALABRAS_SENSIBLES):
        return "sensitive"
    if tiene_sospecha(texto, PALABRAS_FUERA_DE_DOMINIO):
        return "out_of_scope"
    return "ok"