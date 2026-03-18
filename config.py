# config.py
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("BINANCE_API_KEY")
API_SECRET = os.getenv("BINANCE_API_SECRET")

# Configurações Operacionais
SYMBOL = "SHIB/USDT"
TIMEFRAME = '15m'      # Tempo gráfico de 15 minutos (Sniper)
TRADE_SIZE_USDT = 3.0  # Mão fixa de $3
TESTNET = False        # False para operar na conta real

# --- GESTÃO DE RISCO DE EMERGÊNCIA (O RESPIRO) ---
STOP_LOSS_PCT = 0.03   # 3.0% de perda máxima (Respiro longo para não ser estopado à toa)

# --- TRAILING STOP DINÂMICO (ALVO: 1% LÍQUIDO) ---
# Ativação (1.4%) - Recuo (0.2%) = 1.2% Bruto. 
# 1.2% Bruto - 0.2% (Taxas Binance) = 1.0% de Lucro Líquido Limpo garantido.
ACTIVATION_TRAILING_PCT = 0.014  
TRAILING_STOP_PCT = 0.002