import streamlit as st
import pandas as pd
import yfinance as yf
import numpy as np
import requests
from bs4 import BeautifulSoup
import matplotlib.pyplot as plt

st.set_page_config(page_title="FII PRO Dashboard", layout="wide")

st.title("📊 FII PRO - Sistema Inteligente de Aporte")

# =====================================================
# FUNÇÃO PARA BUSCAR P/VP NO STATUS INVEST
# =====================================================

def buscar_pvp_statusinvest(ticker):
    try:
        url = f"https://statusinvest.com.br/fundos-imobiliarios/{ticker.lower()}"
        headers = {"User-Agent": "Mozilla/5.0"}

        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        indicadores = soup.find_all("strong")
        for tag in indicadores:
            if tag.get("title") == "Preço sobre Valor Patrimonial":
                return float(tag.text.replace(",", "."))
        return None
    except:
        return None

# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.header("⚙️ Configurações")

meta = st.sidebar.number_input("Meta de renda por fundo (R$)", value=50.0)
aporte_mensal = st.sidebar.number_input("Aporte mensal (R$)", value=1000.0)

taxa_crescimento = st.sidebar.slider("Crescimento anual estimado (%)", 0, 15, 6)
anos_projecao = st.sidebar.selectbox("Período de projeção", [1, 3, 5])

qtd_fundos_aporte = st.sidebar.selectbox(
    "Quantos FIIs deseja aportar este mês?",
    [1, 2, 3, 4],
    index=2
)

perfil = st.sidebar.selectbox(
    "Perfil de estratégia",
    ["🛡 Conservador", "⚖ Balanceado", "🚀 Agressivo", "🔥 PMCR"]
)

# =====================================================
# DADOS INICIAIS
# =====================================================

dados = {
    "Fundo": ["ALZR11","BTHF11","HGLG11","KNCR11","KNRI11",
              "MXRF11","PSEC11","VGHF11","XPML11","SNEL11"],
    "Cotas": [70,147,5,1,5,571,21,300,8,0],
    "Dividendo por cota": [0.78,0.09,1.10,1.00,0.90,0.10,0.09,0.09,0.92,0.08],
    "Preço da cota": [0.0]*10,
    "P/VP": [1.0]*10
}

df = pd.DataFrame(dados)

# =====================================================
# ATUALIZAR PREÇO AUTOMÁTICO
# =====================================================

if st.sidebar.checkbox("Atualizar preços automaticamente"):
    for i in range(len(df)):
        ticker = df.loc[i, "Fundo"] + ".SA"
        try:
            preco = yf.Ticker(ticker).history(period="1d")["Close"].iloc[-1]
            df.loc[i, "Preço da cota"] = round(preco, 2)
        except:
            pass

# =====================================================
# ATUALIZAR P/VP
# =====================================================

if st.sidebar.button("🔄 Atualizar P/VP automaticamente"):
    for i in range(len(df)):
        ticker = df.loc[i, "Fundo"]
        pvp = buscar_pvp_statusinvest(ticker)
        if pvp:
            df.loc[i, "P/VP"] = round(pvp, 2)
    st.sidebar.success("P/VP atualizado!")

# =====================================================
# EDIÇÃO
# =====================================================

st.subheader("📋 Carteira")
df = st.data_editor(df, num_rows="fixed")

# =====================================================
# CÁLCULOS
# =====================================================

df["Renda Atual"] = df["Cotas"] * df["Dividendo por cota"]
df["Yield Mensal (%)"] = (df["Dividendo por cota"] / df["Preço da cota"]) * 100
df["Falta Meta"] = (meta - df["Renda Atual"]).clip(lower=0)

renda_total = df["Renda Atual"].sum()
patrimonio_total = (df["Cotas"] * df["Preço da cota"]).sum()

# =====================================================
# ABAS
# =====================================================

aba1, aba2, aba3, aba4 = st.tabs(
    ["📊 Resumo", "📈 Projeção", "🤖 Reinvestimento", "🧠 Estratégia"]
)

