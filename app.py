# app_relatorio_fluxo.py

import os
import re
import unicodedata
import logging
from datetime import datetime
from typing import List, Dict

import pdfplumber
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors

# =========================
# LOGGING
# =========================

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("processamento_fluxos.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

log = logging.getLogger(__name__)

# =========================
# CONFIGURAÇÕES
# =========================

INICIO_FLUXO = "depois eu te digo"
FIM_FLUXO = "parabens, voce acertou"

PASTA_PDFS = "pdfs"
PDF_SAIDA = "relatorio_fluxos.pdf"

MESES_PT = {
    "janeiro": "01",
    "fevereiro": "02",
    "março": "03",
    "abril": "04",
    "maio": "05",
    "junho": "06",
    "julho": "07",
    "agosto": "08",
    "setembro": "09",
    "outubro": "10",
    "novembro": "11",
    "dezembro": "12",
}

# =========================
# NORMALIZAÇÃO
# =========================

def normalizar_texto(txt: str) -> str:
    original = txt
    txt = unicodedata.normalize("NFKD", txt)
    txt = txt.encode("ascii", "ignore").decode("ascii")
    txt = re.sub(r"\s+", " ", txt)
    txt = txt.lower().strip()
    log.debug(f"NORMALIZAÇÃO | Original: {original[:80]} | Normalizado: {txt[:80]}")
    return txt

# =========================
# EXTRAÇÃO DE BLOCOS
# =========================

def extrair_blocos(pdf_path: str) -> List[Dict]:
    log.info(f"LENDO PDF: {pdf_path}")
    blocos = []

    with pdfplumber.open(pdf_path) as pdf:
        texto = "\n".join(page.extract_text() or "" for page in pdf.pages)

    linhas = texto.split("\n")
    atual = None

    for linha in linhas:
        linha = linha.strip()

        if linha.startswith("Mensagem de:"):
            if atual:
                log.debug(f"BLOCO FINALIZADO: {atual['remetente']} | Data: {atual['datahora']}")
                blocos.append(atual)

            remetente = linha.replace("Mensagem de:", "").strip()
            atual = {
                "remetente": remetente,
                "mensagem": "",
                "datahora": None
            }
            log.debug(f"NOVO BLOCO | Remetente: {remetente}")

        elif linha.startswith("Data/Hora:") and atual:
            data_txt = linha.replace("Data/Hora:", "").strip().lower()
            log.debug(f"TENTANDO PARSE DATA: {data_txt}")

            m = re.search(
                r"(\d{1,2}) de (\w+) de (\d{4}) às (\d{2}:\d{2})",
                data_txt
            )

            if m:
                dia, mes_txt, ano, hora = m.groups()
                mes = MESES_PT.get(mes_txt)

                if mes:
                    data_formatada = f"{dia}/{mes}/{ano} {hora}"
                    atual["datahora"] = datetime.strptime(
                        data_formatada, "%d/%m/%Y %H:%M"
                    )
                    log.debug(f"DATA OK: {atual['datahora']}")
                else:
                    log.warning(f"MÊS NÃO RECONHECIDO: {mes_txt}")
            else:
                log.warning(f"DATA NÃO CASOU REGEX: {data_txt}")

        else:
            if atual:
                atual["mensagem"] += " " + linha

    if atual:
        blocos.append(atual)

    log.info(f"TOTAL DE BLOCOS EXTRAÍDOS: {len(blocos)}")
    return blocos

# =========================
# ANÁLISE DO PDF
# =========================

def analisar_pdf(pdf_path: str) -> Dict:
    blocos = extrair_blocos(pdf_path)

    nome = None
    inicio = None
    fim = None

    for idx, b in enumerate(blocos, start=1):
        remetente = b["remetente"]
        msg_norm = normalizar_texto(b["mensagem"])

        log.debug(f"BLOCO {idx} | Remetente: {remetente}")
        log.debug(f"BLOCO {idx} | Data: {b['datahora']}")
        log.debug(f"BLOCO {idx} | Texto: {msg_norm[:120]}")

        if not nome and remetente.lower() != "eu":
            nome = remetente
            log.info(f"NOME IDENTIFICADO: {nome}")

        if not inicio:
            log.debug(f"COMPARANDO INÍCIO: '{INICIO_FLUXO}'")
            if INICIO_FLUXO in msg_norm:
                inicio = b["datahora"]
                log.info(f"INÍCIO DETECTADO EM: {inicio}")

        if not fim:
            log.debug(f"COMPARANDO FIM: '{FIM_FLUXO}'")
            if FIM_FLUXO in msg_norm:
                fim = b["datahora"]
                log.info(f"FIM DETECTADO EM: {fim}")

    return {
        "arquivo": os.path.basename(pdf_path),
        "nome": nome or "Não identificado",
        "inicio": inicio,
        "fim": fim,
        "finalizou": "SIM" if fim else "NÃO",
    }

# =========================
# RELATÓRIO PDF
# =========================

def gerar_relatorio(dados: List[Dict]):
    log.info("GERANDO RELATÓRIO PDF")
    doc = SimpleDocTemplate(PDF_SAIDA, pagesize=A4)
    styles = getSampleStyleSheet()
    elementos = []

    elementos.append(Paragraph("Relatório de Fluxos - Quiz Ambiental", styles["Title"]))
    elementos.append(Spacer(1, 12))

    tabela_dados = [[
        "Nome", "Arquivo", "Início do Fluxo", "Finalizou", "Horário de Finalização"
    ]]

    for d in dados:
        tabela_dados.append([
            d["nome"],
            d["arquivo"],
            d["inicio"].strftime("%d/%m/%Y %H:%M") if d["inicio"] else "-",
            d["finalizou"],
            d["fim"].strftime("%d/%m/%Y %H:%M") if d["fim"] else "-",
        ])

    tabela = Table(tabela_dados, repeatRows=1)
    tabela.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
    ]))

    elementos.append(tabela)
    doc.build(elementos)

    log.info(f"RELATÓRIO GERADO: {PDF_SAIDA}")

# =========================
# MAIN
# =========================

if __name__ == "__main__":
    resultados = []

    for arquivo in os.listdir(PASTA_PDFS):
        if arquivo.lower().endswith(".pdf"):
            caminho = os.path.join(PASTA_PDFS, arquivo)
            log.info(f"PROCESSANDO ARQUIVO: {arquivo}")
            resultados.append(analisar_pdf(caminho))

    gerar_relatorio(resultados)
    log.info("PROCESSAMENTO FINALIZADO")
