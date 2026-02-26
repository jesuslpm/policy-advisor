# PolicyAdvisor – Revisión y explicación de `rag.py`

Este documento explica el diseño y funcionamiento del módulo `rag.py` (LangChain + RAG), y señala mejoras recomendadas para que la demo sea estable, trazable y "anti‑alucinación".

---

# 1. Objetivo del módulo

El módulo `rag.py` implementa el núcleo de PolicyAdvisor:

- Carga políticas desde `data/*.md`
- Divide los documentos en chunks (por headings Markdown)
- Indexa esos chunks en un vector store local (Chroma en `.chroma/`)
- Responde preguntas usando recuperación semántica (RAG)
- Devuelve:
  - `answer`: texto del LLM (incluye línea “Fuentes: …”)
  - `sources`: lista de IDs de secciones recuperadas
  - `snippets`: fragmentos cortos de contexto recuperado

---

# 2. Estructura del archivo y funciones

## 2.1 Constantes y estado global

- `DATA_DIR = Path("data")`
- `CHROMA_DIR = Path(".chroma")`
- `COLLECTION_NAME = "policy_docs"`
- `_VECTORSTORE`: cache global del vector store para no reconstruirlo en cada llamada.

Esto permite que Streamlit o un proceso largo reutilicen el índice en memoria.

---

## 2.2 `_extract_section_ids(text: str) -> list[str]`

Busca IDs como `[GAS-2.3]`, `[VAC-1.2]`, `[COM-3.1]` con regex.

Características:

- Requiere exactamente 3 letras mayúsculas (GAS/VAC/COM).
- Captura formatos como `COM-2` y `COM-2.1`.
- Deduplica preservando orden.

Esto es clave para poder citar secciones de forma trazable.

---

## 2.3 `_split_markdown_by_heading(content: str)`

Divide el Markdown en chunks cuando encuentra una línea que empieza por `#`.

Ventajas:

- Mantiene coherencia semántica por sección.
- Produce chunks razonablemente pequeños para RAG.

Posible mejora:

- Ajustar tamaño máximo de chunk si en el futuro crecen los documentos.

---

## 2.4 `_load_documents()`

Flujo:

1. Lee todos los `.md` en `data/`.
2. Divide cada documento por headings.
3. Para cada chunk crea un `Document` con:
   - `page_content`
   - `metadata`:
     - `documento`: nombre del archivo
     - `chunk`: índice
     - `section_ids`: IDs encontrados en ese chunk

Esto permite recuperar contexto + fuente de manera limpia.

---

## 2.5 `build_index()`

Construye o reutiliza el índice vectorial:

1. Si `_VECTORSTORE` ya existe → reutiliza.
2. Si `.chroma/` ya existe → intenta cargar colección.
3. Si no existe índice → carga documentos y crea uno nuevo.

Ventaja:

- Muy rápido tras el primer indexado.

Limitación:

- No detecta cambios en los `.md` automáticamente.

---

## 2.6 `ask(question: str)`

Flujo completo:

1. Recupera `k=4` chunks relevantes.

2. Extrae IDs de sección (`sources`).

3. Construye contexto textual con:

   ```
   [politica_gastos.md | GAS-2.1, GAS-2.3]
   <texto del chunk>
   ```

4. Llama al LLM con instrucciones:
   - Responder solo con el contexto.
   - No inventar información.
   - Si no hay evidencia suficiente, responder exactamente:
     "No encuentro esa informacion en las politicas disponibles."
   - Añadir línea "Fuentes: ..." al final.

5. Devuelve:
   - `answer`
   - `sources`
   - `snippets`

---

# 3. Qué está bien

- Diseño minimalista y claro.
- IDs de sección preservados correctamente.
- Vector store persistente.
- Temperatura 0 para reducir creatividad.
- Separación razonable entre indexado y consulta.

Es un MVP correcto y funcional.

---

# 4. Mejoras recomendadas para una demo sólida

## 4.1 Fuentes determinísticas (muy importante)

Actualmente el LLM genera la línea "Fuentes:".

Riesgo:

- Puede inventar IDs.
- Puede formatear distinto.

Recomendación:

- Generar la línea "Fuentes:" desde Python usando la lista `sources`.
- No delegar esa parte crítica al modelo.

Esto elimina riesgo de alucinación en la parte más visible.

---

## 4.2 Heurística objetiva de "sin evidencia"

El modelo decide si hay evidencia suficiente.

Mejora recomendada:

- Si `sources` está vacío → responder directamente con mensaje estándar.
- Opcional: usar umbral de score de similitud.

Esto refuerza la regla anti‑alucinación.

---

## 4.3 Reindexación controlada

Problema:

- Si cambias `data/*.md`, el índice no se reconstruye.

Soluciones simples:

- Documentar que se debe borrar `.chroma/` si cambian políticas.
- Añadir flag `force_reindex`.

---

## 4.4 Parametrización de modelos

Recomendado:

- Especificar modelo de embeddings explícitamente.
- Permitir configurar modelo LLM vía variable de entorno.

Ejemplo:

```python
OpenAIEmbeddings(model="text-embedding-3-small")
```

---

# 5. Checklist previo a la demo

Antes del miércoles:

1. Probar:
   - Gasto 120€ sin recibo
   - Gasto 40€ sin recibo
   - Vacaciones 2 días
   - Vacaciones 7 días

2. Verificar que las fuentes coinciden con las secciones correctas.
3. Confirmar que responde "No encuentro..." si preguntas algo fuera de las políticas.
4. Confirmar que el índice no se reconstruye en cada pregunta.

---

# 6. Conclusión

El código es un MVP correcto para PolicyAdvisor.

Con tres ajustes pequeños:

- Fuentes determinísticas
- Regla objetiva de falta de evidencia
- Control de reindexación

La demo pasa de "funciona" a "robusta y profesional".
