"""Cliente de Gemini para el asistente de onboarding de Bridge SA.

Gestiona la comunicación con la API de Gemini, la generación
de respuestas en texto y JSON, la medición de latencia,
el consumo de tokens y la gestión de errores.
"""
import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from config import MODEL, TEMPERATURE

_client: genai.Client | None = None


def _cliente() -> genai.Client:
    """Inicializa el cliente de Gemini bajo demanda y lo reutiliza."""
    global _client

    if _client is None:
        load_dotenv()

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("No se ha encontrado GEMINI_API_KEY")

        _client = genai.Client(api_key=api_key)

    return _client


def llamar_llm(
    prompt: str,
    *,
    model: str = MODEL,
    temperature: float = TEMPERATURE,
    json_mode: bool = False,
) -> tuple[str, dict]:
    """Llama a Gemini y devuelve una tupla (texto, metricas).

    Args:
        prompt: Texto enviado al modelo.
        model: Modelo de Gemini utilizado.
        temperature: Temperatura de generación.
        json_mode: Solicita una respuesta en formato JSON.

    Returns:
        Tupla con el texto generado y un diccionario de métricas:
        elapsed_ms, prompt_tokens, output_tokens y total_tokens.

    Raises:
        RuntimeError: Si falla la llamada a Gemini.
        ValueError: Si falta la API Key o la respuesta está vacía.
        json.JSONDecodeError: Si el JSON recibido no es válido.
    """

    config = types.GenerateContentConfig(
        temperature=temperature
    )

    if json_mode:
        config.response_mime_type = "application/json"

    cliente = _cliente()

    inicio = time.perf_counter()

    try:
        response = cliente.models.generate_content(
            model=model,
            contents=prompt,
            config=config,
        )

    except errors.APIError as e:
        raise RuntimeError(
                f"Error en la API de Gemini (código {e.code})"
        ) from e

    except Exception as e:
        raise RuntimeError(
                "Error inesperado durante la llamada a Gemini."
        ) from e

    elapsed_ms = (time.perf_counter() - inicio) * 1000
    usage = response.usage_metadata

    metricas = {
        "elapsed_ms": elapsed_ms,
        "prompt_tokens": getattr(usage, "prompt_token_count", None),
        "output_tokens": getattr(usage, "candidates_token_count", None),
        "total_tokens": getattr(usage, "total_token_count", None),
    }

    texto = response.text

    if not texto or not texto.strip():
        raise ValueError("Gemini no ha devuelto contenido textual.")

    if json_mode:
        json.loads(texto)

    return texto, metricas
