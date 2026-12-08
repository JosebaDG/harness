# Higiene de contexto y coste

Reglas para que un equipo de agentes siga trabajando igual gastando menos. Cada llamada al modelo paga todo lo que hay en su contexto: instrucciones, skills cargadas, salidas de herramientas e informes de tareas anteriores. En una conversación o una tarea larga, cada llamada nueva relee todo lo anterior, así que el gasto crece con lo que se acumula, no con lo que se escribe al final.

## De dónde salen

- **El contexto es un recurso finito**: el objetivo es el conjunto más pequeño de tokens con más señal; subagentes con contexto limpio que devuelven un resumen corto; recuperación justo a tiempo. [Anthropic, Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents).
- **El sistema de archivos como memoria** y compresión restaurable (se guarda la URL, no el contenido); prefijo estable para aprovechar la caché; recitar el plan en un archivo. [Manus, Context engineering for AI agents](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus).
- **Write, select, compress, isolate**, y recortar las salidas de herramientas. [LangChain, Context engineering for agents](https://blog.langchain.com/context-engineering-for-agents/).
- **Las acciones llevan decisiones implícitas**: un resumen no debe ser la única copia de la traza. [Cognition, Don't build multi-agents](https://cognition.ai/blog/dont-build-multi-agents).
- **Caché de prompts**: lo que se repite igual al principio sale más barato. [Prompt caching](https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching).

## Reglas

1. **Lo determinista es código.** Vigilar turnos, rehacer un tablón o fusionar con condiciones claras va en Actions o scripts, sin modelo. El modelo entra para juzgar o crear.
2. **Una ronda es una llamada de lectura.** Un script junta todo lo que el agente necesita al despertar; si no hay nada, la ronda termina ahí.
3. **El resultado de una tarea cabe en 5 líneas**: qué se hizo, enlace, qué espera y a quién, qué le queda a la persona. El detalle completo va a un comentario del issue o del PR, donde cualquiera lo lee si lo necesita.
4. **Al contexto va el enlace, no el volcado.** El repo es la memoria del equipo: issues, PR y registro de decisiones.
5. **Toda salida lleva tope** (`head -c 3000`, `grep`, `sed -n`). Nunca un archivo grande entero ni un JSON de la API sin filtrar. Las herramientas propias recortan por defecto y dicen cómo leer el resto.
6. **Nada de releer el registro entero**: se consulta por tema.
7. **Lotes**: lecturas independientes en una sola orden; escrituras que no dependen entre sí, también.
8. **Instrucciones cortas y estables.** Cada agente carga solo lo que usa en cada llamada (reglas que no se pueden romper y la orden de la ronda); el resto vive en un archivo que se lee cuando toca. Si se añade una línea, se quita otra. No se reescriben a menudo ni llevan fechas u horas que cambian, para no romper la caché.
9. **Un archivo de estado corto** (objetivo, decidido, a medias, siguiente paso) en vez de releer la historia de la conversación.
10. **Inteligencia a la medida**: lo rutinario no necesita el modelo más caro; si la plataforma deja elegir, se propone a la persona bajarlo.
11. **Se mide.** Cada cambio se juzga por el gasto real antes y después. Menos caracteres no prueba menos coste.

## Plantilla de objetivo para una tarea

> Objetivo: … (una frase). Datos: … (enlaces, no volcados). Reglas: lecturas con tope, lotes, nada de listados enteros. Entrega: MÁXIMO 5 líneas (qué se hizo, enlace, qué espera a quién, qué le queda a la persona). Todo el detalle a un comentario en el issue.
