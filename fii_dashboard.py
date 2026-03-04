
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Dashboard FIIs", layout="wide")

st.title("📊 Planejador de FIIs - Meta de Renda Mensal")

# --- CONFIGURAÇÕES ---
st.sidebar.header("Configurações")

meta = st.sidebar.number_input("Meta de renda por fundo (R$)", value=50.0, step=5.0)
aporte_mensal = st.sidebar.number_input("Valor disponível mensal (R$)", value=1000.0, step=100.0)

st.sidebar.markdown("---")
st.sidebar.write("Distribuição automática:")
dia8 = aporte_mensal * 0.30
dia10 = aporte_mensal * 0.40
dia12 = aporte_mensal * 0.30

st.sidebar.write(f"Dia 8: R$ {dia8:.2f}")
st.sidebar.write(f"Dia 10: R$ {dia10:.2f}")
st.sidebar.write(f"Dia 12: R$ {dia12:.2f}")

# --- DADOS INICIAIS ---
dados = {
    "Fundo": ["ALZR11","BTHF11","HGLG11","KNCR11","KNRI11",
              "MXRF11","PSEC11","VGHF11","XPML11","SNEL11"],
    "Cotas": [70,147,5,1,5,571,21,300,8,0],
    "Dividendo por cota": [0.78,0.09,1.10,1.00,0.90,0.10,0.09,0.09,0.92,0.08],
    "Preço da cota": [0.0]*10
}

df = pd.DataFrame(dados)

st.subheader("📋 Carteira (edite cotas e preços)")

df = st.data_editor(df, num_rows="fixed")

# --- CÁLCULOS ---
df["Renda Atual"] = df["Cotas"] * df["Dividendo por cota"]
df["Falta (R$)"] = (meta - df["Renda Atual"]).clip(lower=0)
df["Cotas Necessárias"] = df.apply(
    lambda row: row["Falta (R$)"]/row["Dividendo por cota"] 
    if row["Dividendo por cota"] > 0 else 0,
    axis=1
)

df["Valor Necessário (R$)"] = df["Cotas Necessárias"] * df["Preço da cota"]

# Ordenação por prioridade
df_ordenado = df.sort_values("Falta (R$)", ascending=False)

st.dataframe(df_ordenado, use_container_width=True)

# --- SUGESTÃO DE COMPRA ---
st.subheader("🎯 Sugestão de Compra")

fundos_prioritarios = df_ordenado[df_ordenado["Falta (R$)"] > 0]

if not fundos_prioritarios.empty:
    top3 = fundos_prioritarios.head(3)

    st.write("Fundos mais prioritários:")
    st.write(top3[["Fundo","Falta (R$)"]])

    st.write("Distribuição sugerida do aporte:")

    if aporte_mensal <= 600:
        st.write(f"Comprar principalmente: {top3.iloc[0]['Fundo']}")

    elif aporte_mensal <= 1200:
        st.write(f"Dividir entre: {top3.iloc[0]['Fundo']} e {top3.iloc[1]['Fundo']}")

    else:
        st.write(f"Dividir entre: {top3.iloc[0]['Fundo']}, {top3.iloc[1]['Fundo']} e {top3.iloc[2]['Fundo']}")
else:
    st.success("Todos os fundos já atingiram a meta de renda! 🎉")

# --- RESUMO ---
st.subheader("📈 Resumo Geral")

renda_total = df["Renda Atual"].sum()

st.metric("Renda mensal total estimada", f"R$ {renda_total:.2f}")
