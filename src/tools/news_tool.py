import os
import time
from langchain_core.tools import tool
from tavily import TavilyClient


@tool
def search_srag_news(
    query: str = "Boletim InfoGripe Fiocruz SRAG casos internações Brasil 2025",
) -> str:
    """
    Busca notícias e boletins epidemiológicos sobre Síndrome Respiratória Aguda Grave (SRAG)
    com tratamento de falhas, retentativas e fallback de consulta.
    """
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key or "sua_chave" in api_key or "cole-sua-chave" in api_key:
        return "ERRO_CONFIGURACAO: TAVILY_API_KEY não configurada no ambiente (.env)."

    client = TavilyClient(api_key=api_key)

    # Estratégia em camadas: 1ª busca específica; 2ª busca ampliada (fallback)
    search_strategies = [
        {"query": query, "topic": "general", "search_depth": "advanced"},
        {
            "query": "Fiocruz InfoGripe aumento casos SRAG vírus respiratórios Brasil",
            "topic": "general",
            "search_depth": "basic",
        },
    ]

    last_error = None

    for attempt_idx, strategy in enumerate(search_strategies, start=1):
        for retry in range(2):  # Até 2 tentativas por estratégia
            try:
                response = client.search(
                    query=strategy["query"],
                    search_depth=strategy["search_depth"],
                    topic=strategy["topic"],
                    max_results=5,
                )
                results = response.get("results", [])

                if results:
                    articles = []
                    for i, item in enumerate(results, start=1):
                        title = item.get("title") or "Sem título"
                        url = item.get("url") or "URL não disponível"
                        pub_date = item.get("published_date") or "Data não informada"
                        content = (item.get("content") or "").strip()
                        articles.append(
                            f"[{i}] Título: {title}\n"
                            f"    Data: {pub_date}\n"
                            f"    Fonte/URL: {url}\n"
                            f"    Resumo: {content}\n"
                        )
                    return "\n".join(articles)

                break  # Sem resultados nesta estratégia, passa para o fallback

            except Exception as exc:
                last_error = str(exc)
                time.sleep(1.5)  # Espera breve antes de tentar novamente

    if last_error:
        return (
            f"FALHA_BUSCA_NOTICIAS: Não foi possível consultar a API de notícias após retentativas. "
            f"Detalhe técnico: {last_error}"
        )

    return (
        "SEM_RESULTADOS: Nenhuma notícia ou boletim epidemiológico relevante foi encontrado "
        f"para os termos pesquisados ('{query}')."
    )

