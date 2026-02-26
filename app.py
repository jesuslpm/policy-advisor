import streamlit as st

from rag import ask, build_index

st.set_page_config(page_title="PolicyAdvisor", layout="centered")
st.title("PolicyAdvisor")
st.caption("Asistente IA sobre politicas internas")

with st.spinner("Inicializando indice..."):
    build_index()

question = st.text_input("Pregunta", placeholder="Ej: Necesito ticket para un gasto de 80 EUR?")

if question:
    with st.spinner("Consultando politicas..."):
        result = ask(question)

    st.subheader("Respuesta")
    st.write(result["answer"])

    st.subheader("Fuentes")
    if result["sources"]:
        st.write(", ".join(f"[{source}]" for source in result["sources"]))
    else:
        st.write("Sin evidencia")

    st.subheader("Fragmentos recuperados")
    snippets = result["snippets"][:3]
    if snippets:
        for snippet in snippets:
            st.write(f"- {snippet}")
    else:
        st.write("No se recuperaron fragmentos.")
