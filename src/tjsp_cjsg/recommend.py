"""Monta o pedido de otimização do AgentCore.

A sugestão lê os traços já pontuados pela avaliação online. O texto sugerido
não substitui o prompt nem a descrição da ferramenta.
"""

from __future__ import annotations

from datetime import datetime


def prompt_recommendation(
    prompt: str,
    online_arn: str,
    evaluator_arn: str,
    start: datetime,
    end: datetime,
) -> dict:
    return {
        "type": "SYSTEM_PROMPT_RECOMMENDATION",
        "recommendationConfig": {
            "systemPromptRecommendationConfig": {
                "systemPrompt": {"text": prompt},
                "agentTraces": {"onlineEvaluation": _window(online_arn, start, end)},
                "evaluationConfig": {"evaluators": [{"evaluatorArn": evaluator_arn}]},
            }
        },
    }


def tool_recommendation(
    tool_name: str,
    description: str,
    online_arn: str,
    start: datetime,
    end: datetime,
) -> dict:
    return {
        "type": "TOOL_DESCRIPTION_RECOMMENDATION",
        "recommendationConfig": {
            "toolDescriptionRecommendationConfig": {
                "toolDescription": {
                    "toolDescriptionText": {
                        "tools": [
                            {
                                "toolName": tool_name,
                                "toolDescription": {"text": description},
                            }
                        ]
                    }
                },
                "agentTraces": {"onlineEvaluation": _window(online_arn, start, end)},
            }
        },
    }


def _window(online_arn: str, start: datetime, end: datetime) -> dict:
    return {
        "onlineEvaluationConfigArn": online_arn,
        "startTime": start,
        "endTime": end,
    }
