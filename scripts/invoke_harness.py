"""Invoca o harness já implantado e imprime a resposta em texto."""

from __future__ import annotations

import argparse
import sys
import uuid

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError


def invoke(harness_arn: str, question: str, session_id: str, region: str) -> str:
    client = boto3.client(
        "bedrock-agentcore",
        region_name=region,
        config=Config(
            retries={"total_max_attempts": 3, "mode": "adaptive"},
            connect_timeout=5,
            read_timeout=300,
        ),
    )
    response = client.invoke_harness(
        harnessArn=harness_arn,
        runtimeSessionId=session_id,
        messages=[{"role": "user", "content": [{"text": question}]}],
    )
    parts: list[str] = []
    for event in response["stream"]:
        delta = event.get("contentBlockDelta", {}).get("delta", {})
        if "text" in delta:
            parts.append(delta["text"])
        error = event.get("validationException") or event.get("internalServerException")
        if error:
            raise RuntimeError(str(error))
    return "".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(description="Pergunta ao harness de jurisprudência do TJSP.")
    parser.add_argument("--harness-arn", required=True)
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--session-id", default="")
    parser.add_argument("question")
    args = parser.parse_args()
    session_id = args.session_id or str(uuid.uuid4())
    try:
        sys.stdout.write(invoke(args.harness_arn, args.question, session_id, args.region))
        sys.stdout.write("\n")
        return 0
    except (ClientError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
