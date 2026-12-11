from config import MAX_DOCS, MAX_FAQ, MAX_HISTORY
from context import buscar_empleado, seleccionar_contexto
from state import (agregar_turno, cambiar_dia, formatear_historial,
                   inicializar_estado, obtener_historial)

DEV, SALES, UE = (buscar_empleado(i) for i in ("emp_01", "emp_02", "emp_03"))


def ids(items):
    return [x["id"] for x in items]


def test_limites_3_docs_2_faq():
    for q in ["", "slack", "vacaciones baja remoto github", "¿qué hago hoy?"]:
        docs, faq = seleccionar_contexto(q, DEV, 1)
        assert len(docs) <= MAX_DOCS and len(faq) <= MAX_FAQ


def test_slack():
    docs, faq = seleccionar_contexto("¿A qué canales de Slack tengo que unirme?", DEV, 1)
    assert "doc_it_02" in ids(docs) and "faq_03" in ids(faq)


def test_baja_medica_devuelve_los_dos_flujos():
    docs, faq = seleccionar_contexto("¿Qué formulario uso si estoy de baja médica?", DEV, 2)
    assert ids(docs)[0] == "doc_rrhh_03"
    assert {"faq_06", "faq_07"} <= set(ids(faq))


def test_no_mezcla_departamentos():
    docs, faq = seleccionar_contexto("¿Qué hago mi primera semana?", SALES, 1)
    assert "doc_sales_01" in ids(docs) and "doc_eng_01" not in ids(docs)
    assert "faq_09" not in ids(faq)


def test_consulta_vacia_usa_fallback():
    docs, _ = seleccionar_contexto("", DEV, 1)
    assert "doc_eng_01" in ids(docs)


def test_extracto_cambia_con_el_dia():
    d1, _ = seleccionar_contexto("¿Qué toca hoy?", DEV, 1)
    d3, _ = seleccionar_contexto("¿Qué toca hoy?", DEV, 3)
    e1 = next(d for d in d1 if d["id"] == "doc_eng_01")["extracto_dia"]
    e3 = next(d for d in d3 if d["id"] == "doc_eng_01")["extracto_dia"]
    assert "2FA" in e1 and "pair programming" in e3


def test_no_muta_los_datos():
    seleccionar_contexto("slack", DEV, 1)
    docs, _ = seleccionar_contexto("slack", DEV, 1)
    assert docs[0] is not None and "extracto_dia" not in next(
        (d for d in docs if d["id"] == "doc_it_02"), {})


def test_historial_4_turnos():
    st = inicializar_estado(DEV, 1)
    for i in range(6):
        agregar_turno(st, f"pregunta {i}", f"respuesta {i}")
    hist = obtener_historial(st)
    assert len(hist) == MAX_HISTORY == 8
    assert hist[0] == {"role": "user", "text": "pregunta 2"}
    assert formatear_historial(st).startswith("Empleado: pregunta 2")


def test_dia_invalido():
    st = inicializar_estado(DEV, 1)
    for malo in (0, 6, "x"):
        try:
            cambiar_dia(st, malo)
            assert False
        except ValueError:
            pass