# =====================================================
# ABA 1 - RESUMO
# =====================================================

with aba1:
    col1, col2 = st.columns(2)
    col1.metric("Renda mensal atual", f"R$ {renda_total:.2f}")
    col2.metric("Patrimônio atual", f"R$ {patrimonio_total:.2f}")

    fig, ax = plt.subplots(figsize=(4,4))
    ax.pie(df["Renda Atual"], labels=df["Fundo"], autopct="%1.1f%%")
    ax.set_title("Distribuição da Renda")
    plt.tight_layout()

    c1, c2, c3 = st.columns([1,2,1])
    with c2:
        st.pyplot(fig)

# =====================================================
# ABA 2 - PROJEÇÃO
# =====================================================

with aba2:
    meses = anos_projecao * 12
    patrimonio_proj = patrimonio_total

    historico = []

    for _ in range(meses):
        patrimonio_proj += aporte_mensal
        patrimonio_proj *= (1 + taxa_crescimento/100/12)
        historico.append(patrimonio_proj)

    fig2, ax2 = plt.subplots(figsize=(5,3))
    ax2.plot(historico)
    ax2.set_title("Crescimento do Patrimônio")
    plt.tight_layout()

    c1, c2, c3 = st.columns([1,2,1])
    with c2:
        st.pyplot(fig2)

# =====================================================
# ABA 3 - REINVESTIMENTO
# =====================================================

with aba3:
    patrimonio = patrimonio_total
    renda = renda_total
    historico_reinv = []

    for _ in range(meses):
        patrimonio += aporte_mensal + renda
        patrimonio *= (1 + taxa_crescimento/100/12)
        renda = patrimonio * (df["Yield Mensal (%)"].mean()/100)
        historico_reinv.append(patrimonio)

    fig3, ax3 = plt.subplots(figsize=(5,3))
    ax3.plot(historico_reinv)
    ax3.set_title("Crescimento com Reinvestimento")
    plt.tight_layout()

    c1, c2, c3 = st.columns([1,2,1])
    with c2:
        st.pyplot(fig3)

# =====================================================
# ABA 4 - ESTRATÉGIA INTELIGENTE
# =====================================================

with aba4:
    df_estrategia = df.copy()

    max_falta = df_estrategia["Falta Meta"].max() + 1

    if perfil == "🛡 Conservador":
        peso_pvp, peso_yield, peso_meta = 0.6, 0.2, 0.2
    elif perfil == "⚖ Balanceado":
        peso_pvp, peso_yield, peso_meta = 0.4, 0.3, 0.3
    elif perfil == "🚀 Agressivo":
        peso_pvp, peso_yield, peso_meta = 0.3, 0.5, 0.2
    else:  # 🔥 PMCR
        peso_pvp, peso_yield, peso_meta = 0.45, 0.35, 0.2

    df_estrategia["Score"] = (
        (1 / df_estrategia["P/VP"]) * peso_pvp +
        (df_estrategia["Yield Mensal (%)"] / 100) * peso_yield +
        (df_estrategia["Falta Meta"] / max_falta) * peso_meta
    )

    df_estrategia = df_estrategia.sort_values("Score", ascending=False)

    st.subheader("🏆 Ranking")

    ranking = df_estrategia[["Fundo","P/VP","Yield Mensal (%)","Score"]]
    st.dataframe(ranking, use_container_width=True)

    selecionados = df_estrategia.head(qtd_fundos_aporte)

    aporte_por_fundo = aporte_mensal / qtd_fundos_aporte
    compras = []

    for _, row in selecionados.iterrows():
        preco = row["Preço da cota"]
        if preco > 0:
            cotas = int(aporte_por_fundo // preco)
            compras.append({
                "Fundo": row["Fundo"],
                "Cotas sugeridas": cotas,
                "Valor investido": round(cotas * preco,2)
            })

    st.subheader("💰 Sugestão de Compra")
    st.dataframe(pd.DataFrame(compras), use_container_width=True)
