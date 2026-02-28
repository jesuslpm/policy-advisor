from __future__ import annotations

"""Modulo RAG de PolicyAdvisor.

Implementa carga de politicas Markdown, indexado en Chroma y consulta con LLM
usando contexto recuperado y trazabilidad por IDs de seccion.
"""

import re
import shutil
from pathlib import Path
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

DATA_DIR = Path("data")
CHROMA_DIR = Path(".chroma")
COLLECTION_NAME = "policy_docs"
NO_SECTION_ID = "__NO_SECTION_ID__"

_VECTORSTORE: Chroma | None = None


def _extract_section_ids(text: str) -> list[str]:
    """Extrae IDs de seccion con formato `ABC-1` o `ABC-1.2` desde un texto.

    Devuelve una lista sin duplicados y preservando el orden de aparicion.
    """
    ids = re.findall(r"\[([A-Z]{3}-\d+(?:\.\d+)?)\]", text)
    deduped: list[str] = []
    for section_id in ids:
        if section_id not in deduped:
            deduped.append(section_id)
    return deduped


def _split_markdown_by_heading(content: str) -> list[str]:
    """Divide contenido Markdown en chunks usando headings (`#`) como frontera."""
    chunks: list[str] = []
    current_lines: list[str] = []
    for line in content.splitlines():
        if line.startswith("#") and current_lines:
            chunks.append("\n".join(current_lines).strip())
            current_lines = [line]
        else:
            current_lines.append(line)
    if current_lines:
        chunks.append("\n".join(current_lines).strip())
    return [chunk for chunk in chunks if chunk]


def _load_documents() -> list[Document]:
    """Carga `data/*.md`, genera chunks y crea documentos LangChain con metadatos.

    Metadatos por chunk:
    - `documento`: nombre del archivo origen
    - `chunk`: indice de chunk dentro del documento
    - `section_ids`: IDs extraidos o `NO_SECTION_ID` si no hay
    """
    docs: list[Document] = []
    for path in sorted(DATA_DIR.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        chunks = _split_markdown_by_heading(content)
        for idx, chunk in enumerate(chunks):
            section_ids = _extract_section_ids(chunk)
            if not section_ids:
                section_ids = [NO_SECTION_ID]
            docs.append(
                Document(
                    page_content=chunk,
                    metadata={
                        "documento": path.name,
                        "chunk": idx,
                        "section_ids": section_ids,
                    },
                )
            )
    return docs


def build_index() -> Chroma:
    """Construye o reutiliza el indice vectorial persistido en `.chroma/`.

    Si existe un indice con la misma cantidad esperada de chunks, lo reutiliza;
    en caso contrario, elimina el indice local y lo reconstruye.
    """
    global _VECTORSTORE
    if _VECTORSTORE is not None:
        return _VECTORSTORE

    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    docs = _load_documents()
    expected_count = len(docs)

    if CHROMA_DIR.exists():
        vectorstore = Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=str(CHROMA_DIR),
        )
        current_count = vectorstore._collection.count()
        if current_count == expected_count and current_count > 0:
            _VECTORSTORE = vectorstore
            return _VECTORSTORE
        shutil.rmtree(CHROMA_DIR)

    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    _VECTORSTORE = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=str(CHROMA_DIR),
    )
    return _VECTORSTORE


def _collect_sources(retrieved_docs: list[Document]) -> list[str]:
    """Obtiene IDs de seccion unicos a partir de los documentos recuperados."""
    ids: list[str] = []
    for doc in retrieved_docs:
        for section_id in doc.metadata.get("section_ids", []):
            if section_id == NO_SECTION_ID:
                continue
            if section_id not in ids:
                ids.append(section_id)
    return ids


def _build_context(retrieved_docs: list[Document]) -> str:
    """Construye el bloque de contexto enviado al LLM con fuente por chunk."""
    blocks: list[str] = []
    for doc in retrieved_docs:
        source = doc.metadata.get("documento", "desconocido")
        raw_ids = [section_id for section_id in doc.metadata.get("section_ids", []) if section_id != NO_SECTION_ID]
        ids = ", ".join(raw_ids) or "sin-id"
        blocks.append(f"[{source} | {ids}]\n{doc.page_content}")
    return "\n\n".join(blocks)


def ask(question: str) -> dict[str, Any]:
    """Responde una pregunta usando RAG y devuelve respuesta con trazabilidad.

    Retorna un diccionario con:
    - `answer`: respuesta generada por el LLM
    - `sources`: IDs de seccion recuperados
    - `snippets`: fragmentos cortos del contexto recuperado
    """
    vectorstore = build_index()
    retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
    retrieved_docs = retriever.invoke(question)

    sources = _collect_sources(retrieved_docs)
    snippets = [doc.page_content.strip().replace("\n", " ")[:220] for doc in retrieved_docs[:3]]
    context = _build_context(retrieved_docs)

    llm = ChatOpenAI(model="gpt-5.2", temperature=0)
    prompt_template = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                """Eres un asistente de politicas internas llamado Policy Advisor.
Responde solo usando el contexto recuperado.
Si no hay evidencia suficiente, responde exactamente:
"No encuentro esa informacion en las politicas disponibles."
Al final incluye una linea con formato:
Fuentes: [ID1], [ID2]
Si no hay fuentes, usa:
Fuentes: sin evidencia""",
            ),
            (
                "human",
                """Pregunta:
{question}

Contexto:
{context}""",
            ),
        ]
    )
    prompt_messages = prompt_template.format_messages(question=question, context=context)
    llm_response = llm.invoke(prompt_messages).content

    if not isinstance(llm_response, str):
        llm_response = str(llm_response)

    return {
        "answer": llm_response.strip(),
        "sources": sources,
        "snippets": snippets,
    }
