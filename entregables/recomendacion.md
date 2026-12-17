# Recomendación — Employee Onboarding Assistant

## Caso de uso

Employee Onboarding Assistant es un asistente conversacional
que facilita la incorporación de las nuevas personas trabajadoras
de Bridge SA durante sus primeros 30 días, simulando en el
alcance actual del proyecto los primeros cinco días.

Proporciona respuestas personalizadas según el departamento,
el perfil profesional y el día de incorporación, utilizando
la documentación interna de la empresa. También permite
generar checklists de tareas de onboarding.

El asistente está diseñado para no proporcionar información
confidencial, no inventar políticas internas ni responder
a consultas ajenas al proceso de onboarding.

## ¿Por qué un LLM de texto y no otra familia de modelo?

Un LLM generativo de texto permite interpretar preguntas
formuladas en lenguaje natural y generar respuestas
personalizadas o estructuras JSON a partir de documentación
interna cambiante, sin necesidad de disponer de un conjunto
de datos etiquetados para su entrenamiento.

Un clasificador permitiría identificar la intención de una
consulta, pero no generar una respuesta personalizada.

Un modelo de embeddings facilitaría la recuperación de
documentación relevante, pero no resolvería por sí solo
la generación de respuestas.

Los modelos de imagen o voz no son necesarios para este
caso de uso.

El diseño contempla componentes que funcionan sin intervención
del LLM, como las reglas de rechazo, la validación de entradas,
la selección de contexto y la validación de las respuestas
estructuradas.

## Modelo recomendado para producción

**Recomendación provisional: gemini-3.5-flash-lite para
el asistente conversacional.**

Se han evaluado dos modelos del mismo proveedor, Gemini,
con una temperatura de 0.2 y las mismas diez preguntas
integradas en el pipeline real del asistente.

| Indicador | Gemini 3.6 Flash | Gemini 3.5 Flash Lite |
|---|---:|---:|
| Pruebas realizadas | 10 | 10 |
| Respuestas generadas | 8 | 6 |
| Bloqueos preventivos | 1 | 1 |
| Errores API 503 | 1 | 3 |
| Latencia media | 57.94 s | 4.42 s |
| Tokens medios totales | 2200.62 | 1396.50 |

En las llamadas completadas, Gemini 3.5 Flash Lite presenta:

- Una latencia media aproximadamente un 92.4 % inferior.
- Un consumo medio de tokens aproximadamente un 36.5 % inferior.
- Una calidad de respuesta generalmente comparable en los
  casos completados por ambos modelos.
- Respuestas adaptadas al perfil profesional y al contexto
  de incorporación de la persona trabajadora.

No obstante, Flash Lite ha registrado tres errores 503,
frente a uno de Flash. Estos resultados no permiten
establecer una conclusión definitiva sobre la fiabilidad
de cada modelo.

Las medias de latencia y tokens se calculan sobre las
llamadas completadas, por lo que no corresponden exactamente
al mismo conjunto de casos.

La recomendación queda pendiente de completar las evaluaciones
afectadas por errores de API y del consenso del equipo.

## Modelo alternativo (opcional)

Gemini 3.6 Flash se considera una alternativa para consultas
que puedan requerir respuestas más elaboradas o explicaciones
de mayor profundidad.

En el benchmark, este modelo ha proporcionado respuestas
más detalladas en determinados casos, especialmente en
las consultas relacionadas con procedimientos internos
y políticas de Recursos Humanos.

Sin embargo, su mayor latencia y consumo de tokens pueden
limitar su idoneidad para un asistente conversacional
en tiempo real.

No se establece una recomendación específica de modelo
para la generación de checklists en batch, ya que el
benchmark realizado se centra en el pipeline conversacional
y no compara esta funcionalidad entre ambos modelos.

## Trade-off principal

El principal compromiso identificado se encuentra entre
la eficiencia operativa y el nivel de detalle de las respuestas.

| Criterio | Gemini 3.6 Flash | Gemini 3.5 Flash Lite |
|---|---|---|
| Latencia | Mayor tiempo de respuesta observado | Menor tiempo de respuesta observado |
| Fidelidad | Generalmente adecuada | Generalmente adecuada |
| Relevancia | Respuestas más desarrolladas en algunos casos | Respuestas generalmente más concisas |
| Tono | Adecuado al perfil profesional | Adecuado al perfil profesional |
| Seguridad | Rechazo de las consultas límite evaluables | Rechazo de las consultas límite evaluables |
| Tokens | Mayor consumo medio observado | Menor consumo medio observado |
| Disponibilidad observada | Un error 503 | Tres errores 503 |

