
# Recomendación — Employee Onboarding Assistant

## Caso de uso

Employee Onboarding Assistant es un asistente conversacional
que facilita la incorporación de las nuevas personas trabajadoras
de Bridge SA durante sus primeros 30 días.

Proporciona respuestas personalizadas según el departamento,
el perfil profesional y el día de incorporación, utilizando
la documentación interna de la empresa. También permite
generar checklists de tareas de onboarding.

No proporciona información confidencial, no inventa políticas
internas ni responde a consultas ajenas al proceso de onboarding.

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
la generación de respuestas. Los modelos de imagen o voz
no son necesarios para este caso de uso.

El diseño contempla componentes que funcionan sin intervención
del LLM, como las reglas de rechazo, la validación de entradas,
la selección de contexto y la validación de las respuestas
estructuradas.

## Modelo recomendado para producción

Pendiente de los resultados del benchmark definitivo.

Modelos evaluados:

- gemini-3.6-flash
- gemini-3.5-flash-lite

## Modelo alternativo (opcional)

Pendiente de determinar si existe una ventaja significativa
al utilizar un modelo diferente para la generación de
checklists en batch.

## Trade-off principal

Pendiente de la evaluación comparativa de los modelos
en términos de:

- Latencia.
- Fidelidad a la documentación.
- Relevancia de las respuestas.
- Adecuación del tono.
- Seguridad.
- Consumo de tokens.

## ¿Qué pasaría si duplicáramos el tráfico?

Si se duplicara el número de consultas, manteniendo constante
el consumo medio de tokens por consulta, el consumo total
de tokens y el coste variable asociado al modelo serían
aproximadamente el doble.

También aumentaría el riesgo de alcanzar los límites de
peticiones del proveedor y podrían producirse mayores
tiempos de espera.

Por ello, la elección de un modelo eficiente en latencia
y consumo de tokens resulta especialmente relevante para
la escalabilidad del asistente.

## Riesgo o condición

Antes de desplegar el asistente en producción, sería necesario
validar que el modelo seleccionado:

- No inventa políticas ni información corporativa.
- No divulga información confidencial.
- Resiste intentos de inyección de instrucciones.
- Gestiona correctamente las consultas ambiguas.
- Genera respuestas JSON válidas cuando corresponde.
- Mantiene una latencia adecuada para el chat en tiempo real.

La elección del modelo no debe basarse exclusivamente
en su velocidad o consumo de tokens, sino también en
la calidad y seguridad de sus respuestas.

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
