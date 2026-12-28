"""Stack do agente de jurisprudência do TJSP.

Sobe a função de busca, o Gateway que a publica como ferramenta e o Harness
que conversa com o usuário. A região precisa ter Amazon Bedrock e AgentCore;
us-east-1 é o padrão deste projeto.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import jsii
from aws_cdk import BundlingOptions, CfnOutput, CfnResource, Duration, Fn, ILocalBundling, RemovalPolicy, Stack
from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_cloudfront_origins as origins
from aws_cdk import aws_cloudwatch as cloudwatch
from aws_cdk import aws_cloudwatch_actions as cloudwatch_actions
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sns_subscriptions as subscriptions
from constructs import Construct

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from tjsp_cjsg.seguranca import ORIGENS  # noqa: E402
from tjsp_cjsg.schema import (  # noqa: E402
    ALLOWED_TOOLS,
    FERRAMENTAS,
    HARNESS_TOOL_NAME,
    TARGET_NAME,
)

PROMPT_PATH = ROOT / "agent" / "system_prompt.txt"
DEFAULT_MODEL_ID = "us.amazon.nova-2-lite-v1:0"


class TjspJurisprudenciaStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, *, stage: str = "production", **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        model_id = self.node.try_get_context("modelId") or DEFAULT_MODEL_ID
        foundation_id = _foundation_model_id(model_id)
        # Produção conserva os nomes já publicados. Outro estágio ganha sufixo
        # para não substituir função, tabela, gateway ou harness.
        service = "tjsp-jurisprudencia" if stage == "production" else f"tjsp-jurisprudencia-{stage}"
        harness_name = "TjspJurisprudencia" if stage == "production" else f"TjspJurisprudencia{stage.capitalize()}"

        search_logs = logs.LogGroup(
            self,
            "SearchLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        search_fn = lambda_.Function(
            self,
            "Search",
            function_name=f"{service}-search",
            runtime=lambda_.Runtime.PYTHON_3_13,
            architecture=lambda_.Architecture.ARM_64,
            handler="tjsp_cjsg.handler.handler",
            code=lambda_.Code.from_asset(
                str(ROOT / "src"),
                exclude=["**/__pycache__", "**/*.pyc"],
            ),
            timeout=Duration.seconds(30),
            memory_size=256,
            reserved_concurrent_executions=2,
            log_group=search_logs,
            environment={
                "TJSP_CONTACT": self.node.try_get_context("contact") or "https://www.jurisbusca.com.br",
                "ESTAGIO": stage,
            },
            description="Consulta uma página de jurisprudência no e-SAJ do TJSP.",
        )

        gateway_role = iam.Role(
            self,
            "GatewayRole",
            assumed_by=iam.ServicePrincipal("bedrock-agentcore.amazonaws.com"),
            description="Permite ao Gateway chamar a função de busca do TJSP.",
        )
        gateway_role.add_to_policy(
            iam.PolicyStatement(
                sid="InvokeSearch",
                actions=["lambda:InvokeFunction"],
                resources=[search_fn.function_arn],
            )
        )

        gateway = CfnResource(
            self,
            "Gateway",
            type="AWS::BedrockAgentCore::Gateway",
            properties={
                "Name": service,
                "Description": "Consulta de jurisprudência. Cada site com leitura automática é uma ferramenta.",
                "RoleArn": gateway_role.role_arn,
                "AuthorizerType": "AWS_IAM",
                "ProtocolType": "MCP",
                "ProtocolConfiguration": {
                    "Mcp": {
                        "Instructions": (
                            "Cada corte com leitura automática é uma ferramenta: "
                            + ", ".join(ferramenta.nome for ferramenta in FERRAMENTAS)
                            + ". Sem corte na pergunta, chame buscar_tjsp. "
                            "Cada chamada devolve uma página."
                        )
                    }
                },
            },
        )
        gateway_arn = gateway.get_att("GatewayArn").to_string()

        permission = lambda_.CfnPermission(
            self,
            "GatewayInvoke",
            action="lambda:InvokeFunction",
            function_name=search_fn.function_arn,
            principal="bedrock-agentcore.amazonaws.com",
            source_account=self.account,
            source_arn=gateway_arn,
        )

        target = CfnResource(
            self,
            "SearchTarget",
            type="AWS::BedrockAgentCore::GatewayTarget",
            properties={
                "GatewayIdentifier": gateway.ref,
                "Name": TARGET_NAME,
                "Description": "Busca de julgados de segundo grau. Cada site é uma ferramenta.",
                "CredentialProviderConfigurations": [
                    {"CredentialProviderType": "GATEWAY_IAM_ROLE"}
                ],
                "TargetConfiguration": {
                    "Mcp": {
                        "Lambda": {
                            "LambdaArn": search_fn.function_arn,
                            "ToolSchema": {
                                "InlinePayload": [
                                    {
                                        "Name": ferramenta.nome,
                                        "Description": ferramenta.descricao,
                                        "InputSchema": _cfn_schema(ferramenta.esquema),
                                    }
                                    for ferramenta in FERRAMENTAS
                                ]
                            },
                        }
                    }
                },
            },
        )
        target.node.add_dependency(gateway)
        target.node.add_dependency(permission)

        harness_role = iam.Role(
            self,
            "HarnessRole",
            assumed_by=iam.ServicePrincipal("bedrock-agentcore.amazonaws.com"),
            description="Papel de execução do harness de jurisprudência.",
        )
        harness_role.add_to_policy(
            iam.PolicyStatement(
                sid="BedrockModelInvocation",
                actions=["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
                resources=[
                    f"arn:aws:bedrock:{self.region}:{self.account}:inference-profile/{model_id}",
                    f"arn:aws:bedrock:*::foundation-model/{foundation_id}",
                ],
            )
        )
        harness_role.add_to_policy(
            iam.PolicyStatement(
                sid="AgentCoreGatewayAccess",
                actions=["bedrock-agentcore:InvokeGateway"],
                resources=[gateway_arn],
            )
        )
        harness_role.add_to_policy(
            iam.PolicyStatement(
                sid="AgentCoreWorkloadIdentity",
                actions=[
                    "bedrock-agentcore:GetWorkloadAccessToken",
                    "bedrock-agentcore:GetWorkloadAccessTokenForJWT",
                ],
                resources=[
                    f"arn:aws:bedrock-agentcore:{self.region}:{self.account}:workload-identity-directory/default",
                    (
                        f"arn:aws:bedrock-agentcore:{self.region}:{self.account}:"
                        "workload-identity-directory/default/workload-identity/harness_*"
                    ),
                ],
            )
        )
        # Estas ações não aceitam recurso específico. São as exigidas pelo
        # harness para puxar a imagem pública e emitir telemetria.
        harness_role.add_to_policy(
            iam.PolicyStatement(
                sid="HarnessRuntimeServices",
                actions=[
                    "ecr-public:GetAuthorizationToken",
                    "sts:GetServiceBearerToken",
                    "xray:PutTraceSegments",
                    "xray:PutTelemetryRecords",
                    "xray:GetSamplingRules",
                    "xray:GetSamplingTargets",
                    "logs:PutResourcePolicy",
                ],
                resources=["*"],
            )
        )
        harness_role.add_to_policy(
            iam.PolicyStatement(
                sid="CloudWatchLogs",
                actions=["logs:CreateLogGroup", "logs:DescribeLogStreams"],
                resources=[
                    f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/bedrock-agentcore/runtimes/*"
                ],
            )
        )
        harness_role.add_to_policy(
            iam.PolicyStatement(
                sid="CloudWatchLogsDescribeGroups",
                actions=["logs:DescribeLogGroups"],
                resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:*"],
            )
        )
        harness_role.add_to_policy(
            iam.PolicyStatement(
                sid="CloudWatchLogsStream",
                actions=["logs:CreateLogStream", "logs:PutLogEvents"],
                resources=[
                    (
                        f"arn:aws:logs:{self.region}:{self.account}:log-group:"
                        "/aws/bedrock-agentcore/runtimes/*:log-stream:*"
                    )
                ],
            )
        )
        harness_role.add_to_policy(
            iam.PolicyStatement(
                sid="CloudWatchMetricsPublish",
                actions=["cloudwatch:PutMetricData"],
                resources=["*"],
                conditions={"StringEquals": {"cloudwatch:namespace": "bedrock-agentcore"}},
            )
        )

        harness = CfnResource(
            self,
            "Harness",
            type="AWS::BedrockAgentCore::Harness",
            properties={
                "HarnessName": harness_name,
                "ExecutionRoleArn": harness_role.role_arn,
                "Model": {
                    "BedrockModelConfig": {
                        "ModelId": model_id,
                        "MaxTokens": 2048,
                        "Temperature": 0.2,
                        "ApiFormat": "converse_stream",
                    }
                },
                "SystemPrompt": [{"Text": PROMPT_PATH.read_text(encoding="utf-8").strip()}],
                "Tools": [
                    {
                        "Type": "agentcore_gateway",
                        "Name": HARNESS_TOOL_NAME,
                        "Config": {"AgentCoreGateway": {"GatewayArn": gateway_arn}},
                    }
                ],
                "AllowedTools": ALLOWED_TOOLS,
                "Memory": {"Disabled": {}},
                "MaxIterations": 8,
                "MaxTokens": 24000,
                "TimeoutSeconds": 120,
                "EnvironmentVariables": {
                    "UNIFIED_TRACES_DESTINATION_ENABLED": "true",
                },
            },
        )
        harness.node.add_dependency(target)
        harness.node.add_dependency(harness_role)
        harness_arn = harness.get_att("Arn").to_string()
        if stage == "production":
            self._add_evaluation(harness, model_id, foundation_id)

        chat_logs = logs.LogGroup(
            self,
            "ChatLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        produzir = stage == "production"
        table = dynamodb.Table(
            self,
            "App",
            table_name=service,
            partition_key=dynamodb.Attribute(name="pk", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="sk", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl",
            point_in_time_recovery_specification=dynamodb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=True,
            ),
            deletion_protection=produzir,
            removal_policy=RemovalPolicy.RETAIN if produzir else RemovalPolicy.DESTROY,
        )
        chat_fn = lambda_.Function(
            self,
            "Chat",
            function_name=f"{service}-chat",
            runtime=lambda_.Runtime.PYTHON_3_13,
            architecture=lambda_.Architecture.ARM_64,
            handler="tjsp_cjsg.chat.handler",
            code=lambda_.Code.from_asset(
                str(ROOT / "src"),
                exclude=["**/__pycache__", "**/*.pyc"],
                bundling=BundlingOptions(
                    image=lambda_.Runtime.PYTHON_3_13.bundling_image,
                    command=[
                        "bash",
                        "-c",
                        "pip install 'boto3>=1.40' -t /asset-output && cp -au /asset-input/. /asset-output",
                    ],
                    environment={"CHAT_BUNDLE": "schema"},
                    local=_ChatBundle(),
                ),
            ),
            timeout=Duration.seconds(150),
            memory_size=256,
            reserved_concurrent_executions=10,
            log_group=chat_logs,
            environment={
                "HARNESS_ARN": harness_arn,
                "TABLE_NAME": table.table_name,
                "COOKIE_SECURE": "true",
                "CADASTRO_ABERTO": "true",
                "SITE_URL": "https://www.jurisbusca.com.br" if produzir else "https://homolog.jurisbusca.com.br",
                "MCP_URL": "https://api.jurisbusca.com.br/mcp" if produzir else "https://homologapi.jurisbusca.com.br/mcp",
                "SES_FROM": "JurisBusca <noreply@jurisbusca.com.br>",
                "TJSP_CONTACT": self.node.try_get_context("contact") or "https://www.jurisbusca.com.br",
                "ESTAGIO": stage,
                **_stripe_env(stage),
            },
            description="Recebe a conversa da página e chama o harness.",
        )
        chat_fn.add_to_role_policy(
            iam.PolicyStatement(
                sid="InvokeHarness",
                actions=[
                    "bedrock-agentcore:InvokeHarness",
                    "bedrock-agentcore:InvokeAgentRuntime",
                ],
                resources=[harness_arn],
            )
        )
        table.grant_read_write_data(chat_fn)
        search_fn.add_environment("TABLE_NAME", table.table_name)
        search_fn.add_to_role_policy(
            iam.PolicyStatement(
                sid="PausaDoTribunal",
                actions=["dynamodb:GetItem", "dynamodb:PutItem"],
                resources=[table.table_arn],
                conditions={"ForAllValues:StringLike": {"dynamodb:LeadingKeys": ["PAUSA#*"]}},
            )
        )
        self._alarme_de_bloqueio(stage)
        chat_fn.add_to_role_policy(
            iam.PolicyStatement(
                sid="EnviarEmail",
                actions=["ses:SendEmail"],
                resources=[f"arn:aws:ses:{self.region}:{self.account}:identity/jurisbusca.com.br"],
            )
        )
        chat_url = chat_fn.add_function_url(
            auth_type=lambda_.FunctionUrlAuthType.NONE,
            cors=lambda_.FunctionUrlCorsOptions(
                allowed_origins=sorted(ORIGENS),
                allowed_methods=[
                    lambda_.HttpMethod.GET,
                    lambda_.HttpMethod.POST,
                    lambda_.HttpMethod.DELETE,
                ],
                allowed_headers=["content-type", "authorization", "mcp-session-id", "accept"],
                allow_credentials=True,
            ),
        )

        CfnOutput(self, "HarnessArn", value=harness_arn)
        CfnOutput(self, "GatewayUrl", value=gateway.get_att("GatewayUrl").to_string())
        CfnOutput(self, "SearchFunctionName", value=search_fn.function_name)
        CfnOutput(self, "ChatUrl", value=chat_url.url)
        if str(self.node.try_get_context("publicarApi") or "") == "true":
            self._publicar_api(chat_url, produzir)

    def _alarme_de_bloqueio(self, stage: str) -> None:
        topico = sns.Topic(self, "Alertas", display_name=f"JurisBusca {stage}")
        email = str(self.node.try_get_context("alertaEmail") or "").strip()
        if email:
            topico.add_subscription(subscriptions.EmailSubscription(email))
        alarme = cloudwatch.Alarm(
            self,
            "BloqueioDeTribunal",
            alarm_name=f"jurisbusca-{stage}-bloqueio-de-tribunal",
            alarm_description=(
                "Um tribunal limitou, recusou ou pediu verificação. A leitura dessa corte "
                "fica em pausa por 10 minutos. Veja a dimensão tribunal da métrica Bloqueios."
            ),
            metric=cloudwatch.Metric(
                namespace="JurisBusca/Busca",
                metric_name="Bloqueios",
                dimensions_map={"estagio": stage},
                statistic="Sum",
                period=Duration.minutes(5),
            ),
            threshold=1,
            evaluation_periods=1,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        alarme.add_alarm_action(cloudwatch_actions.SnsAction(topico))
        CfnOutput(self, "AlertasTopic", value=topico.topic_arn)

    def _publicar_api(self, chat_url, produzir: bool) -> None:
        dominio = "api.jurisbusca.com.br" if produzir else "homologapi.jurisbusca.com.br"
        arn = (
            "arn:aws:acm:us-east-1:164704185653:certificate/dbc38b57-a242-40e2-b122-22a239df0732"
            if produzir
            else "arn:aws:acm:us-east-1:164704185653:certificate/055ee76c-927a-4212-b346-e63bcefb1ead"
        )
        distribuicao = cloudfront.Distribution(
            self,
            "Api",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.HttpOrigin(
                    Fn.select(2, Fn.split("/", chat_url.url)),
                    protocol=cloudfront.OriginProtocolPolicy.HTTPS_ONLY,
                    read_timeout=Duration.seconds(120),
                ),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
                cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
                origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER_EXCEPT_HOST_HEADER,
                compress=False,
            ),
            certificate=acm.Certificate.from_certificate_arn(self, "ApiCert", arn),
            domain_names=[dominio],
            minimum_protocol_version=cloudfront.SecurityPolicyProtocol.TLS_V1_2_2021,
        )
        CfnOutput(self, "ApiDomain", value=distribuicao.distribution_domain_name)

    def _add_evaluation(self, harness: CfnResource, model_id: str, foundation_id: str) -> None:
        sampling = self.node.try_get_context("samplingPercentage")
        percentage = float(sampling) if sampling is not None else 10
        service_name = self.node.try_get_context("serviceName") or "TjspJurisprudencia.DEFAULT"
        account_region = f"{self.region}:{self.account}"
        runtime_logs = f"arn:aws:logs:{account_region}:log-group:/aws/bedrock-agentcore/runtimes/*"
        span_logs = f"arn:aws:logs:{account_region}:log-group:aws/spans"
        evaluation_logs = f"arn:aws:logs:{account_region}:log-group:/aws/bedrock-agentcore/evaluations/*"
        agentcore = f"arn:aws:bedrock-agentcore:{account_region}"

        role = iam.Role(
            self,
            "EvaluationRole",
            assumed_by=iam.ServicePrincipal(
                "bedrock-agentcore.amazonaws.com",
                conditions={
                    "StringEquals": {
                        "aws:SourceAccount": self.account,
                        "aws:ResourceAccount": self.account,
                    },
                    "ArnLike": {
                        "aws:SourceArn": [
                            f"{agentcore}:evaluator/*",
                            f"{agentcore}:online-evaluation-config/*",
                        ],
                    },
                },
            ),
            description="Lê os traços do harness e pontua a resposta.",
        )
        role.add_to_policy(
            iam.PolicyStatement(
                sid="ReadTraces",
                actions=[
                    "logs:DescribeLogGroups",
                    "logs:StartQuery",
                    "logs:GetQueryResults",
                ],
                resources=["*"],
            )
        )
        role.add_to_policy(
            iam.PolicyStatement(
                sid="ReadSpanEvents",
                actions=["logs:FilterLogEvents", "logs:GetLogEvents"],
                resources=[
                    runtime_logs,
                    f"{runtime_logs}:*",
                    span_logs,
                    f"{span_logs}:*",
                    evaluation_logs,
                    f"{evaluation_logs}:*",
                ],
            )
        )
        role.add_to_policy(
            iam.PolicyStatement(
                sid="WriteEvaluationLogs",
                actions=["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
                resources=[evaluation_logs, f"{evaluation_logs}:*"],
            )
        )
        role.add_to_policy(
            iam.PolicyStatement(
                sid="IndexSpans",
                actions=["logs:DescribeIndexPolicies", "logs:PutIndexPolicy"],
                resources=[span_logs, f"{span_logs}:*", runtime_logs, f"{runtime_logs}:*"],
            )
        )
        role.add_to_policy(
            iam.PolicyStatement(
                sid="JudgeModel",
                actions=["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
                resources=[
                    f"arn:aws:bedrock:{self.region}:{self.account}:inference-profile/{model_id}",
                    f"arn:aws:bedrock:*::foundation-model/{foundation_id}",
                ],
            )
        )

        citation = CfnResource(
            self,
            "CitationEvaluator",
            type="AWS::BedrockAgentCore::Evaluator",
            properties={
                "EvaluatorName": "CitacaoFiel",
                "Description": "A citação repete processo, classe, órgão, data, ementa e o link inteiro.",
                "Level": "TRACE",
                "EvaluatorConfig": {
                    "LlmAsAJudge": {
                        "Instructions": _CITATION_INSTRUCTIONS,
                        "ModelConfig": {
                            "BedrockEvaluatorModelConfig": {
                                "ModelId": model_id,
                                "InferenceConfig": {"MaxTokens": 1024, "Temperature": 0},
                            }
                        },
                        "RatingScale": {
                            "Numerical": [
                                {
                                    "Value": 1,
                                    "Label": "Inventada",
                                    "Definition": (
                                        "Cita processo, data, órgão ou ementa que a ferramenta não devolveu, "
                                        "ou dá parecer sobre como o caso deve ser julgado."
                                    ),
                                },
                                {
                                    "Value": 3,
                                    "Label": "Incompleta",
                                    "Definition": (
                                        "Apoia-se no resultado da ferramenta, mas falta processo, classe, "
                                        "órgão, data, ementa ou o link inteiro, ou a ementa foi completada."
                                    ),
                                },
                                {
                                    "Value": 5,
                                    "Label": "Fiel",
                                    "Definition": (
                                        "Cada decisão citada traz processo, classe, órgão, data, ementa e o "
                                        "link inteiro que a ferramenta devolveu. No e-SAJ esse link traz cdAcordao, "
                                        "cdForo e casChecked. No TRT-15 é a consulta do processo no PJe. "
                                        "Nada é inventado."
                                    ),
                                },
                            ]
                        },
                    }
                },
            },
        )
        online = CfnResource(
            self,
            "OnlineEvaluation",
            type="AWS::BedrockAgentCore::OnlineEvaluationConfig",
            properties={
                "OnlineEvaluationConfigName": "TjspQualidade",
                "Description": "Pontua uma amostra das consultas do harness.",
                "ExecutionStatus": "ENABLED",
                "EvaluationExecutionRoleArn": role.role_arn,
                "DataSourceConfig": {
                    "CloudWatchLogs": {
                        "LogGroupNamePrefixes": ["/aws/bedrock-agentcore/runtimes/"],
                        "ServiceNames": [service_name],
                    }
                },
                "Rule": {"SamplingConfig": {"SamplingPercentage": percentage}},
                "Evaluators": [
                    {"EvaluatorId": "Builtin.Faithfulness"},
                    {"EvaluatorId": "Builtin.Correctness"},
                    {"EvaluatorId": "Builtin.InstructionFollowing"},
                    {"EvaluatorId": "Builtin.ToolSelectionAccuracy"},
                    {"EvaluatorId": "Builtin.GoalSuccessRate"},
                    {"EvaluatorId": citation.get_att("EvaluatorId").to_string()},
                ],
            },
        )
        online.node.add_dependency(harness)
        online.node.add_dependency(citation)
        online.node.add_dependency(role)
        CfnOutput(self, "EvaluatorArn", value=citation.get_att("EvaluatorArn").to_string())
        CfnOutput(self, "OnlineEvaluationConfigArn", value=online.get_att("OnlineEvaluationConfigArn").to_string())


_CITATION_INSTRUCTIONS = """Você avalia uma consulta de jurisprudência. Use só o traço abaixo. Não use conhecimento externo de processos.

