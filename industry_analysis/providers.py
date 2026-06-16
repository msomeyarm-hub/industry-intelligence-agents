"""Provider abstractions for LLM calls and source retrieval."""

from __future__ import annotations

from typing import Any, Protocol

from .models import AnalysisRequest, AgentTask, Evidence


class LLMClient(Protocol):
    """Interface for replacing the mock model with a real model provider later."""

    def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Return a JSON-compatible object matching AgentResult minus evidence."""


class SourceProvider(Protocol):
    """Interface for replacing mock evidence with web, document, or DB sources."""

    def fetch(self, request: AnalysisRequest, task: AgentTask) -> list[Evidence]:
        """Return evidence candidates for the given worker task."""


class MockSourceProvider:
    """Deterministic source provider for tests and offline MVP usage."""

    def fetch(self, request: AnalysisRequest, task: AgentTask) -> list[Evidence]:
        focus_text = ", ".join(request.focusAreas) if request.focusAreas else "指定なし"
        return [
            Evidence(
                title=f"Mock source: {task.agentName} baseline for {request.industry}",
                sourceType="mock",
                quoteOrSummary=(
                    f"{request.region}の{request.industry}について、目的"
                    f"「{request.objective}」に沿って{task.agentName}用の仮説材料を生成。"
                    f"重点領域: {focus_text}。"
                ),
                reliability="low",
            ),
            Evidence(
                title=f"Mock source: {task.agentName} timeframe assumptions",
                sourceType="mock",
                quoteOrSummary=(
                    f"対象期間は「{request.timeframe or '未指定'}」。実データ接続前の"
                    "MVP用ダミー根拠であり、一次情報での検証が必要。"
                ),
                reliability="low",
            ),
        ]


class MockLLMClient:
    """Deterministic LLM replacement that emits schema-shaped worker results."""

    def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        request = AnalysisRequest.from_dict(context["request"])
        task = AgentTask.from_dict(context["task"])
        focus = ", ".join(request.focusAreas) if request.focusAreas else "重点領域未指定"
        timeframe = request.timeframe or "期間未指定"
        templates = {
            "MarketAgent": self._market_result,
            "CompetitorAgent": self._competitor_result,
            "CustomerAgent": self._customer_result,
            "RegulationAgent": self._regulation_result,
            "TechnologyAgent": self._technology_result,
            "RiskAgent": self._risk_result,
        }
        builder = templates.get(task.agentName, self._generic_result)
        return builder(request, focus, timeframe)

    def _market_result(
        self, request: AnalysisRequest, focus: str, timeframe: str
    ) -> dict[str, Any]:
        return self._base(
            "MarketAgent",
            f"{request.region}の{request.industry}市場は、{timeframe}の前提では成長余地があるという仮説。ただし市場規模と成長率は実データ未接続のため根拠不足。",
            [
                "需要ドライバーは業務効率化、コスト削減、既存業務のデジタル化に置く仮説。",
                f"重点領域「{focus}」に関連するセグメントから優先検証する価値がある。",
                "市場規模・成長率は外部統計または有償DBで再確認が必要。",
            ],
            [
                "規模が小さくても課題が強いニッチセグメントを初期ターゲットにする。",
                "既存業務の置き換えではなく、補完導入から入る。",
            ],
            [
                "市場規模を過大評価すると投資回収計画が崩れる。",
                "需要が一部の先進顧客に偏る可能性がある。",
            ],
        )

    def _competitor_result(
        self, request: AnalysisRequest, focus: str, timeframe: str
    ) -> dict[str, Any]:
        return self._base(
            "CompetitorAgent",
            f"{request.industry}では既存大手、専業スタートアップ、隣接業界プレイヤーの競合を分けて見る必要があるという仮説。",
            [
                "競争軸は価格、導入容易性、業界特化、既存システム連携に分かれやすい。",
                "新規参入では大手との正面衝突を避け、狭い業務課題への特化が有効な可能性。",
                "主要プレイヤー名と価格帯は実検索での確認が必要。",
            ],
            [
                "特定業務に特化した導入支援付きパッケージで差別化する。",
                "価格よりも成果指標と運用定着を前面に出す。",
            ],
            [
                "大手が同等機能をバンドルすると価格競争が起きる。",
                "競合の実績やブランドが購買意思決定で強く働く可能性がある。",
            ],
        )

    def _customer_result(
        self, request: AnalysisRequest, focus: str, timeframe: str
    ) -> dict[str, Any]:
        return self._base(
            "CustomerAgent",
            f"顧客は明確な費用対効果、現場負荷の低さ、既存業務との相性を重視するという仮説。",
            [
                "顧客課題は人手不足、判断の属人化、入力作業の多さに集まりやすい。",
                "購買要因はROI、セキュリティ、導入後サポート、社内説明のしやすさ。",
                "未充足ニーズは業界固有の言葉や帳票に沿った実装に残る可能性。",
            ],
            [
                "現場担当者向けの小さな成功体験から導入を広げる。",
                "経営者向けには削減時間や売上貢献を数値で示す。",
            ],
            [
                "現場の運用変更が大きいと利用が定着しない。",
                "顧客課題が曖昧なまま機能先行で作ると商談化しにくい。",
            ],
        )

    def _regulation_result(
        self, request: AnalysisRequest, focus: str, timeframe: str
    ) -> dict[str, Any]:
        return self._base(
            "RegulationAgent",
            f"{request.region}での規制・業界ルールは参入判断の前提条件。現時点では一般論ベースの仮説に留まる。",
            [
                "個人情報、データ保護、業法、表示規制の確認が必要。",
                "許認可が必要な領域か、支援ツールとして扱える領域かで参入難易度が変わる。",
                "規制変更の時点と適用範囲は公式情報で検証する必要がある。",
            ],
            [
                "規制対応を標準機能に含めると信頼性の差別化になる。",
                "業界団体や専門家監修を早期に組み込む。",
            ],
            [
                "法令解釈を誤ると販売停止や信用低下につながる。",
                "地域差のあるルールを見落とす可能性がある。",
            ],
        )

    def _technology_result(
        self, request: AnalysisRequest, focus: str, timeframe: str
    ) -> dict[str, Any]:
        return self._base(
            "TechnologyAgent",
            f"技術面では既存SaaS連携、データ品質、セキュリティ、運用監視がMVP後の成否を左右するという仮説。",
            [
                "新規参入者は汎用AI/API、RAG、ワークフロー自動化を組み合わせやすい。",
                "価値の源泉はモデル性能だけでなく、業界データ構造と業務UIにある。",
                "精度評価、権限管理、監査ログを初期から設計に入れる必要がある。",
            ],
            [
                "既存ツール連携を優先し、顧客の移行負担を下げる。",
                "業界固有テンプレートを積み上げて模倣しにくくする。",
            ],
            [
                "データ品質が低いとAI出力の信頼性が落ちる。",
                "技術要件を過剰に広げるとMVPが重くなる。",
            ],
        )

    def _risk_result(
        self, request: AnalysisRequest, focus: str, timeframe: str
    ) -> dict[str, Any]:
        return self._base(
            "RiskAgent",
            f"最大リスクは、需要・規制・競争・運用負荷のいずれかを実データなしに楽観視すること。",
            [
                "市場リスクは支払い意思の不足と導入優先度の低さ。",
                "競争リスクは大手のバンドル販売と既存ベンダーの囲い込み。",
                "オペレーションリスクは導入支援、問い合わせ、例外対応の肥大化。",
            ],
            [
                "リスクを限定できる小規模PoCから始める。",
                "撤退条件を事前に決めて検証コストを抑える。",
            ],
            [
                "PoCで成果指標が出ない場合、営業戦略の見直しが必要。",
                "サポート負荷を価格に織り込めないと利益率が下がる。",
            ],
        )

    def _generic_result(
        self, request: AnalysisRequest, focus: str, timeframe: str
    ) -> dict[str, Any]:
        return self._base(
            "UnknownAgent",
            "未定義Agentのため一般的な分析結果を返しています。",
            ["Agent定義の追加が必要。"],
            ["追加Agentとして拡張できる。"],
            ["責務が曖昧なAgentは結果品質が安定しない。"],
        )

    def _base(
        self,
        agent_name: str,
        summary: str,
        key_findings: list[str],
        opportunities: list[str],
        risks: list[str],
    ) -> dict[str, Any]:
        return {
            "agentName": agent_name,
            "summary": summary,
            "keyFindings": key_findings,
            "opportunities": opportunities,
            "risks": risks,
            "confidence": 0.58,
            "gaps": [
                "外部Web検索・社内DB・ユーザー文書には未接続。",
                "sourceType=mockのため、意思決定前に一次情報で検証が必要。",
            ],
        }
