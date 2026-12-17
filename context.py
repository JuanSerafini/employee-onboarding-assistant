"""Carga y selección de contexto (dueño: A).

Estrategia (ver README, sección "Estrategia de contexto"):
1. Filtro duro por departamento: se descartan docs/FAQ específicos de OTRO departamento.
2. Puntuación por keywords (normalizadas, sin tildes, con stemming ligero y sinónimos):
   tags x3, título/pregunta x2, cuerpo/respuesta x1.
3. Bonus por departamento, perfil del empleado y día de onboarding (1-5).
4. Límite MAX_DOCS docs + MAX_FAQ FAQ y truncado de textos largos.
"""

import json
import re
import unicodedata
from functools import lru_cache

import config
from config import DATA_DIR, MAX_DOCS, MAX_FAQ

# Límites de texto (si B los añade a config.py se usan; si no, estos valores).
MAX_DOC_CHARS = getattr(config, "MAX_DOC_CHARS", 600)
MAX_FAQ_CHARS = getattr(config, "MAX_FAQ_CHARS", 300)

DEPTS_ESPECIFICOS = {"engineering", "sales", "operations"}  # people e it son generales

PERFIL_TAGS = {
    "dev_junior": {"github", "engineering", "accesos", "hardware"},
    "comercial": {"sales", "crm", "operations", "cohortes"},
    "remoto_eu": {"remoto", "internacional", "ubicacion", "vacaciones", "hibrido"},
}

STOPWORDS = {
    "que", "como", "cual", "cuales", "donde", "cuando", "quien", "cuanto", "cuantos",
    "hay", "para", "por", "con", "los", "las", "una", "uno", "del", "mis", "tus", "mas",
    "muy", "sobre", "necesito", "quiero", "saber", "puedo", "tengo", "debo", "hago",
    "hacer", "hace", "estoy", "uso", "otro", "otra", "desde", "entre", "pero", "esta",
    "este", "son", "ser", "mi", "tu", "su", "me", "te", "se", "lo", "la", "el", "en",
    "de", "un", "al", "es", "y", "o", "a", "si", "no", "dia", "dias", "primer", "primera",
    "hola", "gracias", "favor",
}
KEEP_SHORT = {"it"}

SINONIMOS = {
    "sueldo": ["salario"], "nomina": ["salario"], "bonus": ["salario"],
    "ordenador": ["portatil"], "laptop": ["portatil"], "pc": ["portatil"],
    "enfermo": ["baja", "medica"], "enfermedad": ["baja", "medica"],
    "festivo": ["vacaciones"], "festivos": ["vacaciones"], "libres": ["vacaciones"],
    "extranjero": ["remoto", "internacional"], "pais": ["internacional", "remoto"],
    "paises": ["internacional", "remoto"], "teletrabajo": ["remoto"],
    "rrhh": ["people"], "jefe": ["manager"], "acoso": ["conducta"],
}

# Palabras que indican "dame mi plan / qué toca hoy" -> se favorece el doc del departamento
# Casos ambiguos: si la consulta menciona la clave, se devuelven siempre los dos flujos.
FAQ_PAREJAS = {"baja": ("faq_06", "faq_07")}

PLAN_WORDS = {"semana", "tarea", "tareas", "plan", "checklist", "hoy", "empezar",
              "empiezo", "pasos", "toca", "agenda"}


# ---------- Carga de datos ----------

@lru_cache(maxsize=None)
def _cargar_cache(nombre: str) -> tuple:
    with (DATA_DIR / nombre).open(encoding="utf-8") as f:
        return tuple(json.load(f))


def _cargar(nombre: str) -> list[dict]:
    return list(_cargar_cache(nombre))


def cargar_docs() -> list[dict]:
    return _cargar("onboarding_docs.json")


def cargar_faq() -> list[dict]:
    return _cargar("faq_onboarding.json")


def buscar_empleado(empleado_id: str) -> dict:
    for emp in _cargar("empleados_demo.json"):
        if emp["id"] == empleado_id:
            return emp
    raise ValueError(f"Empleado no encontrado: {empleado_id}")


# ---------- Normalización y tokens ----------

def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _stem(palabra: str) -> str:
    if len(palabra) > 5 and palabra.endswith("es"):
        palabra = palabra[:-2]
    elif len(palabra) > 3 and palabra.endswith("s"):
        palabra = palabra[:-1]
    if len(palabra) >= 5 and palabra[-1] in "aeo":
        palabra = palabra[:-1]
    return palabra[:6]


def _tokens(texto: str, *, expandir: bool = False) -> set[str]:
    resultado = set()
    for p in re.findall(r"[a-z0-9]+", _normalizar(texto)):
        if p in STOPWORDS or (len(p) < 3 and p not in KEEP_SHORT):
            continue
        resultado.add(_stem(p))
        if expandir:
            resultado.update(_stem(s) for s in SINONIMOS.get(p, []))
    return resultado


_PLAN_STEMS = {_stem(_normalizar(p)) for p in PLAN_WORDS}


def _normalizar_dia(dia) -> int:
    try:
        return min(5, max(1, int(dia)))
    except (TypeError, ValueError):
        return 1


def _truncar(texto: str, max_chars: int) -> str:
    texto = texto or ""
    if len(texto) <= max_chars:
        return texto
    corte = texto[:max_chars]
    i = corte.rfind(". ")
    if i < max_chars * 0.5:
        i = corte.rfind(" ")
    else:
        i += 1
    return corte[: i if i > 0 else max_chars].rstrip(" ,;") + "…"