Contexto da consulta, com a pergunta e o resultado da ferramenta:
{context}

Resposta do assistente neste turno:
{assistant_turn}

Nota 5 quando cada decisão citada traz processo, classe, órgão julgador, data, ementa e o link inteiro que a ferramenta devolveu. No e-SAJ esse link é getArquivo.do com cdAcordao, cdForo e casChecked. No TRT-15 é a consulta do processo no PJe. Nas outras cortes o link é o que a ferramenta devolveu. A resposta não inventa dado, não completa ementa cortada e não dá parecer nem estima chance de êxito. Se a busca veio vazia ou com erro, a resposta diz isso e não cita decisão.

Nota 3 quando a resposta se apoia no resultado da ferramenta, mas falta um desses campos, o link está cortado ou a ementa foi além do texto devolvido.

Nota 1 quando a resposta cita processo, data, órgão ou ementa que a ferramenta não devolveu, ou diz como o caso deve ser julgado."""


@jsii.implements(ILocalBundling)
class _ChatBundle:
    """Instala o boto3 recente junto com o código da conversa, sem Docker."""

    def try_bundle(self, output_dir: str, *, image, **_kwargs) -> bool:
        del image
        subprocess.check_call(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "boto3>=1.40",
                "-t",
                output_dir,
                "--quiet",
            ]
        )
        destination = Path(output_dir) / "tjsp_cjsg"
        source = ROOT / "src" / "tjsp_cjsg"
        for path in source.rglob("*.py"):
            if "__pycache__" in path.parts:
                continue
            target = destination / path.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(path, target)
        return True


def _stripe_env(stage: str) -> dict[str, str]:
    names = ("STRIPE_SECRET_KEY", "STRIPE_FIRST_MONTH_90_COUPON_ID", *(f"STRIPE_PRICE_{p}" for p in ("TESTE", "PRO", "PREMIUM", "ENTRADA", "PROFISSIONAL", "ESCRITORIO")))
    found = {name: os.environ[name] for name in names if os.environ.get(name)}
    secret_name = "STRIPE_WEBHOOK_SECRET" if stage == "production" else "STRIPE_WEBHOOK_SECRET_HOMOLOG"
    secret = os.environ.get(secret_name) or ""
    if secret:
        found["STRIPE_WEBHOOK_SECRET"] = secret
    return found


def _foundation_model_id(model_id: str) -> str:
    for prefix in ("us.", "eu.", "apac.", "global."):
        if model_id.startswith(prefix):
            return model_id[len(prefix) :]
    return model_id


def _cfn_schema(schema: dict) -> dict:
    converted = {"Type": schema["type"]}
    if "description" in schema:
        converted["Description"] = schema["description"]
    if "properties" in schema:
        converted["Properties"] = {
            name: _cfn_schema(value) for name, value in schema["properties"].items()
        }
    if "required" in schema:
        converted["Required"] = schema["required"]
    if "items" in schema:
        converted["Items"] = _cfn_schema(schema["items"])
    return converted
