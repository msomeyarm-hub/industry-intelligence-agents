"""Leader and worker agents for industry intelligence analysis."""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from uuid import uuid4

from .models import (
    AgentResult,
    AgentTask,
    AnalysisRequest,
    Evidence,
    FinalIndustryReport,
    IndustryAnalysisRun,
)
from .providers import LLMClient, MockLLMClient, MockSourceProvider, SourceProvider


LOGGER = logging.getLogger(__name__)

WORKER_DEFINITIONS: dict[str, dict[str, list[str] | str]] = {
    "MarketAgent": {
        "task": "市場規模、成長率、需要動向、主要セグメントを分析する。",
        "questions": [
            "市場の成長性を示す根拠は何か。",
            "需要を押し上げる要因と抑える要因は何か。",
            "初期参入で狙うべき顧客セグメントはどこか。",
        ],
    },
    "CompetitorAgent": {
        "task": "主要プレイヤー、競争優位、価格帯、ポジショニングを分析する。",
        "questions": [
            "主要プレイヤーはどのカテゴリに分けられるか。",
            "競争優位と差別化軸は何か。",
            "新規参入者が避けるべき競争は何か。",
        ],
    },
    "CustomerAgent": {
        "task": "顧客課題、購買要因、未充足ニーズ、ペルソナを分析する。",
        "questions": [
            "顧客が最も強く感じている課題は何か。",
            "購買意思決定で重視される条件は何か。",
            "既存サービスで満たされていないニーズは何か。",
        ],
    },
    "RegulationAgent": {
        "task": "法規制、政策、業界ルール、参入障壁を分析する。",
        "questions": [
            "参入前に確認すべき規制や許認可は何か。",
            "地域や時期によって変わるルールは何か。",
            "法務・コンプライアンス上の主要リスクは何か。",
        ],
    },
    "TechnologyAgent": {
        "task": "技術トレンド、代替技術、参入に必要な技術要件を分析する。",
        "questions": [
            "価値提供に必要な中核技術は何か。",
            "新規参入者が活用できる既存技術は何か。",
            "技術面の制約や品質リスクは何か。",
        ],
    },
    "RiskAgent": {
        "task": "市場リスク、競争リスク、法規制リスク、オペレーションリスクを分析する。",
        "questions": [
            "参入判断で最も警戒すべきリスクは何か。",
            "短期で検証できるリスクと長期で残るリスクは何か。",
            "撤退条件や追加調査条件は何か。",
        ],
    },
}

EXPECTED_AGENT_OUTPUT = (
    "AgentResult JSON: agentName, summary, keyFindings, opportunities, risks, "
    "evidence, confidence, gaps"
)


class WorkerAgent:
    """Runs a single specialist task and validates the resulting schema."""

    def __init__(
        self,
        agent_name: str,
        llm_client: LLMClient | None = None,
        source_provider: SourceProvider | None = None,
    ) -> None:
        self.agent_name = agent_name
        self.llm_client = llm_client or MockLLMClient()
        self.source_provider = source_provider or MockSourceProvider()

    def run(self, request: AnalysisRequest, task: AgentTask) -> AgentResult:
        evidence = self.source_provider.fetch(request, task)
        raw_result = self.llm_client.complete_json(
            system_prompt=self._system_prompt(),
            user_prompt=self._user_prompt(request, task, evidence),
            context={
                "request": request.to_dict(),
                "task": task.to_dict(),
                "evidence": [item.to_dict() for item in evidence],
            },
        )
        raw_result["agentName"] = self.agent_name
        raw_result["evidence"] = [item.to_dict() for item in evidence]
        return AgentResult.from_dict(raw_result)

    def _system_prompt(self) -> str:
        return (
            f"You are {self.agent_name}. Return only AgentResult JSON. "
            "Do not claim unsupported facts. Mark gaps when evidence is weak."
        )

    def _user_prompt(
        self,
        request: AnalysisRequest,
        task: AgentTask,
        evidence: list[Evidence],
    ) -> str:
        evidence_summary = "\n".join(
            f"- {item.title} ({item.sourceType}/{item.reliability}): {item.quoteOrSummary}"
            for item in evidence
        )
        questions = "\n".join(f"- {question}" for question in task.questions)
        return (
            f"Industry: {request.industry}\n"
            f"Region: {request.region}\n"
            f"Objective: {request.objective}\n"
            f"Timeframe: {request.timeframe or 'unspecified'}\n"
            f"Focus areas: {', '.join(request.focusAreas) or 'unspecified'}\n\n"
            f"Task: {task.task}\n"
            f"Questions:\n{questions}\n\n"
            f"Evidence:\n{evidence_summary or 'No evidence. State evidence gap clearly.'}"
        )


