import os
import sqlite3
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from langchain_core.tools import tool

DB_PATH = "data/processed/srag.db"
CHARTS_DIR = "outputs/charts"

def get_last_complete_date(conn: sqlite3.Connection) -> datetime:
    """
    Retorna a última data completa de notificação, descartando o último dia
    registrado no banco caso represente uma coleta parcial (corte de arquivo).
    """
    df_last_days = pd.read_sql(
        """
        SELECT DT_NOTIFIC AS data, COUNT(*) AS casos
        FROM srag_casos
        GROUP BY DT_NOTIFIC
        ORDER BY DT_NOTIFIC DESC
        LIMIT 5;
        """,
        conn,
    )
    if len(df_last_days) >= 2:
        last_day_cases = df_last_days.iloc[0]["casos"]
        prev_days_avg = df_last_days.iloc[1:]["casos"].mean()
        # Se o último dia tiver menos de 50% da média dos dias anteriores, é parcial
        if last_day_cases < (prev_days_avg * 0.5):
            return datetime.strptime(df_last_days.iloc[1]["data"], "%Y-%m-%d")

    return datetime.strptime(df_last_days.iloc[0]["data"], "%Y-%m-%d")

@tool
def generate_srag_charts() -> str:
    """
    Gera os dois gráficos obrigatórios de SRAG (últimos 30 dias diário e últimos 12 meses mensal),
    excluindo dias parciais de coleta para evitar distorções.
    """
    os.makedirs(CHARTS_DIR, exist_ok=True)
    sns.set_theme(style="whitegrid")

    conn = sqlite3.connect(DB_PATH)
    ref_date = get_last_complete_date(conn)
    ref_date_str = ref_date.strftime("%Y-%m-%d")

    # Gráfico 1: Diário dos últimos 30 dias completos
    dt_30d = (ref_date - timedelta(days=30)).strftime("%Y-%m-%d")
    df_30d = pd.read_sql(
        f"""
        SELECT DT_NOTIFIC AS data, COUNT(*) AS casos
        FROM srag_casos
        WHERE DT_NOTIFIC > '{dt_30d}' AND DT_NOTIFIC <= '{ref_date_str}'
        GROUP BY DT_NOTIFIC
        ORDER BY DT_NOTIFIC;
        """,
        conn,
    )

    plt.figure(figsize=(10, 4.5))
    sns.lineplot(data=df_30d, x="data", y="casos", marker="o", color="#1f77b4", linewidth=2)
    plt.title(f"Casos Diários de SRAG - Últimos 30 Dias Completos (até {ref_date_str})", fontsize=13, fontweight="bold")
    plt.xlabel("Data de Notificação")
    plt.ylabel("Número de Casos")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    path_30d = os.path.join(CHARTS_DIR, "casos_diarios_30d.png")
    plt.savefig(path_30d, dpi=150)
    plt.close()

    # Gráfico 2: Mensal dos últimos 12 meses completos
    df_12m = pd.read_sql(
        f"""
        SELECT SUBSTR(DT_NOTIFIC, 1, 7) AS mes, COUNT(*) AS casos
        FROM srag_casos
        WHERE DT_NOTIFIC <= '{ref_date_str}'
        GROUP BY mes
        ORDER BY mes DESC
        LIMIT 12;
        """,
        conn,
    )
    df_12m = df_12m.sort_values("mes").reset_index(drop=True)

    plt.figure(figsize=(10, 4.5))
    sns.barplot(data=df_12m, x="mes", y="casos", color="#2b5c8f")
    plt.title(f"Casos Mensais de SRAG - Últimos 12 Meses (até {ref_date.strftime('%Y-%m')})", fontsize=13, fontweight="bold")
    plt.xlabel("Ano-Mês")
    plt.ylabel("Número de Casos")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    path_12m = os.path.join(CHARTS_DIR, "casos_mensais_12m.png")
    plt.savefig(path_12m, dpi=150)
    plt.close()

    conn.close()
    return (
        f"Gráficos gerados com sucesso até a última data completa ({ref_date_str}): "
        f"'{path_30d}' ({len(df_30d)} dias) e '{path_12m}' ({len(df_12m)} meses)."
    )

