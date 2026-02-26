# PolicyAdvisor - Explicacion tecnica de `rag.py`

Este documento describe como funciona `rag.py` en el estado actual del proyecto.
El objetivo es que puedas explicarlo rapido en la demo y que el comportamiento sea trazable.

---

## 1) Objetivo del modulo

`rag.py` implementa el flujo RAG del MVP:

- lee politicas desde `data/*.md`
- divide en chunks por headings Markdown
- extrae IDs de seccion (ej. `[GAS-2.3]`)
- indexa en Chroma local (`.chroma/`)
- recupera contexto semantico para una pregunta
- consulta al LLM con un prompt anti-alucinacion
- devuelve `answer`, `sources` y `snippets`

---

## 2) Constantes y estado global

- `DATA_DIR = Path("data")`
- `CHROMA_DIR = Path(".chroma")`
- `COLLECTION_NAME = "policy_docs"`
- `NO_SECTION_ID = "__NO_SECTION_ID__"`
- `_VECTORSTORE: Chroma | None = None`

`_VECTORSTORE` actua como cache en memoria para no reconstruir el indice en cada consulta.

---

## 3) Carga y preparacion de documentos

### `_extract_section_ids(text: str) -> list[str]`

Usa regex `\[([A-Z]{3}-\d+(?:\.\d+)?)\]` para extraer IDs como:

- `GAS-2.3`
- `VAC-1.2`
- `COM-3.1`

Tambien deduplica preservando orden.

### `_split_markdown_by_heading(content: str) -> list[str]`

Divide un Markdown cada vez que aparece una linea que empieza por `#`.
Esto mantiene chunks por seccion logica.

### `_load_documents() -> list[Document]`

Para cada `data/*.md`:

1. lee el archivo completo
2. lo divide por headings
3. crea `Document` por chunk con metadatos:
   - `documento`: nombre del archivo
   - `chunk`: indice del chunk
   - `section_ids`: IDs encontradas o `__NO_SECTION_ID__` si no hay

---

## 4) Indexado en Chroma

### `build_index() -> Chroma`

Comportamiento:

1. si `_VECTORSTORE` ya existe, lo reutiliza
2. crea embeddings con `text-embedding-3-small`
3. calcula cuantos chunks deberian existir (`expected_count`)
4. si `.chroma/` existe, intenta reutilizar el indice solo si el conteo coincide
5. si no coincide, borra `.chroma/` y reindexa
6. persiste el nuevo indice en `.chroma/`

Nota: la validacion actual es por conteo de chunks, no por hash de contenido.

---

## 5) Consulta RAG

### `_collect_sources(retrieved_docs)`

Recorre documentos recuperados y arma una lista unica de IDs de seccion, excluyendo `__NO_SECTION_ID__`.

### `_build_context(retrieved_docs)`

Genera bloques de contexto con este formato:

```text
[politica_gastos.md | GAS-2.1, GAS-2.3]
<contenido del chunk>
```

### `ask(question: str) -> dict[str, Any]`

Flujo:

1. obtiene retriever con `k=4`
2. recupera chunks relevantes
3. calcula:
   - `sources` (IDs)
   - `snippets` (hasta 3 fragmentos cortos)
   - `context` (texto para el prompt)
4. llama `ChatOpenAI(model="gpt-5.2", temperature=0)`
5. aplica prompt con reglas:
   - responder solo con contexto recuperado
   - si no hay evidencia: `"No encuentro esa informacion en las politicas disponibles."`
   - cerrar con linea `Fuentes: ...`
6. devuelve:
   - `answer`
   - `sources`
   - `snippets`

---

## 6) Contrato de salida para UI

`app.py` consume este contrato:

```python
{
  "answer": str,
  "sources": list[str],
  "snippets": list[str],
}
```

- `answer` se muestra como respuesta principal
- `sources` se renderiza como lista de IDs
- `snippets` muestra evidencia recuperada para trazabilidad

---

## 7) Fortalezas del MVP

- simple y explicable en pocos minutos
- separacion clara entre indexado y consulta
- citas por IDs de seccion
- politica anti-alucinacion en prompt
- persistencia local del vector store

---

## 8) Riesgos actuales (importante para demo)

1. `Fuentes:` en `answer` la genera el LLM, por lo que podria no coincidir siempre con `sources`.
2. la deteccion de cambios del indice es solo por cantidad de chunks.
3. no hay umbral de relevancia; con preguntas ambiguas puede recuperar contexto debil.

---

## 9) Mejoras simples recomendadas

1. generar `Fuentes:` desde Python usando `sources` (determinista)
2. aplicar regla objetiva cuando `sources` quede vacio
3. permitir `force_reindex` o usar hash de archivos de `data/`
4. parametrizar modelo LLM por variable de entorno

Estas mejoras mantienen el MVP simple y aumentan robustez.

---

## 10) Guion corto para presentacion

1. "Tomamos politicas Markdown con IDs como `[GAS-2.3]`."
2. "Indexamos por secciones en Chroma y recuperamos los 4 chunks mas relevantes."
3. "El modelo responde solo con ese contexto y mostramos fuentes y fragmentos."
4. "Si no hay evidencia suficiente, responde que no encuentra la informacion."
