# indicators.py
import pandas as pd

def calculate_justiceiro_signals(df: pd.DataFrame) -> pd.DataFrame:
    if len(df) < 35:
        return df

    # --- PARÂMETROS JUSTICEIRO ---
    ma_fast_period = 3   
    ma_slow_period = 13  
    signal_period = 4    
    volume_sma_period = 20

    # --- PARÂMETROS SUPORTE / RESISTÊNCIA ---
    sr_period = 30 # Lê o teto e chão das últimas 30 velas (aprox 7 horas de histórico)

    # 1. Cálculo das Médias Móveis (SMA)
    df['smaFast'] = df['close'].rolling(window=ma_fast_period).mean()
    df['smaSlow'] = df['close'].rolling(window=ma_slow_period).mean()
    
    # 2. Diferencial (Buffers)
    df['buffer1'] = df['smaFast'] - df['smaSlow']
    weights = list(range(1, signal_period + 1)) 
    sum_weights = sum(weights)
    df['buffer2'] = df['buffer1'].rolling(window=signal_period).apply(
        lambda x: (x * weights).sum() / sum_weights, raw=True
    )
    
    # 3. Filtro de Volume
    df['vol_sma'] = df['volume'].rolling(window=volume_sma_period).mean()

    # 4. SUPORTE E RESISTÊNCIA DINÂMICOS (Mapeado do Lua)
    # Encontra as máximas e mínimas deslocadas em 1 para não usar o candle atual fechando
    df['res_30'] = df['high'].rolling(window=sr_period).max().shift(1)
    df['sup_30'] = df['low'].rolling(window=sr_period).min().shift(1)

    # 5. FILTRO MATEMÁTICO: DISTÂNCIA PARA O TETO
    # Qual a % de distância do preço atual para a resistência mais forte?
    df['dist_to_res'] = (df['res_30'] - df['close']) / df['close']

    # 6. SINAIS E BLOQUEIOS
    buy_cond = (df['buffer1'] > df['buffer2']) & (df['buffer1'].shift(1) < df['buffer2'].shift(1))
    vol_cond = (df['volume'] > df['vol_sma'] * 1.2)
    
    # A REGRA DE OURO: Só permite comprar se houver pelo menos 1.5% de espaço livre para subir
    sr_cond = df['dist_to_res'] >= 0.015

    # O Sinal final exige TUDO alinhado
    df['buy_signal'] = buy_cond & vol_cond & sr_cond 
    
    df['sell_signal'] = (df['buffer1'] < df['buffer2']) & (df['buffer1'].shift(1) > df['buffer2'].shift(1))

    return df