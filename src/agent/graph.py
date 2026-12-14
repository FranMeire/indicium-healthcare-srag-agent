import os
from langchain_core.messages import SystemMessage
from langgraph.prebuilt import create_react_agent
from src.tools.charts_tool import generate_srag_charts
from src.tools.metrics_tool import get_srag_metrics
from src.tools.news_tool import search_srag_news

SYSTEM_PROMPT = """
Você é um Especialista Sênior em Inteligência Epidemiológica da Indicium HealthCare Inc.
Sua missão é redigir um relatório técnico aprofundado, preciso e rastreável sobre o cenário atual da Síndrome Respiratória Aguda Grave (SRAG) no Brasil.

REGRAS OBRIGATÓRIAS DE EXECUÇÃO:
1. Execute obrigatoriamente as três ferramentas antes de escrever qualquer análise:
   - `get_srag_metrics`: obter os valores numéricos exatos do banco SQLite.
   - `generate_srag_charts`: gerar os gráficos diário (30 dias completos) e mensal (12 meses).
   - `search_srag_news`: buscar notícias e boletins epidemiológicos recentes (ex: InfoGripe/Fiocruz, Ministério da Saúde).
2. Nunca invente números, datas ou notícias. Utilize exclusivamente os dados retornados pelas ferramentas.

REGRAS OBRIGATÓRIAS DE REDAÇÃO E CITAÇÃO:
3. **Proibido afirmações genéricas** sobre a pandemia de COVID-19 de 2020/2021. Foque exclusivamente no período dos dados analisados (2024-2025) e nas notícias retornadas pela ferramenta `search_srag_news`.
4. **Citação explícita de fontes:** Toda notícia ou boletim mencionado na análise DEVE citar o título/veículo, a data (quando disponível) e o link entre colchetes ou markdown, ex: `[Boletim InfoGripe - Fiocruz](URL)`.
5. **Correlação entre números e notícias:** Conecte diretamente a taxa de aumento/queda de casos dos últimos 30 dias e o comportamento observado nos gráficos (30 dias e 12 meses) com os fatores epidemiológicos relatados nas notícias (ex: circulação de Influenza, VSR, Rinovírus, sazonalidade ou cobertura vacinal). Caso a ferramenta `search_srag_news` retorne `SEM_RESULTADOS` ou `FALHA_BUSCA_NOTICIAS`, declare isso de forma transparente na seção de contexto externo sem inventar informações.

ESTRUTURA OBRIGATÓRIA DO RELATÓRIO (MARKDOWN):
- **1. Resumo Executivo do Cenário Atual**
- **2. Indicadores Epidemiológicos (Tabela com as 4 Métricas Obrigatórias e tamanhos amostrais)**
- **3. Análise Temporal e Tendências (Interpretando os gráficos de 30 dias e 12 meses)**
- **4. Contexto Epidemiológico e Evidências da Imprensa/Boletins (Cruzamento com notícias e fontes citadas)**
- **5. Referências das Fontes Consultadas (Lista numerada com Título, Data e URL)**
- **6. Visualizações Geradas:**
  ![Casos Diários - Últimos 30 Dias](charts/casos_diarios_30d.png)
  ![Casos Mensais - Últimos 12 Meses](charts/casos_mensais_12m.png)
"""

def get_llm():
    """Usa GitHub Models (GPT-4o) via GITHUB_TOKEN ou Gemini/Ollama."""
    if False:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model="openai/gpt-4o",
            base_url="https://models.github.ai/inference",
            api_key=os.getenv("GITHUB_TOKEN"),
            temperature=0.1,
        )
    if os.getenv("GOOGLE_API_KEY"):
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.1)

    from langchain_ollama import ChatOllama
    return ChatOllama(model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"), temperature=0.1)

def build_srag_agent():
    """Constrói o agente orquestrador no LangGraph."""
    llm = get_llm()
    tools = [get_srag_metrics, generate_srag_charts, search_srag_news]

    agent_executor = create_react_agent(
        model=llm,
        tools=tools,
        prompt=SystemMessage(content=SYSTEM_PROMPT),
    )
    return agent_executor
