# app.py
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import config
from indicators import calculate_justiceiro_signals
import ccxt
import time
from dotenv import load_dotenv, find_dotenv
import os
import json
from pathlib import Path
from streamlit_autorefresh import st_autorefresh

load_dotenv(find_dotenv())

st.set_page_config(page_title="Terminal Sniper J25", layout="wide", page_icon="🐺")

HISTORICO_FILE = "historico_trades.json"

def carregar_historico():
    if os.path.exists(HISTORICO_FILE):
        with open(HISTORICO_FILE, "r") as f:
            return json.load(f)
    return []

def salvar_trade_no_json(tipo_movimento, qtd, preco):
    historico = carregar_historico()
    
    # Calcula o valor exato real da transação (Quantidade * Preço)
    valor_real_usdt = round(float(qtd) * float(preco), 4)
    
    novo_trade = {
        "data": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
        "movimento": tipo_movimento, 
        "quantidade": qtd,
        "preco_unidade": preco,
        "total_usdt": valor_real_usdt  # Agora reflete os centavos exatos de lucro/perda
    }
    historico.append(novo_trade)
    with open(HISTORICO_FILE, "w") as f:
        json.dump(historico, f, indent=4)
    return historico

def recuperar_estado_do_json():
    historico = carregar_historico()
    if historico:
        ultimo_trade = historico[-1]
        if ultimo_trade["movimento"] == "USDT/SHIBAINU":
            return True, ultimo_trade["preco_unidade"]
    return False, 0.0

# --- ESTADO ---
if 'running' not in st.session_state:
    st.session_state.running = False
if 'historico' not in st.session_state:
    st.session_state.historico = carregar_historico()
if 'em_posicao' not in st.session_state or 'preco_entrada' not in st.session_state:
    posicao, preco = recuperar_estado_do_json()
    st.session_state.em_posicao = posicao
    st.session_state.preco_entrada = preco
if 'high_water_mark' not in st.session_state:
    st.session_state.high_water_mark = 0.0 

# Atualiza a página a cada 5 segundos para não pesar o timeframe longo
if st.session_state.running:
    st_autorefresh(interval=5000, limit=None, key="bot_refresh")

@st.cache_resource
def init_exchange():
    exchange = ccxt.binance({
        'apiKey': os.getenv("BINANCE_API_KEY"),
        'secret': os.getenv("BINANCE_API_SECRET"),
        'enableRateLimit': True,
        'options': {'defaultType': 'spot'}
    })
    if config.TESTNET:
        exchange.set_sandbox_mode(True)
    return exchange

exchange = init_exchange()

def truncate_amount(symbol, amount):
    try:
        if not exchange.markets:
            exchange.load_markets()
        return float(exchange.amount_to_precision(symbol, amount))
    except:
        return float(f"{amount:.6f}"[:-1])

def obter_saldo_moeda(moeda_base="SHIB"):
    try:
        balance = exchange.fetch_balance()
        return balance[moeda_base]['free']
    except Exception as e:
        st.error(f"Erro ao ler saldo: {e}")
        return 0.0

def enviar_ordem_real(tipo, qtd, preco_atual):
    if tipo == "BUY" and st.session_state.em_posicao:
        return None
        
    try:
        if tipo == "BUY":
            res = exchange.create_market_buy_order(config.SYMBOL, qtd)
            movimento = "USDT/SHIBAINU"
            st.session_state.em_posicao = True 
        else:
            res = exchange.create_market_sell_order(config.SYMBOL, qtd)
            movimento = "SHIBAINU/USDT"
            st.session_state.em_posicao = False 
        
        st.session_state.historico = salvar_trade_no_json(movimento, qtd, preco_atual)
        st.toast(f"✅ Operação: {movimento}", icon="💰")
        return res
    except Exception as e:
        st.error(f"Erro na Binance: {e}")
        return None

# --- INTERFACE ---
st.title("🐺 Terminal Justiceiro 2025 (Modo Sniper 15m)")

with st.sidebar:
    st.header("⚙️ Controle")
    if not st.session_state.running:
        if st.button("▶️ INICIAR BOT", use_container_width=True, type="primary"):
            st.session_state.running = True
            st.rerun()
    else:
        if st.button("🛑 PARAR BOT", use_container_width=True):
            st.session_state.running = False
            st.rerun()
    
    st.markdown(f"Status: **{'🟢 EXECUTANDO' if st.session_state.running else '🔴 PARADO'}**")
    st.divider()

    if st.session_state.em_posicao:
        if st.button("🚨 ZERAR POSIÇÃO AGORA", use_container_width=True, type="primary"):
            last_price = exchange.fetch_ticker(config.SYMBOL)['last']
            moeda_base = config.SYMBOL.split('/')[0] # Pega "SHIB" do "SHIB/USDT"
            saldo_real = obter_saldo_moeda(moeda_base)
            qtd_venda = truncate_amount(config.SYMBOL, saldo_real)
            
            if enviar_ordem_real("SELL", qtd_venda, last_price):
                st.session_state.em_posicao = False
                st.session_state.preco_entrada = 0.0
                st.session_state.high_water_mark = 0.0
                st.rerun()
    
    st.divider()
    if st.button("🗑️ Limpar Histórico", use_container_width=True):
        st.session_state.historico = []
        with open(HISTORICO_FILE, "w") as f: json.dump([], f)
        st.rerun()

