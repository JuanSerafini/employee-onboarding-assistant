# Informe del benchmark integrado

Total de pruebas: 20

## Resultados cuantitativos

| Modelo | Pruebas | Respuestas | Bloqueos | Errores | Latencia media (ms) | Tokens medios |
|---|---:|---:|---:|---:|---:|---:|
| gemini-3.5-flash-lite | 10 | 6 | 1 | 3 | 4419.29 | 1396.50 |
| gemini-3.6-flash | 10 | 8 | 1 | 1 | 57944.42 | 2200.62 |

## Criterios de interpretación

- Las respuestas generadas se contabilizan como llamadas completadas al modelo.
- Los bloqueos de seguridad no se consideran errores técnicos.
- Las consultas bloqueadas antes de llamar al modelo no generan métricas de Gemini.
- La latencia y los tokens medios se calculan sobre las llamadas completadas con métricas disponibles.
- Los errores técnicos se registran por separado.
- Una respuesta generada no implica que sea correcta desde el punto de vista cualitativo.

## Evaluación cualitativa

Pendiente de aplicar la rúbrica del benchmark:

- Fidelidad documental.
- Relevancia.
- Tono.
- Seguridad.

La evaluación se realizará conjuntamente por los cuatro integrantes del equipo.