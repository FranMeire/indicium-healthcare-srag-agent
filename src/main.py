import json
import os
import traceback
import uuid
from datetime import datetime, timezone
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from src.agent.graph import build_srag_agent
from src.agent.guardrails import apply_output_guardrails, validate_input_query

load_dotenv(override=True)

AUDIT_LOG_PATH = "outputs/audit_log.jsonl"


def write_realtime_audit(run_id: str, event_type: str, payload: dict) -> None:
    """Grava eventos de governança em tempo real no arquivo JSONL com identificador único."""
    os.makedirs(os.path.dirname(AUDIT_LOG_PATH), exist_ok=True)
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "event": event_type,
        "data": payload,
    }
    with open(AUDIT_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        f.flush()


def run_pipeline():
    run_id = str(uuid.uuid4())
    status = "FAILED"
    error_detail = None

    user_prompt = (
        "Gere o relatório epidemiológico completo de SRAG com as 4 métricas principais, "
        "os gráficos de 30 dias e 12 meses e a análise contextualizada com notícias e boletins atuais, "
        "citando todas as fontes e links."
    )

    write_realtime_audit(run_id, "RUN_STARTED", {"raw_prompt": user_prompt})
    print(f"[RUN {run_id}] 1. Validando Guardrails de entrada...")

    try:
        safe_prompt = validate_input_query(user_prompt)
        write_realtime_audit(run_id, "INPUT_VALIDATED", {"safe_prompt": safe_prompt})

        print(f"[RUN {run_id}] 2. Executando Agente Orquestrador LangGraph em tempo real...")
        agent = build_srag_agent()

        final_raw_report = ""

        # Stream passo a passo para auditar LLM, Tool Calls e Tool Results em tempo real
        for step in agent.stream(
            {"messages": [HumanMessage(content=safe_prompt)]},
            stream_mode="updates",
        ):
            for node_name, node_output in step.items():
                messages = node_output.get("messages", [])
                for msg in messages:
                    if isinstance(msg, AIMessage):
                        if msg.tool_calls:
                            for tc in msg.tool_calls:
                                write_realtime_audit(
                                    run_id,
                                    "TOOL_CALL",
                                    {
                                        "node": node_name,
                                        "tool_name": tc.get("name"),
                                        "tool_args": tc.get("args"),
                                        "tool_call_id": tc.get("id"),
                                    },
                                )
                        if msg.content:
                            final_raw_report = msg.content
                            write_realtime_audit(
                                run_id,
                                "LLM_RESPONSE",
                                {
                                    "node": node_name,
                                    "content": msg.content,
                                },
                            )

                    elif isinstance(msg, ToolMessage):
                        write_realtime_audit(
                            run_id,
                            "TOOL_RESULT",
                            {
                                "node": node_name,
                                "tool_name": msg.name,
                                "tool_call_id": msg.tool_call_id,
                                "output": msg.content,
                            },
                        )

        if not final_raw_report:
            raise RuntimeError("O agente encerrou a execução sem produzir conteúdo final de relatório.")

        final_report = apply_output_guardrails(final_raw_report)

        os.makedirs("outputs", exist_ok=True)
        report_path = "outputs/relatorio_srag.md"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(final_report)

        status = "SUCCESS"
        write_realtime_audit(
            run_id,
            "REPORT_GENERATED",
            {
                "output_path": report_path,
                "report_length_chars": len(final_report),
            },
        )
        print(f"[RUN {run_id}] 3. Sucesso! Relatório salvo em: {report_path}")

    except Exception as exc:
        status = "ERROR"
        error_detail = f"{type(exc).__name__}: {exc}"
        write_realtime_audit(
            run_id,
            "RUN_ERROR",
            {
                "error": error_detail,
                "traceback": traceback.format_exc(),
            },
        )
        print(f"[RUN {run_id}] ERRO durante a execução: {error_detail}")
        raise

    finally:
        # Garante que TODA execução tenha um registro explícito de encerramento no JSONL
        write_realtime_audit(
            run_id,
            "RUN_FINISHED",
            {
                "status": status,
                "error": error_detail,
            },
        )
        print(f"[RUN {run_id}] Auditoria finalizada com status '{status}' em {AUDIT_LOG_PATH}")


if __name__ == "__main__":
    run_pipeline()
