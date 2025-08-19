import streamlit as st


# --- Título do aplicativo ---
st.title("📈 Análise de Ações com IA")
st.write("Insira o ticker de uma ação para obter cotações, notícias em português e uma análise de sentimento feita pela IA.")

# --- Entrada do usuário ---
import yfinance as yf
from duckduckgo_search import DDGS
from anthropic import Anthropic
import pandas as pd
from datetime import datetime

# --- Configurações ---
# A chave da API do Claude deve ser definida como uma variável de ambiente ou hardcoded para protótipos.
# A melhor prática é usar st.secrets para aplicativos em produção.
# No entanto, para este exemplo, estamos usando secrets do Streamlit.
# Configure sua chave em .streamlit/secrets.toml ou nas configurações do Streamlit Cloud.

# Verifica se a chave está nos secrets, senão usa uma variável de ambiente
try:
    ANTHROPIC_API_KEY = st.secrets["ANTHROPIC_API_KEY"]
except:
    import os
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    if not ANTHROPIC_API_KEY:
        st.error("Por favor, configure sua chave da API da Anthropic em st.secrets ou como variável de ambiente.")
        st.stop()

# Instancia o cliente da API do Claude
client = Anthropic(api_key=ANTHROPIC_API_KEY)

# --- Título do aplicativo ---
st.title("Análise de Ações com IA")
st.write("Insira o ticker de uma ação para obter cotações, notícias e uma análise de sentimento feita pela IA.")

# --- Entrada do usuário ---
ticker_simbolo = st.text_input("Insira o ticker da ação (ex: AAPL, MSFT, PETR4.SA)", "AAPL").upper()

if st.button("Analisar"):
    if not ticker_simbolo:
        st.warning("Por favor, insira o ticker de uma ação.")
    else:
        st.info(f"Analisando dados para {ticker_simbolo}...")

        # --- Coleta de dados ---
        try:
            # Dados do Yahoo Finance
            acao = yf.Ticker(ticker_simbolo)
            hist_data = acao.history(period="1mo")
            
            if hist_data.empty:
                st.error(f"Não foi possível encontrar dados para o ticker: {ticker_simbolo}")
            else:
                cotacao_atual = hist_data["Close"].iloc[-1]
                st.success("Dados de cotação obtidos com sucesso!")

                # Exibe a cotação atual
                st.subheader(f"Cotação Atual de {ticker_simbolo}")
                st.metric(label="Preço de Fechamento", value=f"US$ {cotacao_atual:.2f}")

                # Exibe o gráfico de 1 mês
                st.subheader("Histórico de Preço (Último Mês)")
                st.line_chart(hist_data["Close"])

                # Notícias do DuckDuckGo
                st.subheader("Notícias Recentes")
                noticias_texto = ""
                
                try:
                    # Tenta obter informações da empresa para busca de notícias
                    info_empresa = acao.info
                    nome_empresa = info_empresa.get('longName', ticker_simbolo)
                    
                    with DDGS() as ddgs:
                        keywords = f"{nome_empresa} ações bolsa notícias"
                        noticias_ddg = list(ddgs.news(
                            keywords=keywords, 
                            region='br-pt',  # Região Brasil-Português para notícias em português
                            safesearch='moderate', 
                            timelimit='7d', 
                            max_results=5
                        ))
                    
                    if noticias_ddg:
                        for i, noticia in enumerate(noticias_ddg):
                            st.write(f"**{noticia['title']}**")
                            # Tratamento mais seguro da data
                            try:
                                if isinstance(noticia.get('date'), int):
                                    data_formatada = datetime.fromtimestamp(noticia['date']).strftime('%Y-%m-%d %H:%M')
                                else:
                                    data_formatada = str(noticia.get('date', 'Data não disponível'))
                            except:
                                data_formatada = 'Data não disponível'
                            
                            st.write(f"Fonte: {noticia.get('source', 'Fonte não disponível')} | Publicado: {data_formatada}")
                            st.write(noticia.get('body', 'Conteúdo não disponível'))
                            st.markdown("---")
                            noticias_texto += f"Título: {noticia['title']}\nConteúdo: {noticia.get('body', '')}\n\n"
                    else:
                        st.warning("Nenhuma notícia recente encontrada.")
                        
                except Exception as e:
                    st.warning(f"Não foi possível obter notícias: {str(e)}")
                    # Continua mesmo sem notícias

                # --- Análise com IA ---
                st.subheader("Análise de Sentimento e Perspectivas (por Claude)")
                
                try:
                    # Prepara dados históricos de forma mais concisa
                    dados_historicos = hist_data['Close'].tail(10).to_string()
                    
                    prompt_ia = f"""
                    Você é um analista de mercado financeiro brasileiro. Sua tarefa é analisar o sentimento das notícias recentes e as cotações históricas para o ticker {ticker_simbolo} e fornecer uma análise de perspectivas futuras EM PORTUGUÊS BRASILEIRO.

                    **Dados de Cotação:**
                    Cotação de Fechamento atual: US$ {cotacao_atual:.2f}
                    Últimos 10 dias de cotação:
                    {dados_historicos}

                    **Notícias Recentes:**
                    {noticias_texto if noticias_texto else "Nenhuma notícia recente disponível."}

                    **Instruções para a Análise:**
                    Responda EXCLUSIVAMENTE em português brasileiro e forneça:
                    
                    1. **Sentimento do Mercado:** Com base nas informações disponíveis, determine o sentimento geral do mercado (otimista, pessimista ou neutro). Se houver notícias, cite exemplos específicos.
                    
                    2. **Análise Técnica:** Analise a tendência dos preços nos últimos dias, identificando se está em alta, baixa ou lateral.
                    
                    3. **Impacto das Notícias:** Se houver notícias disponíveis, explique como elas podem estar influenciando o preço da ação.
                    
                    4. **Perspectivas de Curto Prazo:** Forneça uma perspectiva para os próximos dias/semanas baseada na análise.
                    
                    5. **Disclaimer:** Sempre termine mencionando que esta é uma análise informativa e não constitui recomendação de investimento.
                    
                    Use linguagem clara e acessível em português brasileiro. Seja objetivo e estruture a resposta com títulos claros.
                    """
                    
                    message = client.messages.create(
                        model="claude-3-5-sonnet-20241022",
                        max_tokens=1000,
                        messages=[
                            {"role": "user", "content": prompt_ia}
                        ]
                    )
                    st.write(message.content[0].text)
                    
                except Exception as e:
                    st.error(f"Erro ao gerar a análise com a IA: {e}")

        except Exception as e:
            st.error(f"Erro ao obter dados para o ticker {ticker_simbolo}: {e}")
            st.write("Verifique se o ticker está correto e tente novamente.")
