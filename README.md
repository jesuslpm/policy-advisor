# PolicyAdvisor
Asistente IA para politicas empresariales con LangChain + RAG.

## Requisitos
- Windows PowerShell
- `uv` instalado
- Variable de entorno `OPENAI_API_KEY`

## Setup (Windows + uv)
```powershell
uv sync
```

Configura la API key:
```powershell
$env:OPENAI_API_KEY="tu_api_key"
```

## Ejecutar UI (Streamlit)
```powershell
uv run streamlit run app.py
```

## Estructura minima
- `data/*.md`: politicas fuente
- `rag.py`: indexado (`build_index`) y consulta (`ask`)
- `app.py`: UI Streamlit simple
