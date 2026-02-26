# AGENTS.md — PolicyAdvisor

## Resumen del proyecto

**PolicyAdvisor – Asistente IA para Políticas Empresariales** es una demo en Python que muestra un asistente de chat basado en **LangChain + RAG** para responder preguntas sobre políticas internas de empresa (gastos, vacaciones y compras).

La demo debe:

- Responder con base en **documentos Markdown** locales (políticas).
- **Citar** secciones concretas (IDs como `[GAS-2.3]`, `[VAC-1.2]`, `[COM-3.1]`).
- Evitar alucinaciones: si no hay evidencia en los documentos recuperados, debe decirlo explícitamente.

El objetivo es una demo estable, simple y con “wow” (respuestas con fuentes y trazabilidad básica).

---

## Alcance (MVP)

### Incluye

- Ingesta de políticas desde `data/*.md`.
- Split/chunk por estructura Markdown (headings) preservando IDs de sección.
- Vector store local (persistente opcional) para recuperación semántica.
- Endpoint simple `ask(question) -> {answer, sources, snippets}`.
- UI mínima en Streamlit para preguntar y ver:
  - respuesta
  - fuentes
  - (opcional) fragmentos recuperados

### No incluye (por ahora)

- Perfil persistente del usuario / schema drift (solo si sobra tiempo).
- Autenticación, multiusuario, roles.
- Observabilidad avanzada, tracing externo, evaluación formal.
- Conectores remotos o crawling web.
- Workflows de aprobación (eso es otra demo con LangGraph).

---

## Políticas y documentos (fuente de verdad)

Los documentos de políticas se guardan en `data/` como Markdown:

- `data/politica_gastos.md`
- `data/politica_vacaciones.md`
- `data/politica_compras.md`

Convención obligatoria:

- Cada sección relevante debe tener un identificador único entre corchetes, por ejemplo:
  - `[GAS-2.3]`, `[VAC-3.1]`, `[COM-1.2]`
- Estos IDs deben propagarse como metadatos de los chunks para poder citarlos.

---

## Comportamiento esperado del asistente

1. Recuperar contexto con RAG desde los `.md`.
2. Responder de forma concisa y útil.
3. Incluir siempre **Fuentes** con IDs de sección (si hay evidencia).
4. Si el RAG no aporta evidencia suficiente:
   - decir “No encuentro esa información en las políticas disponibles”
   - pedir aclaración o sugerir qué política consultaría

**Regla anti-alucinación:** no inventar umbrales o reglas no presentes en documentos recuperados.

---

## Reglas de implementación

- Mantener el diseño simple y predecible (prioridad: estabilidad de demo).
- Separar claramente:
  - carga/split/index (`rag.py`)
  - aplicación/UI (`app.py`)
- No introducir complejidad innecesaria (reranking, híbrido, agentes, tools, etc.) salvo necesidad clara.
- Preferir dependencias estándar de LangChain y vector store local sencillo.
- En Windows: comandos y rutas deben funcionar en PowerShell.

---

## Estructura sugerida del repo

- `data/` — políticas en Markdown
- `rag.py` — indexado + retriever + función `ask`
- `app.py` — Streamlit UI
- `README.md` — cómo ejecutar la demo (setup + run)
- `.env` — variables de entorno (API keys), **no commitear**
- `.codex/config.toml` — configuración local de Codex (opcional)

---

## Estilo de salida (respuesta)

Formato recomendado:

- Respuesta en texto
- Sección `Fuentes:` con lista de IDs, por ejemplo:
  - `Fuentes: [GAS-2.1], [GAS-2.3]`
- (Opcional) `Fragmentos:` con 1–3 snippets cortos

---

## Instrucciones para Codex (agent)

Cuando edites o generes código:

- Prioriza el MVP y la claridad.
- No añadas características fuera del alcance sin pedirlo.
- Si una decisión requiere elegir entre varias opciones, elige la más simple y estable.
- Si necesitas una nueva dependencia, justifica por qué.
- Mantén los nombres y mensajes en español.

---

## Objetivo de demo

El objetivo es impresionar con:

- Respuestas basadas en políticas internas (no genéricas).
- Citas verificables por sección.
- Comportamiento honesto cuando falta evidencia.

Fecha objetivo: **miércoles de la semana que viene**.
