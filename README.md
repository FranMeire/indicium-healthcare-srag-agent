# Agente de Inteligência Epidemiológica (SRAG) — v2.0

Prova de Conceito (PoC) desenvolvida para a **Certificação Artificial Intelligence Engineer pela Indicium AI**. A solução implementa um agente autônomo baseado em **LangGraph** capaz de consultar microdados reais de internações por Síndrome Respiratória Aguda Grave (SRAG) do **Open DATASUS**, calcular indicadores epidemiológicos críticos, gerar visualizações temporais de 30 dias e 12 meses e cruzar os números com boletins e notícias em tempo real.

## Arquitetura da Solução

O diagrama conceitual completo está disponível em [`docs/arquitetura.pdf`](docs/arquitetura.pdf).

* **Orquestrador (`src/agent/graph.py`):** Agente ReAct construído com LangGraph que coordena o planejamento, a execução das ferramentas e a síntese do relatório com citação obrigatória de fontes.
* **LLM (`Ollama / Qwen 2.5` com suporte multi-provedor para `Gemini` e `Groq`):** Modelo de linguagem responsável por interpretar os indicadores estruturados, correlacionar evidências externas e redigir o relatório técnico.
* **Ferramentas (`src/tools/`):**
  * `get_srag_metrics`: Executa consultas SQL no banco SQLite considerando apenas datas completas de notificação para calcular as 4 métricas obrigatórias.
  * `generate_srag_charts`: Gera os gráficos diário (últimos 30 dias completos) e mensal (últimos 12 meses completos) com Matplotlib/Seaborn.
  * `search_srag_news`: Consulta notícias e boletins epidemiológicos recentes (InfoGripe/Fiocruz, Ministério da Saúde) via **Tavily Search API**, com retentativas (*retries*), tratamento de falhas e *fallback* automático de busca.

## Tratamento de Dados e Conformidade (LGPD)

Os microdados brutos históricos de **2024 e 2025** (`INFLUD24` + `INFLUD25`, totalizando **604.434 registros válidos**) foram unificados e processados pelo pipeline `src/etl/preprocess.py` consultando o Dicionário de Dados oficial do SIVEP-Gripe ([`docs/Dicionario_de_Dados_SRAG_Hospitalizado_19.09.2022.pdf`](docs/Dicionario_de_Dados_SRAG_Hospitalizado_19.09.2022.pdf)):

* **Anonimização (Minimização de Dados Sensíveis):** Exclusão na ingestão de colunas identificáveis (CPF, nome do paciente, nome da mãe, CEP, telefone e data de nascimento exata).
* **Tratamento de Códigos Ignorados:** Valores preenchidos com código `9` ("Ignorado" no dicionário DATASUS) foram convertidos para `NaN` e excluídos dos denominadores para evitar distorções nas taxas de mortalidade, UTI e vacinação.
* **Integridade Temporal (Filtro de Corte Parcial):** Detecção e exclusão automática do último dia parcial de coleta do arquivo DATASUS, evitando quedas artificiais na taxa de aumento de casos nos últimos 30 dias.
* **Definição das Métricas:**
  * **Taxa de aumento de casos:** Variação percentual entre os últimos 30 dias completos da base e os 30 dias imediatamente anteriores.
  * **Taxa de mortalidade:** Óbitos por SRAG (`EVOLUCAO = 2`) divididos pelo total de casos com evolução conhecida (`EVOLUCAO IN (1, 2, 3)`) nos últimos 12 meses.
  * **Taxa de ocupação de UTI:** Internados em UTI (`UTI = 1`) divididos pelo total de registros válidos (`UTI IN (1, 2)`) nos últimos 12 meses.
  * **Taxa de vacinação:** Pacientes imunizados contra Influenza (`VACINA = 1`) ou COVID-19 (`VACINA_COV = 1`) entre os registros com status vacinal válido nos últimos 12 meses.

## Governança, Observabilidade e Guardrails

* **Guardrails de Entrada e Saída (`src/agent/guardrails.py`):** Validação contra *prompt injection* ou tentativa de consulta de dados pessoais (LGPD) na entrada, além da inserção obrigatória de aviso de governança clínica na saída.
* **Auditoria em Tempo Real (`outputs/audit_log.jsonl`):** Registro estruturado em JSONL com identificador único por execução (`run_id` UUID) e timestamp UTC, rastreando em tempo real o prompt inicial, validações, chamadas e retornos das ferramentas, respostas intermediárias do LLM e encerramento garantido (`RUN_FINISHED` com status `SUCCESS` ou `ERROR`).

## Estrutura do Projeto

```text
indicium-healthcare-srag-agent/
├── data/
│   ├── raw/                  # CSVs originais do Open DATASUS 2024 e 2025 (ignorado no Git)
│   └── processed/            # Banco SQLite unificado (ignorado no Git)
├── docs/
│   ├── arquitetura.pdf       # Diagrama conceitual da arquitetura
│   └── Dicionario_de_Dados_SRAG_Hospitalizado_19.09.2022.pdf
├── outputs/
│   ├── charts/               # Gráficos gerados (30 dias completos e 12 meses)
│   ├── audit_log.jsonl       # Log de auditoria em tempo real com run_id
│   └── relatorio_srag.md     # Relatório epidemiológico gerado com citações
├── src/
│   ├── agent/
│   │   ├── graph.py          # Orquestrador LangGraph
│   │   └── guardrails.py     # Guardrails de entrada e saída
│   ├── etl/
│   │   └── preprocess.py     # Pipeline ETL (2024 + 2025) e anonimização LGPD
│   ├── tools/
│   │   ├── charts_tool.py    # Geração dos 2 gráficos com filtro de dia parcial
│   │   ├── metrics_tool.py   # Cálculo das 4 métricas via SQL
│   │   └── news_tool.py      # Busca resiliente de notícias com retries e fallback
│   └── main.py               # Ponto de entrada e auditoria em tempo real
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Como Executar

1. **Clonar o repositório e instalar dependências:**
   ```bash
   git clone https://github.com
   cd indicium-healthcare-srag-agent
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configurar variáveis de ambiente e modelo:**
   * Copie `.env.example` para `.env` e adicione sua `TAVILY_API_KEY`.
   * Certifique-se de ter o Ollama rodando localmente com o modelo `qwen2.5:3b` (`ollama pull qwen2.5:3b`), ou configure `GOOGLE_API_KEY` / `GROQ_API_KEY`.

3. **Executar o ETL e o Agente:**
   ```bash
   python -m src.etl.preprocess
   python -m src.main
   ```
