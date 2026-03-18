# 🐺 Terminal Justiceiro 2025 (Modo Sniper)

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.31+-red.svg)
![Binance](https://img.shields.io/badge/Exchange-Binance_Spot-yellow.svg)

Um bot de trading automatizado desenvolvido em Python para operar o par **SHIB/USDT** na Binance Spot. Originalmente um bot de Alta Frequência (Scalping), o Justiceiro 2025 foi re-arquitetado para o **Modo Sniper**, operando no tempo gráfico de 15 minutos com filtros dinâmicos de contexto de mercado.

## 🎯 Arquitetura de Decisão (A Estratégia)

O motor do bot não atira às cegas. Para uma ordem de compra ser executada, 3 camadas de segurança precisam ser validadas simultaneamente:

1. **O Gatilho (Indicador Justiceiro):** Cruzamento da Média Móvel Rápida (SMA 3) sobre a Média Lenta (SMA 13), utilizando cálculo de buffers e WMA.
2. **A Confirmação (Filtro de Volume):** O volume da vela atual deve ser pelo menos 20% superior à média móvel de volume dos últimos 20 períodos.
3. **A Regra de Ouro (Filtro de Suporte/Resistência):** O bot rastreia as máximas e mínimas das últimas 30 velas. Ele **bloqueia** qualquer compra se o preço atual estiver a menos de 1.5% de distância do Teto (Resistência), evitando compras em topos.

## 💰 Gestão de Risco e Lucro

O gerenciamento financeiro foi projetado considerando as taxas Taker (0.1% C / 0.1% V) da Binance Spot:
* **Trailing Stop Dinâmico:** Ativa ao atingir **+1.4%** de lucro e persegue o preço a uma distância de **0.2%**. Garante um lucro líquido mínimo de +1.0% (já descontando taxas) e permite ganhos infinitos em grandes ralis de alta.
* **Hard Stop Loss:** Fixado em **-3.0%**. Oferece "respiro" para a volatilidade natural da moeda bater em suportes e voltar a subir sem acionar saídas prematuras.
* **Mão Fixa:** Operações configuradas para tamanho fixo (Ex: $3.00 USDT) via `TRADE_SIZE_USDT`.

## 🛠️ Tecnologias Utilizadas
* **[Streamlit](https://streamlit.io/):** Frontend e motor assíncrono rodando em loop na interface.
* **[CCXT](https://docs.ccxt.com/):** Comunicação direta, segura e de baixa latência com a API da Binance.
* **[Pandas](https://pandas.pydata.org/):** Cálculo de indicadores de forma nativa e ultra-rápida.
* **[Plotly](https://plotly.com/):** Renderização de gráficos Candlestick em tempo real com linhas dinâmicas de S/R e alvos.

## 🚀 Como Executar o Projeto

**1. Instale as dependências:**
```bash
pip install -r requirements.txt
2. Configure as Variáveis de Ambiente:
Crie um arquivo .env na raiz do projeto com as suas credenciais reais da Binance (Certifique-se de que a permissão de Saque/Withdrawal esteja desativada na API por segurança):

Plaintext
BINANCE_API_KEY=sua_chave_aqui
BINANCE_API_SECRET=seu_secret_aqui
3. Inicie o Terminal:

Bash
streamlit run app.py
📂 Estrutura de Arquivos
app.py: O coração da aplicação (Frontend UI + Loop de Execução e Gestão de Posição).

config.py: Central de controle de variáveis, chaves e parâmetros de gestão de risco.

indicators.py: Cérebro matemático. Processa os dataframes e devolve sinais booleanos.

historico_trades.json: Banco de dados local para persistência de operações.

⚠️ Aviso de Risco: Este software é um projeto de automação experimental. O uso em contas reais com dinheiro real é de inteira responsabilidade do operador. O mercado de criptomoedas é altamente volátil.