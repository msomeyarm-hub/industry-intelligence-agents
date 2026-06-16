import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from industry_analysis import (
    AgentResult,
    AnalysisRequest,
    LeaderAgent,
    MockLLMClient,
    MockSourceProvider,
    WorkerAgent,
    run_industry_analysis,
    save_industry_analysis_run,
)


class IndustryAnalysisTest(unittest.TestCase):
    def setUp(self) -> None:
        self.request = AnalysisRequest(
            industry="生成AI SaaS",
            region="日本",
            objective="新規事業参入判断",
            timeframe="直近12ヶ月",
            focusAreas=["競合", "顧客課題", "規制", "技術トレンド"],
        )
        self.leader = LeaderAgent(
            llm_client=MockLLMClient(),
            source_provider=MockSourceProvider(),
        )

    def test_leader_creates_tasks_for_multiple_agents(self) -> None:
        tasks = self.leader.create_plan(self.request)
        self.assertEqual(len(tasks), 6)
        self.assertEqual(
            [task.agentName for task in tasks],
            [
                "MarketAgent",
                "CompetitorAgent",
                "CustomerAgent",
                "RegulationAgent",
                "TechnologyAgent",
                "RiskAgent",
            ],
        )
        self.assertTrue(all(task.questions for task in tasks))

    def test_worker_returns_schema_valid_agent_result(self) -> None:
        task = self.leader.create_plan(self.request)[0]
        result = WorkerAgent(
            agent_name=task.agentName,
            llm_client=MockLLMClient(),
            source_provider=MockSourceProvider(),
        ).run(self.request, task)
        validated = AgentResult.from_dict(result.to_dict())
        self.assertEqual(validated.agentName, "MarketAgent")

    def test_confidence_is_between_zero_and_one(self) -> None:
        run = self.leader.run(self.request, request_id="test-confidence")
        for result in run.agentResults:
            self.assertGreaterEqual(result.confidence, 0.0)
            self.assertLessEqual(result.confidence, 1.0)

    def test_evidence_is_returned_as_array(self) -> None:
        run = self.leader.run(self.request, request_id="test-evidence")
        for result in run.agentResults:
            self.assertIsInstance(result.evidence, list)
            self.assertTrue(result.evidence)
            self.assertTrue(all(item.sourceType == "mock" for item in result.evidence))

    def test_leader_integrates_results_into_final_report(self) -> None:
        run = self.leader.run(self.request, request_id="test-report")
        report = run.report
        self.assertIn("業界横断分析レポート", report.title)
        self.assertTrue(report.opportunities)
        self.assertTrue(report.risks)
        self.assertTrue(report.sources)
        self.assertIn("MockSourceProvider", "\n".join(report.contradictionsOrUncertainties))

    def test_markdown_contains_required_sections(self) -> None:
        markdown = self.leader.run(self.request, request_id="test-markdown").report.markdown
        for section in [
            "# 業界横断分析レポート: 生成AI SaaS",
            "## 1. エグゼクティブサマリー",
            "## 2. 市場概況",
            "## 3. 競争環境",
            "## 4. 顧客インサイト",
            "## 5. 規制・参入障壁",
            "## 6. 技術トレンド",
            "## 7. 機会",
            "## 8. リスク",
            "## 9. 戦略提言",
            "## 10. 不確実性・矛盾点",
            "## 11. 次に調査すべき問い",
            "## 12. 参照ソース",
        ]:
            self.assertIn(section, markdown)

    def test_mock_provider_needs_no_external_api_key(self) -> None:
        run = self.leader.run(self.request, request_id="test-mock")
        self.assertEqual(run.requestId, "test-mock")
        self.assertIn("sourceType=mock", run.report.markdown)

    def test_report_save_directory_is_created(self) -> None:
        with TemporaryDirectory() as temp_dir:
            run = self.leader.run(self.request, request_id="test-save-dir")
            report_dir = save_industry_analysis_run(
                run,
                base_dir=Path(temp_dir) / "reports" / "industry-analysis",
                today=date(2026, 5, 27),
            )

            self.assertTrue(report_dir.is_dir())
            self.assertIn("2026-05-27_生成AI_SaaS_日本_新規事業参入判断", report_dir.name)

    def test_request_json_is_saved(self) -> None:
        with TemporaryDirectory() as temp_dir:
            run = self.leader.run(self.request, request_id="test-request-json")
            report_dir = save_industry_analysis_run(
                run,
                base_dir=Path(temp_dir) / "reports" / "industry-analysis",
                today=date(2026, 5, 27),
            )

            self.assertTrue((report_dir / "request.json").is_file())

    def test_final_report_json_is_saved(self) -> None:
        with TemporaryDirectory() as temp_dir:
            run = self.leader.run(self.request, request_id="test-final-json")
            report_dir = save_industry_analysis_run(
                run,
                base_dir=Path(temp_dir) / "reports" / "industry-analysis",
                today=date(2026, 5, 27),
            )

            self.assertTrue((report_dir / "final-report.json").is_file())

    def test_final_report_markdown_is_saved_with_mock_notice(self) -> None:
        with TemporaryDirectory() as temp_dir:
            run = self.leader.run(self.request, request_id="test-final-md")
            report_dir = save_industry_analysis_run(
                run,
                base_dir=Path(temp_dir) / "reports" / "industry-analysis",
                today=date(2026, 5, 27),
            )
            markdown = (report_dir / "final-report.md").read_text(encoding="utf-8")

            self.assertIn("sourceType=mock", markdown)
            self.assertIn("MockProvider", markdown)

    def test_api_style_save_report_option_saves_files(self) -> None:
        with TemporaryDirectory() as temp_dir:
            run = run_industry_analysis(
                {
                    "industry": "生成AI SaaS",
                    "region": "日本",
                    "objective": "新規事業参入判断",
                    "saveReport": True,
                },
                reports_root=Path(temp_dir) / "reports" / "industry-analysis",
                request_id="test-api-save",
                leader=self.leader,
            )

            self.assertIsNotNone(run.reportDirectory)
            self.assertTrue((Path(run.reportDirectory or "") / "agent-results.json").is_file())


if __name__ == "__main__":
    unittest.main()
