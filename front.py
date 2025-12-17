# front_streamlit_corrigido.py

import os
import shutil
import streamlit as st

import app
from app import analisar_pdf, gerar_relatorio, PASTA_PDFS, PDF_SAIDA

# =========================
# CONFIG STREAMLIT
# =========================

st.set_page_config(
    page_title="Relatório de Fluxos",
    layout="wide"
)

st.title("📊 Relatório de Fluxos - Quiz Ambiental")

# =========================
# CONFIGURAÇÕES DO FLUXO
# =========================

st.header("⚙️ Configurações do Fluxo")

inicio_fluxo = st.text_input(
    "Texto que define o INÍCIO do fluxo",
    value="depois eu te digo"
)

fim_fluxo = st.text_input(
    "Texto que define o FIM do fluxo",
    value="parabens, voce acertou"
)

st.divider()

# =========================
# UPLOAD DE PDFs
# =========================

st.header("1️⃣ Enviar arquivos PDF")

uploaded_files = st.file_uploader(
    "Selecione um ou mais arquivos PDF",
    type=["pdf"],
    accept_multiple_files=True
)

if uploaded_files:
    os.makedirs(PASTA_PDFS, exist_ok=True)

    for file in uploaded_files:
        caminho = os.path.join(PASTA_PDFS, file.name)
        with open(caminho, "wb") as f:
            f.write(file.read())

    st.success(f"{len(uploaded_files)} arquivo(s) enviado(s) com sucesso.")

st.divider()

# =========================
# PROCESSAMENTO
# =========================

st.header("2️⃣ Processar PDFs")

if st.button("▶️ Processar e gerar relatório"):

    # Atualiza variáveis globais do backend
    app.INICIO_FLUXO = inicio_fluxo.lower().strip()
    app.FIM_FLUXO = fim_fluxo.lower().strip()

    if not os.path.exists(PASTA_PDFS) or not os.listdir(PASTA_PDFS):
        st.warning("Nenhum PDF encontrado para processamento.")
    else:
        resultados = []

        with st.spinner("Processando PDFs..."):
            for arquivo in os.listdir(PASTA_PDFS):
                if arquivo.lower().endswith(".pdf"):
                    caminho = os.path.join(PASTA_PDFS, arquivo)
                    resultados.append(analisar_pdf(caminho))

            gerar_relatorio(resultados)

        st.success("Relatório gerado com sucesso!")

        # =========================
        # RESULTADOS
        # =========================

        st.header("3️⃣ Resultados")

        tabela = []
        for d in resultados:
            tabela.append({
                "Nome": d["nome"],
                "Arquivo": d["arquivo"],
                "Início": d["inicio"].strftime("%d/%m/%Y %H:%M") if d["inicio"] else "-",
                "Finalizou": d["finalizou"],
                "Fim": d["fim"].strftime("%d/%m/%Y %H:%M") if d["fim"] else "-",
            })

        st.dataframe(tabela, width="stretch")

        # =========================
        # DOWNLOAD DO PDF
        # =========================

        if os.path.exists(PDF_SAIDA):
            with open(PDF_SAIDA, "rb") as pdf_file:
                st.download_button(
                    label="📥 Baixar relatório PDF",
                    data=pdf_file,
                    file_name=PDF_SAIDA,
                    mime="application/pdf"
                )

st.divider()

# =========================
# LIMPEZA
# =========================

st.header("🧹 Limpeza")

if st.button("Excluir PDFs enviados"):
    if os.path.exists(PASTA_PDFS):
        shutil.rmtree(PASTA_PDFS)
        os.makedirs(PASTA_PDFS, exist_ok=True)
        st.success("PDFs removidos com sucesso.")
    else:
        st.info("Nenhuma pasta para limpar.")