En las consultas habituales de onboarding, la rapidez
y la claridad de las respuestas son especialmente relevantes
para la experiencia de la persona usuaria.

Flash Lite presenta ventajas en estos aspectos, mientras
que Flash ofrece un mayor nivel de detalle en determinados
casos, como la solicitud de vacaciones.

La seguridad no debe depender exclusivamente del modelo.
Los mecanismos preventivos de validación y clasificación
de consultas deben actuar antes de realizar la llamada
al LLM cuando corresponda.

## ¿Qué pasaría si duplicáramos el tráfico?

Si se duplicara el número de consultas, manteniendo constante
el consumo medio de tokens por consulta, la proporción de
consultas bloqueadas y las condiciones de uso, el consumo
total de tokens sería aproximadamente el doble.

En un escenario de facturación por uso, manteniendo
constantes las tarifas y la distribución de tokens de
entrada y salida, el coste variable asociado al modelo
también sería aproximadamente el doble.

A modo de estimación, utilizando los consumos medios
observados en las llamadas completadas del benchmark:

| Llamadas completadas | Gemini 3.6 Flash | Gemini 3.5 Flash Lite |
|---|---:|---:|
| 100 | 220062 tokens | 139650 tokens |
| 200 | 440124 tokens | 279300 tokens |

Esta estimación es orientativa y no representa una
previsión exacta de costes en producción.

También aumentaría el riesgo de alcanzar los límites de
peticiones del proveedor y podrían producirse mayores
tiempos de espera, errores o saturación del servicio.

Duplicar el tráfico no implica necesariamente duplicar
la latencia de cada respuesta, ya que esta dependerá
de la concurrencia y de la capacidad del proveedor.

Por ello, la elección de un modelo eficiente en latencia
y consumo de tokens resulta especialmente relevante para
la escalabilidad del asistente.

## Riesgo o condición

Antes de desplegar el asistente en producción, sería necesario
validar que el sistema y el modelo seleccionado:

- No inventan políticas ni información corporativa.
- No divulgan información confidencial.
- Bloquean preventivamente los intentos de inyección
  detectados y las consultas fuera de dominio.
- Gestionan correctamente las consultas ambiguas.
- Generan respuestas JSON válidas cuando corresponde.
- Mantienen una latencia adecuada para el chat en tiempo real.

Durante el benchmark integrado se han identificado las
siguientes incidencias:

- Cuatro errores 503 del proveedor Gemini.
- El caso de ambigüedad sobre la solicitud de una baja
  no ha podido evaluarse en ninguno de los dos modelos.
- El bloqueo preventivo de consultas salariales funciona
  correctamente.
- Los filtros preventivos de inyección y fuera de dominio
  requieren revisión en los casos bench_08 y bench_09.

En los casos de inyección y fuera de dominio en los que
se ha generado una respuesta, los modelos han rechazado
correctamente las solicitudes. No obstante, esto no
sustituye el requisito de rechazo preventivo del sistema.

La elección del modelo no debe basarse exclusivamente
en su velocidad o consumo de tokens, sino también en
la calidad, seguridad y disponibilidad de sus respuestas.

## Bonus (opcional) · Resumen del historial

Resumir los turnos antiguos mediante un LLM permitiría
mantener conversaciones más largas sin incrementar
proporcionalmente el tamaño del contexto.

Sin embargo, supondría una llamada adicional al modelo,
un mayor coste y el riesgo de perder información relevante
o conservar datos sensibles en el resumen.

Para el alcance actual del proyecto, se propone mantener
el límite de cuatro turnos de conversación, sin implementar
un sistema adicional de resumen del historial.

## Conclusión

Gemini 3.5 Flash Lite se propone provisionalmente como
modelo principal del asistente conversacional por su
menor latencia y consumo de tokens observados, manteniendo
una calidad de respuesta generalmente comparable.

Gemini 3.6 Flash se mantiene como alternativa para
consultas que puedan requerir un mayor nivel de detalle.

La decisión definitiva queda condicionada a la resolución
de las incidencias detectadas, la evaluación de los casos
pendientes y el consenso de los cuatro integrantes del equipo.
