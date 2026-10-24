"""Pede uma sugestão de instrução ou de descrição da ferramenta.

O AgentCore lê a avaliação online do período e devolve um texto. O script
imprime a sugestão. Não grava o prompt nem a descrição.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import boto3
from botocore.config import Config

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from tjsp_cjsg.recommend import prompt_recommendation, tool_recommendation  # noqa: E402
from tjsp_cjsg.schema import GATEWAY_TOOL_NAME, TOOL_DESCRIPTION  # noqa: E402

PROMPT_PATH = ROOT / "agent" / "system_prompt.txt"
_TERMINAL = {"COMPLETED", "FAILED", "DELETING"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Pede uma otimização ao AgentCore.")
    parser.add_argument("--type", choices=("prompt", "ferramenta"), required=True)
    parser.add_argument("--online-evaluation-arn", required=True)
    parser.add_argument("--evaluator-arn", default="")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--wait", action="store_true")
    args = parser.parse_args()
    if args.type == "prompt" and not args.evaluator_arn:
        parser.error("A otimização do prompt precisa de --evaluator-arn.")
    if args.days < 1:
        parser.error("O período precisa ter pelo menos um dia.")

    end = datetime.now(timezone.utc)
    start = end - timedelta(days=args.days)
    if args.type == "prompt":
        kind = "prompt"
        config = prompt_recommendation(
            PROMPT_PATH.read_text(encoding="utf-8").strip(),
            args.online_evaluation_arn,
            args.evaluator_arn,
            start,
            end,
        )
    else:
        kind = "tool"
        config = tool_recommendation(
            GATEWAY_TOOL_NAME,
            TOOL_DESCRIPTION,
            args.online_evaluation_arn,
            start,
            end,
        )

    client = boto3.client(
        "bedrock-agentcore",
        region_name=args.region,
        config=Config(retries={"total_max_attempts": 3, "mode": "adaptive"}),
    )
    started = client.start_recommendation(
        name=_job_name(kind),
        clientToken=str(uuid.uuid4()),
        description="Sugestão a partir das consultas pontuadas. Não entra no ar sozinha.",
        **config,
    )
    recommendation_id = started["recommendationId"]
    sys.stdout.write(f"{recommendation_id} {started['status']}\n")
    if not args.wait:
        return
    result = _wait(client, recommendation_id)
    sys.stdout.write(json.dumps(result.get("recommendationResult") or {}, ensure_ascii=False, default=str))
    sys.stdout.write("\n")
    if result["status"] != "COMPLETED":
        raise SystemExit(1)


def _job_name(kind: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%m%d%H%M")
    prefix = "tjsp-prompt" if kind == "prompt" else "tjsp-tool"
    return f"{prefix}-{stamp}-{uuid.uuid4().hex[:4]}"


def _wait(client, recommendation_id: str) -> dict:
    deadline = time.monotonic() + 20 * 60
    while True:
        result = client.get_recommendation(recommendationId=recommendation_id)
        if result["status"] in _TERMINAL or time.monotonic() >= deadline:
            return result
        time.sleep(15)


if __name__ == "__main__":
    main()