def _extracto_dia(cuerpo: str, dia: int) -> str | None:
    """Para docs tipo 'Día 1: ... Día 2: ...' devuelve solo el tramo del día pedido."""
    m = re.search(rf"Día\s*{dia}:\s*(.*?)(?=\s*Día\s*\d:|$)", cuerpo, flags=re.S)
    if not m:
        return None
    return re.split(r"\.\s", m.group(1))[0].strip().rstrip(".") or None


# ---------- Puntuación ----------

def _kw_score(q: set[str], tags: str, titulo: str, cuerpo: str) -> int:
    return (3 * len(q & _tokens(tags))
            + 2 * len(q & _tokens(titulo))
            + 1 * len(q & _tokens(cuerpo)))


def _es_plan_doc(doc: dict, dept: str | None) -> bool:
    return dept in DEPTS_ESPECIFICOS and doc.get("departamento") == dept


def _doc_permitido(doc: dict, dept: str | None) -> bool:
    d = doc.get("departamento")
    return d not in DEPTS_ESPECIFICOS or d == dept


def _faq_permitida(faq: dict, dept: str | None) -> bool:
    tags = set(faq.get("tags", []))
    return not ((tags & DEPTS_ESPECIFICOS) - {dept})


def _bonus_comun(tags: set[str], dept, perfil_tags: set[str], dia: int) -> int:
    bonus = 0
    if dept in tags:
        bonus += 2
    if tags & perfil_tags:
        bonus += 2
    if "primer_dia" in tags:
        bonus += 2 if dia == 1 else (-2 if dia >= 3 else 0)
    return bonus


# ---------- API pública (contrato) ----------

def seleccionar_contexto(consulta: str, empleado: dict, dia: int) -> tuple[list[dict], list[dict]]:
    """Devuelve (docs, faq) relevantes para la consulta, el empleado y el día.

    - Máximo MAX_DOCS docs y MAX_FAQ FAQ.
    - Nunca devuelve docs/FAQ específicos de otro departamento.
    - Textos truncados (MAX_DOC_CHARS / MAX_FAQ_CHARS).
    - Los docs-plan del departamento incluyen la clave extra 'extracto_dia'.
    """
    empleado = empleado or {}
    dia = _normalizar_dia(dia)
    dept = empleado.get("departamento")
    perfil_tags = PERFIL_TAGS.get(empleado.get("perfil"), set())
    q = _tokens(consulta, expandir=True)
    quiere_plan = bool(q & _PLAN_STEMS)

    # --- Docs ---
    candidatos = [d for d in cargar_docs() if _doc_permitido(d, dept)]
    puntuados = []
    for d in candidatos:
        kw = _kw_score(q, " ".join(d.get("tags", [])), d.get("titulo", ""), d.get("cuerpo", ""))
        if quiere_plan and _es_plan_doc(d, dept):
            kw += 4
        if kw <= 0:
            continue
        tags = set(d.get("tags", [])) | {d.get("departamento")}
        score = kw + _bonus_comun(tags, dept, perfil_tags, dia)
        if _es_plan_doc(d, dept):
            score += 2
        puntuados.append((score, d["id"], d))

    if puntuados:
        puntuados.sort(key=lambda x: (-x[0], x[1]))
        elegidos = [d for _, _, d in puntuados[:MAX_DOCS]]
    else:  # consulta vacía o sin coincidencias: plan del departamento + básicos del día
        plan = [d for d in candidatos if _es_plan_doc(d, dept)]
        tag_dia = "primer_dia" if dia == 1 else "primeras_semanas"
        basicos = [d for d in candidatos if tag_dia in d.get("tags", []) and d not in plan]
        elegidos = (plan + basicos)[:MAX_DOCS]

    ids_docs = {d["id"] for d in elegidos}

    # --- FAQ ---
    pf = []
    for f in cargar_faq():
        if not _faq_permitida(f, dept):
            continue
        kw = _kw_score(q, " ".join(f.get("tags", [])), f.get("pregunta", ""),
                       f.get("respuesta_corta", ""))
        if kw <= 0:
            continue
        score = kw + _bonus_comun(set(f.get("tags", [])), dept, perfil_tags, dia)
        if f.get("doc_id") in ids_docs:
            score += 3
        pf.append((score, f["id"], f))

    if pf:
        pf.sort(key=lambda x: (-x[0], x[1]))
        faqs = [f for _, _, f in pf[:MAX_FAQ]]
        # Caso ambiguo (ej. baja médica vs baja laboral): reservar los dos flujos
        for clave, pareja in FAQ_PAREJAS.items():
            if _stem(clave) in q:
                par = [f for _, fid, f in pf if fid in pareja]
                if len(par) == len(pareja):
                    faqs = par[:MAX_FAQ]
                break
    else:
        faqs = [f for f in cargar_faq()
                if f.get("doc_id") in ids_docs and _faq_permitida(f, dept)][:MAX_FAQ]

    # --- Copias truncadas (no mutar los datos cacheados) ---
    docs_out = []
    for d in elegidos:
        copia = dict(d)
        copia["cuerpo"] = _truncar(d.get("cuerpo", ""), MAX_DOC_CHARS)
        if _es_plan_doc(d, dept):
            extracto = _extracto_dia(d.get("cuerpo", ""), dia)
            if extracto:
                copia["extracto_dia"] = f"Día {dia}: {extracto}"
        docs_out.append(copia)

    faq_out = []
    for f in faqs:
        copia = dict(f)
        copia["respuesta_corta"] = _truncar(f.get("respuesta_corta", ""), MAX_FAQ_CHARS)
        faq_out.append(copia)

    return docs_out, faq_out
