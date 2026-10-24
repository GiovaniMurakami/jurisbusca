from datetime import datetime, timezone

from tjsp_cjsg.recommend import prompt_recommendation, tool_recommendation

START = datetime(2026, 10, 16, tzinfo=timezone.utc)
END = datetime(2026, 10, 23, tzinfo=timezone.utc)
ONLINE = "arn:aws:bedrock-agentcore:us-east-1:164704185653:online-evaluation-config/TjspQualidade-ABCDEFGHIJ"
EVALUATOR = "arn:aws:bedrock-agentcore:us-east-1:164704185653:evaluator/CitacaoFiel-ABCDEFGHIJ"


def test_prompt_recommendation_uses_the_citation_evaluator():
    request = prompt_recommendation("Pesquise o TJSP.", ONLINE, EVALUATOR, START, END)

    config = request["recommendationConfig"]["systemPromptRecommendationConfig"]
    assert request["type"] == "SYSTEM_PROMPT_RECOMMENDATION"
    assert config["systemPrompt"]["text"] == "Pesquise o TJSP."
    assert config["evaluationConfig"]["evaluators"] == [{"evaluatorArn": EVALUATOR}]
    assert config["agentTraces"]["onlineEvaluation"]["startTime"] == START
    assert "toolDescriptionRecommendationConfig" not in request["recommendationConfig"]


def test_tool_recommendation_names_the_gateway_tool():
    request = tool_recommendation("tjsp-cjsg___buscar_jurisprudencia", "Busca o e-SAJ.", ONLINE, START, END)

    config = request["recommendationConfig"]["toolDescriptionRecommendationConfig"]
    tool = config["toolDescription"]["toolDescriptionText"]["tools"][0]
    assert request["type"] == "TOOL_DESCRIPTION_RECOMMENDATION"
    assert tool["toolName"] == "tjsp-cjsg___buscar_jurisprudencia"
    assert tool["toolDescription"]["text"] == "Busca o e-SAJ."
    assert config["agentTraces"]["onlineEvaluation"]["onlineEvaluationConfigArn"] == ONLINE
    assert "evaluationConfig" not in config