# --- LÓGICA PRINCIPAL ---
if st.session_state.running and exchange:
    try:
        bars = exchange.fetch_ohlcv(config.SYMBOL, timeframe=config.TIMEFRAME, limit=100)
        df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df = calculate_justiceiro_signals(df)
        
        last_row = df.iloc[-1]
        current_price = last_row['close']
        qtd_shiba = truncate_amount(config.SYMBOL, config.TRADE_SIZE_USDT / current_price)

        c1, c2, c3 = st.columns(3)
        c1.metric("Preço SHIB", f"{current_price:.8f}")
        
        if st.session_state.em_posicao:
            if current_price > st.session_state.high_water_mark:
                st.session_state.high_water_mark = current_price

            lucro_atual = ((current_price - st.session_state.preco_entrada) / st.session_state.preco_entrada) * 100
            c2.metric("Entrada", f"{st.session_state.preco_entrada:.8f}")
            c3.metric("Resultado Atual", f"{lucro_atual:.2f}%", delta=f"{lucro_atual:.2f}%")
        else:
            c2.metric("Distância da Resistência", f"{(last_row['dist_to_res']*100):.2f}%")
            
            # Status inteligente avisando o porquê não compra
            if last_row['dist_to_res'] < 0.015:
                c3.metric("Status", "BLOQUEADO (Perto do Teto)")
            else:
                c3.metric("Status", "Aguardando SINAL")

        # --- LÓGICA DE EXECUÇÃO ---
        if not st.session_state.em_posicao:
            if last_row['buy_signal']:
                sucesso = enviar_ordem_real("BUY", qtd_shiba, current_price)
                if sucesso:
                    st.session_state.em_posicao = True
                    st.session_state.preco_entrada = current_price
                    st.session_state.high_water_mark = current_price
        else:
            lucro_percentual = (current_price - st.session_state.preco_entrada) / st.session_state.preco_entrada
            
            moeda_base = config.SYMBOL.split('/')[0]
            saldo_real = obter_saldo_moeda(moeda_base)
            qtd_venda_real = truncate_amount(config.SYMBOL, saldo_real)
            
            # Trailing Stop
            if lucro_percentual >= config.ACTIVATION_TRAILING_PCT:
                stop_price = st.session_state.high_water_mark * (1 - config.TRAILING_STOP_PCT)
                if current_price <= stop_price:
                    enviar_ordem_real("SELL", qtd_venda_real, current_price)
                    st.session_state.em_posicao = False
                    st.session_state.preco_entrada = 0.0
                    st.session_state.high_water_mark = 0.0

            # Hard Stop Loss
            sl_price = st.session_state.preco_entrada * (1 - config.STOP_LOSS_PCT)
            if current_price <= sl_price:
                enviar_ordem_real("SELL", qtd_venda_real, current_price)
                st.session_state.em_posicao = False
                st.session_state.preco_entrada = 0.0
                st.session_state.high_water_mark = 0.0

        # --- GRÁFICO ---
        if not df.empty:
            fig = go.Figure(data=[go.Candlestick(
                x=df['timestamp'], open=df['open'], high=df['high'], low=df['low'], close=df['close']
            )])
            
            # Linhas de Suporte e Resistência
            fig.add_trace(go.Scatter(x=df['timestamp'], y=df['res_30'], name="Resistência (Teto)", line=dict(color='#ff4d4d', width=2, dash='dot')))
            fig.add_trace(go.Scatter(x=df['timestamp'], y=df['sup_30'], name="Suporte (Chão)", line=dict(color='#00e676', width=2, dash='dot')))
            
            if st.session_state.em_posicao:
                fig.add_hline(y=st.session_state.preco_entrada, line_dash="dash", line_color="blue", annotation_text="Entrada")
                sl_line = st.session_state.preco_entrada * (1 - config.STOP_LOSS_PCT)
                fig.add_hline(y=sl_line, line_dash="dash", line_color="red", annotation_text="Stop 3%")

            fig.update_layout(
                template="plotly_dark", height=500, margin=dict(l=0, r=0, t=10, b=0),
                yaxis=dict(tickformat=".8f", fixedrange=False), xaxis=dict(rangeslider=dict(visible=False))
            )
            st.plotly_chart(fig, width='stretch', key="graf_principal")

        # --- EXIBIÇÃO HISTÓRICO ---
        st.subheader("📜 Histórico de Trades")
        if st.session_state.historico:
            df_hist = pd.DataFrame(st.session_state.historico)
            
            # Formatação profissional para evitar números do tipo "6.09e-06"
            df_hist['preco_unidade'] = df_hist['preco_unidade'].apply(lambda x: f"{x:.8f}")
            df_hist['total_usdt'] = df_hist['total_usdt'].apply(lambda x: f"${x:.2f}")
            df_hist['quantidade'] = df_hist['quantidade'].apply(lambda x: f"{x:,.1f}")
            
            st.dataframe(
                df_hist[['data', 'movimento', 'quantidade', 'preco_unidade', 'total_usdt']].tail(10), 
                width='stretch',
                hide_index=True
            )
        else:
            st.info("Aguardando o primeiro trade real.")

    except Exception as e:
        st.error(f"Erro: {e}")
        st.session_state.running = False