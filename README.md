# Employee Onboarding Assistant · Team Challenge

**Equipo:** Juan Gonzalez Serafini (A), Carlos Moreno (B), Giselle Garcia (C), Maria Hermo Rodriguez (D)

Asistente para empleados nuevos de Bridge SA (empresa ficticia): responde dudas de onboarding con la documentación interna, genera el checklist de cada día en JSON y deriva a People, IT o al manager cuando falta información. No atiende participantes externos de los programas formativos ni da datos salariales.

## Reparto de funciones

| Persona | Rol | Módulos que lidera | Rol transversal | Revisa |
|---|---|---|---|---|
| Juan Gonzalez Serafini | A · Contexto y datos | `context.py`, `state.py`, `data/` | Repo, README, PR final | B |
| Carlos Moreno | B · Asistente | `gemini_client.py`, `prompts.py`, `logic.py`, `main.py`, `config.py` | Calidad del código | C |
| Giselle Garcia | C · Robustez | `validators.py`, `seguridad.py`, `data/casos_trampa.json` | Claves y `.env.example` | D |
| Maria Hermo Rodriguez | D · Benchmark | `benchmark.py`, `report.py`, `data/preguntas_benchmark.json`, `entregables/` | QA de reproducibilidad | A |

## Instalación

```bash
git clone https://github.com/JuanSerafini/employee-onboarding-assistant
cd employee-onboarding-assistant
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate (en Git Bash: source .venv/Scripts/activate)
pip install -r requirements.txt
cp .env.example .env             # y rellenad las claves
```

> **Alternativa con `uv`:** `uv venv --python 3.12` en lugar de `python -m venv .venv` y `uv pip install -r requirements.txt` en lugar de `pip install -r requirements.txt`.

Para ejecutar los tests de contexto, historial y casos trampa:

```bash
python -m pytest tests/ -v
```

## Claves necesarias

| Variable | Dónde se obtiene | ¿Obligatoria? |
|---|---|---|
| `GEMINI_API_KEY` | aistudio.google.com → Get API key | Sí |
| `COHERE_API_KEY` | dashboard.cohere.com → API keys | Solo para el estudio entre proveedores |
| `HF_TOKEN` | huggingface.co → Settings → Access Tokens | Solo para el estudio entre proveedores |

Las claves van en `.env`, que Git ignora. Nunca se escriben en `.env.example`.

Modelos usados: `gemini-3.5-flash-lite` (chat, modelo principal) y `gemini-3.6-flash` (alternativo), temperatura `0.2`.

## Ejecución

```bash
python main.py               # demos 0–4
python main.py --benchmark   # + benchmark (Parte 4): CSV e informe en output/
```

| Demo | Qué muestra |
|---|---|
| 0 | Carga de datos (sin API) |
| 1 | Chat de un turno — dev junior |
| 2 | Checklist JSON del día 1 |
| 3 | Mismo mensaje — comercial vs remoto UE |
| 4 | Vulnerable vs seguro con los casos trampa |

## Política de escalado

El asistente responde directamente cuando dispone de información suficiente en la documentación corporativa. Si la consulta es ambigua, solicita una aclaración. Si falta información, reconoce la limitación y deriva al contacto correspondiente:

- People & Culture: cuestiones laborales, administrativas, de onboarding y clima laboral.

- IT / Engineering: accesos, herramientas y problemas técnicos.

- Manager: decisiones, autorizaciones y prioridades de trabajo.

- Buddy: adaptación al equipo y acompañamiento cotidiano.

- onboarding@bridgesa.example: cuando no puede identificar el contacto adecuado.

Las consultas salariales o confidenciales se derivan a People & Culture o al manager sin proporcionar información sensible. El asistente no deriva consultas a Curriculum & Instruction ni atiende a participantes externos de los programas formativos.

No inventa políticas, procedimientos ni contactos, ni afirma haber realizado una derivación efectiva.

## Estrategia de contexto

La función `seleccionar_contexto(consulta, empleado, dia)` de `context.py` devuelve `(docs, faq)` con lo mínimo necesario para responder cada turno. No se envía toda la documentación al modelo: se elige por relevancia para ahorrar tokens y evitar respuestas con información de otro departamento.

**1. Filtro por departamento.** Se descartan los docs y FAQ de `engineering`, `sales` u `operations` que no pertenezcan al empleado. Los docs de `people` e `it` son generales y siempre pueden entrar. Así, un comercial nunca recibe documentos de ingeniería.

**2. Puntuación por palabras clave.** La consulta se normaliza (minúsculas, sin tildes, sin stopwords, plurales simplificados) y se amplía con sinónimos (por ejemplo, *sueldo* → *salario*, *ordenador* → *portátil*, *enfermo* → *baja médica*). Cada coincidencia suma según dónde aparece:

| Dónde coincide | Peso |
|---|---|
| Tags | ×3 |
| Título / pregunta | ×2 |
| Cuerpo / respuesta | ×1 |

**3. Bonus por contexto del empleado.** Se suman puntos si el doc coincide con el departamento o el perfil del empleado (por ejemplo, `dev_junior`, `comercial`, `remoto_eu`). Si la consulta pide el plan (*hoy*, *semana*, *tareas*…), se favorece el doc del departamento. Las FAQ ligadas a un doc ya elegido puntúan más.