class LeaderAgent:
    """Plans worker tasks, runs them in parallel, and creates the final report."""

    def __init__(
        self,
        llm_client: LLMClient | None = None,
        source_provider: SourceProvider | None = None,
        max_workers: int | None = None,
    ) -> None:
        self.llm_client = llm_client or MockLLMClient()
        self.source_provider = source_provider or MockSourceProvider()
        self.max_workers = max_workers or len(WORKER_DEFINITIONS)

    def create_plan(self, request: AnalysisRequest) -> list[AgentTask]:
        focus_suffix = (
            f" 重点領域: {', '.join(request.focusAreas)}。"
            if request.focusAreas
            else ""
        )
        return [
            AgentTask(
                agentName=agent_name,
                task=(
                    f"{definition['task']} 業界: {request.industry}。"
                    f"地域: {request.region}。目的: {request.objective}。"
                    f"期間: {request.timeframe or '未指定'}。{focus_suffix}"
                ),
                questions=list(definition["questions"]),
                expectedOutput=EXPECTED_AGENT_OUTPUT,
            )
            for agent_name, definition in WORKER_DEFINITIONS.items()
        ]

    def run(
        self,
        request: AnalysisRequest,
        request_id: str | None = None,
    ) -> IndustryAnalysisRun:
        request_id = request_id or str(uuid4())
        tasks = self.create_plan(request)
        LOGGER.info("requestId=%s created %s worker tasks", request_id, len(tasks))
        results = self._run_workers(request, tasks, request_id)
        report = self.create_final_report(request, results)
        return IndustryAnalysisRun(
            requestId=request_id,
            request=request,
            tasks=tasks,
            agentResults=results,
            report=report,
        )

    def _run_workers(
        self,
        request: AnalysisRequest,
        tasks: list[AgentTask],
        request_id: str,
    ) -> list[AgentResult]:
        results_by_agent: dict[str, AgentResult] = {}
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_map = {
                executor.submit(self._run_worker, request, task, request_id): task
                for task in tasks
            }
            for future in as_completed(future_map):
                task = future_map[future]
                try:
                    results_by_agent[task.agentName] = future.result()
                    LOGGER.info("requestId=%s agent=%s finished", request_id, task.agentName)
                except Exception as error:  # noqa: BLE001 - report partial failures.
                    LOGGER.exception(
                        "requestId=%s agent=%s failed", request_id, task.agentName
                    )
                    results_by_agent[task.agentName] = self._failed_result(task, error)
        return [results_by_agent[task.agentName] for task in tasks]

    def _run_worker(
        self,
        request: AnalysisRequest,
        task: AgentTask,
        request_id: str,
    ) -> AgentResult:
        LOGGER.info("requestId=%s agent=%s started", request_id, task.agentName)
        worker = WorkerAgent(
            agent_name=task.agentName,
            llm_client=self.llm_client,
            source_provider=self.source_provider,
        )
        return worker.run(request, task)

    def _failed_result(self, task: AgentTask, error: Exception) -> AgentResult:
        return AgentResult(
            agentName=task.agentName,
            summary=f"{task.agentName}は実行に失敗しました。利用可能なAgent結果だけで統合します。",
            keyFindings=["このAgentの分析結果は利用できません。"],
            opportunities=[],
            risks=[f"{task.agentName} failure: {error}"],
            evidence=[],
            confidence=0.0,
            gaps=[f"{task.agentName}でエラー: {error}"],
        )

    def create_final_report(
        self,
        request: AnalysisRequest,
        results: list[AgentResult],
    ) -> FinalIndustryReport:
        result_by_agent = {result.agentName: result for result in results}
        sources = self._dedupe_evidence(
            evidence for result in results for evidence in result.evidence
        )
        opportunities = self._prioritize(
            item for result in results for item in result.opportunities
        )
        risks = self._prioritize(item for result in results for item in result.risks)
        uncertainties = self._uncertainties(results)
        next_questions = self._next_questions(results)
        executive_summary = self._executive_summary(request, results, uncertainties)
        report = FinalIndustryReport(
            title=f"業界横断分析レポート: {request.industry}",
            executiveSummary=executive_summary,
            marketOverview=self._section(result_by_agent.get("MarketAgent")),
            competitorLandscape=self._section(result_by_agent.get("CompetitorAgent")),
            customerInsights=self._section(result_by_agent.get("CustomerAgent")),
            regulationAndBarriers=self._section(result_by_agent.get("RegulationAgent")),
            technologyTrends=self._section(result_by_agent.get("TechnologyAgent")),
            opportunities=opportunities,
            risks=risks,
            strategicRecommendations=self._recommendations(request),
            contradictionsOrUncertainties=uncertainties,
            nextResearchQuestions=next_questions,
            sources=sources,
            markdown="",
        )
        report.markdown = self.render_markdown(report)
        return report

    def _section(self, result: AgentResult | None) -> str:
        if result is None:
            return "根拠不足: 対応するAgent結果がありません。"
        findings = "\n".join(f"- {item}" for item in result.keyFindings)
        evidence_note = "根拠不足: evidenceがありません。" if not result.evidence else ""
        return (
            f"{result.summary}\n\n"
            f"Confidence: {result.confidence:.2f}\n\n"
            f"主な論点:\n{findings}"
            + (f"\n\n{evidence_note}" if evidence_note else "")
        )

    def _executive_summary(
        self,
        request: AnalysisRequest,
        results: list[AgentResult],
        uncertainties: list[str],
    ) -> str:
        average_confidence = (
            sum(result.confidence for result in results) / len(results) if results else 0.0
        )
        mock_only = all(
            evidence.sourceType == "mock"
            for result in results
            for evidence in result.evidence
        )
        lines = [
            f"- 分析対象は{request.region}の{request.industry}、目的は「{request.objective}」。",
            f"- Worker Agent {len(results)}件の結果を統合。平均confidenceは{average_confidence:.2f}。",
            "- 現時点の出力は仮説レポートであり、断定ではなく追加検証の土台。",
            "- 参入判断では市場需要、競争回避、顧客の支払い意思、規制確認を優先。",
        ]
        if mock_only:
            lines.append(
                "- すべての参照ソースがsourceType=mockのため、実在ソースでの裏取りが必須。"
            )
        if uncertainties:
            lines.append(f"- 重要な不確実性: {uncertainties[0]}")
        return "\n".join(lines[:7])

    def _recommendations(self, request: AnalysisRequest) -> list[str]:
        return [
            f"短期: {request.industry}の主要顧客10件への課題ヒアリングと、実在競合の価格・導入事例調査を行う。",
            "中期: 規制・データ取扱い・既存システム連携を前提に、小さなPoCで支払い意思を検証する。",
            "長期: 勝てるセグメントに絞り、業界固有データ、運用テンプレート、導入支援を資産化する。",
        ]

    def _uncertainties(self, results: list[AgentResult]) -> list[str]:
        items: list[str] = []
        low_confidence_agents = [
            result.agentName for result in results if result.confidence < 0.65
        ]
        if low_confidence_agents:
            items.append(
                "confidenceが低いAgentがあります: " + ", ".join(low_confidence_agents)
            )
        if any(not result.evidence for result in results):
            items.append("一部Agentにevidenceがなく、根拠不足です。")
        if any(
            evidence.sourceType == "mock"
            for result in results
            for evidence in result.evidence
        ):
            items.append("MockSourceProvider由来の根拠を使っているため、実在ソースで検証が必要です。")
        for result in results:
            for gap in result.gaps:
                items.append(f"{result.agentName}: {gap}")
        if not items:
            items.append("Agent間の明確な矛盾は検出されていません。")
        return self._dedupe_text(items)[:8]

    def _next_questions(self, results: list[AgentResult]) -> list[str]:
        questions = [
            "実在する主要プレイヤー、価格帯、導入事例は何か。",
            "対象地域で参照すべき公式統計、業界団体資料、規制文書は何か。",
            "初期ターゲット顧客が今すぐ支払う課題は何か。",
            "PoCで測るべき成果指標と撤退条件は何か。",
        ]
        for result in results:
            questions.extend(result.gaps)
        return self._dedupe_text(questions)[:10]

    def _prioritize(self, items: object) -> list[str]:
        values = self._dedupe_text(list(items))
        return [f"P{index + 1}: {item}" for index, item in enumerate(values[:8])]

    def _dedupe_text(self, items: list[str]) -> list[str]:
        seen: set[str] = set()
        output: list[str] = []
        for item in items:
            normalized = item.strip()
            if normalized and normalized not in seen:
                seen.add(normalized)
                output.append(normalized)
        return output

    def _dedupe_evidence(self, items: object) -> list[Evidence]:
        seen: set[tuple[str, str | None, str]] = set()
        output: list[Evidence] = []
        for item in items:
            key = (item.title, item.url, item.quoteOrSummary)
            if key not in seen:
                seen.add(key)
                output.append(item)
        return output

    def render_markdown(self, report: FinalIndustryReport) -> str:
        return "\n\n".join(
            [
                f"# {report.title}",
                (
                    "> 注: このMVPはMockProviderでも動く設計です。"
                    "sourceType=mockの根拠は実在ソースではなく、仮説生成用です。"
                ),
                "## 1. エグゼクティブサマリー\n" + report.executiveSummary,
                "## 2. 市場概況\n" + report.marketOverview,
                "## 3. 競争環境\n" + report.competitorLandscape,
                "## 4. 顧客インサイト\n" + report.customerInsights,
                "## 5. 規制・参入障壁\n" + report.regulationAndBarriers,
                "## 6. 技術トレンド\n" + report.technologyTrends,
                "## 7. 機会\n" + self._markdown_list(report.opportunities),
                "## 8. リスク\n" + self._markdown_list(report.risks),
                "## 9. 戦略提言\n" + self._markdown_list(report.strategicRecommendations),
                "## 10. 不確実性・矛盾点\n"
                + self._markdown_list(report.contradictionsOrUncertainties),
                "## 11. 次に調査すべき問い\n"
                + self._markdown_list(report.nextResearchQuestions),
                "## 12. 参照ソース\n" + self._markdown_sources(report.sources),
            ]
        )

    def _markdown_list(self, items: list[str]) -> str:
        if not items:
            return "- 根拠不足"
        return "\n".join(f"- {item}" for item in items)

    def _markdown_sources(self, sources: list[Evidence]) -> str:
        if not sources:
            return "- 根拠不足: evidenceがありません。"
        lines = []
        for source in sources:
            url = f" {source.url}" if source.url else ""
            published = f" publishedAt={source.publishedAt}" if source.publishedAt else ""
            lines.append(
                f"- [{source.sourceType}/{source.reliability}] {source.title}{url}{published}: "
                f"{source.quoteOrSummary}"
            )
        return "\n".join(lines)