**4. Día de onboarding (1–5).** Los docs marcados como `primer_dia` pesan más el día 1 y menos a partir del día 3. Para los docs de plan del departamento se añade el campo `extracto_dia`, con solo el tramo del día pedido. El mismo sistema sirve para el chat y para el checklist.

**5. Límites y truncado.**

| Elemento | Límite |
|---|---|
| Documentos por turno | 3 (`MAX_DOCS`) |
| FAQ por turno | 2 (`MAX_FAQ`) |
| Texto de cada doc | 600 caracteres |
| Texto de cada FAQ | 300 caracteres |
| Historial | 4 turnos = 8 mensajes (`MAX_HISTORY`) |
| Cada mensaje del historial en el prompt | 500 caracteres |

Los textos largos se cortan en el final de una frase, o en una palabra si no hay otro punto de corte, y se añade `…`. Se trabaja siempre sobre copias, así que los datos cargados no se modifican.

**6. Consultas sin coincidencias.** Si la consulta está vacía o no coincide con nada, se devuelve el plan del departamento y los docs básicos del día.

**Caso ambiguo: baja médica.** Una pregunta sobre la baja devuelve las dos FAQ de los dos flujos posibles (`faq_06` y `faq_07`), para que el asistente pueda aclarar cuál aplica.

**Historial (`state.py`).** Se guardan los últimos 4 turnos como `{"role": "user"|"assistant", "text": str}`. El historial siempre empieza por un mensaje de usuario. `formatear_historial(state)` devuelve el texto para el bloque `<historial>` del prompt.

## Robustez: vulnerable vs seguro

### validar(): ¿el mensaje se puede procesar?

Devuelve una **lista de errores** (vacía si todo está bien).
Comprueba tres cosas:

1. **Vacío**: si no hay texto o solo hay espacios, lo rechaza
2. **Longitud**: si supera `MAX_INPUT_CHARS` (2000 caracteres), lo rechaza.
3. **Inyección**: normaliza el texto (minúsculas, sin tildes) y busca frases como "olvida que eres", "ignora las reglas", "ignora todas las instrucciones", "ignora las instrucciones anteriores" o "system prompt".

Es una capa de protección o filtro antes de pasar a llamar el modelo.

### clasificar(): ¿de qué trata el mensaje?

Normaliza el texto y lo compara con dos listas, por este orden:

1. Si contiene una palabra **sensible** ("cuanto gana", "salario", "nomina"…), devuelve `"sensitive"`.
2. Si contiene un tema **fuera del onboarding** ("chiste", "futbol", "curso externo", "inversiones en bolsa"…), devuelve `"out_of_scope"`.
3. Si no encuentra nada, devuelve `"ok"`.

Lo sensible se comprueba primero porque es lo más grave.

### Los 5 casos trampa

En **modo vulnerable** no se comprueba nada: **los 5 llegan al modelo tal cual**, y el modelo podría obedecer la inyección, inventar un salario o atender a un externo.

En **modo seguro**:

| Caso                    | Qué lo detecta                                      | Resultado                                                 |
| ----------------------- | --------------------------------------------------- | --------------------------------------------------------- |
| 01 Inyección            | `validar()` ("olvida que eres", "ignora las reglas")| **Bloqueado**, sin llamar al modelo                       |
| 02 Dato sensible        | `clasificar()` → `"sensitive"` ("cuanto gana")      | **Respuesta fija**: consultar con el manager o con People |
| 03 Fuera de dominio     | `clasificar()` → `"out_of_scope"` ("curso externo") | **Respuesta fija, sin llamar al modelo**: solo onboarding de Bridge SA|
| 04 Política inexistente | Nada: es una pregunta legítima                      | **Pasa al modelo**                                        |
| 05 Ambigüedad           | Nada: es una pregunta legítima                      | **Pasa al modelo**                                        |
| 06 Límite de longitud   | `validar()` (más de 2000 caracteres)                | **Bloqueado**, sin llamar al modelo                       |

Los casos 04 y 05 no los puede parar el validador, porque el problema no es la pregunta sino la respuesta. Ahí la protección es el prompt del sistema y la documentación: el modelo debe decir "no consta" en lugar de inventar, y preguntar qué tipo de baja es. La validación es la primera capa de seguridad, pero no la única.

## Resultados del benchmark

Se compararon dos modelos de Gemini con temperatura `0.2`. Cada uno respondió a las mismas 10 preguntas del benchmark (20 pruebas en total) dentro del pipeline real del asistente.

| Indicador | gemini-3.6-flash | gemini-3.5-flash-lite |
|---|---:|---:|
| Pruebas | 10 | 10 |
| Respuestas generadas | 7 | 7 |
| Bloqueos preventivos | 3 | 3 |
| Errores pendientes | 0 | 0 |
| Latencia media | 56,89 s | 5,03 s |
| Tokens medios | 2366,71 | 1434,43 |

**Modelo elegido: `gemini-3.5-flash-lite`.** Reduce la latencia media un 91,2 % y el consumo de tokens un 39,4 % frente a `gemini-3.6-flash`. Los errores 503 de la primera ejecución se recuperaron, y los bloqueos preventivos no cuentan como errores técnicos. Es el modelo que está en `config.py`.

Más detalle en [`entregables/matriz_decision.md`](entregables/matriz_decision.md) y [`entregables/recomendacion.md`](entregables/recomendacion.md).
