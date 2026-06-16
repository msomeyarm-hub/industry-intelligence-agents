"""Data models and lightweight schema validation for industry analysis."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


SOURCE_TYPES = {"web", "document", "mock", "manual"}
RELIABILITY_LEVELS = {"high", "medium", "low"}


class SchemaValidationError(ValueError):
    """Raised when an agent payload does not match the expected schema."""


def _require_mapping(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SchemaValidationError(f"{name} must be an object")
    return value


def _require_string(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise SchemaValidationError(f"{key} must be a non-empty string")
    return value.strip()


def _optional_string(data: dict[str, Any], key: str) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise SchemaValidationError(f"{key} must be a string when provided")
    value = value.strip()
    return value or None


def _string_list(data: dict[str, Any], key: str, required: bool = True) -> list[str]:
    if key not in data:
        if required:
            raise SchemaValidationError(f"{key} must be provided")
        return []
    value = data[key]
    if value is None and not required:
        return []
    if not isinstance(value, list):
        raise SchemaValidationError(f"{key} must be an array of strings")
    items: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str):
            raise SchemaValidationError(f"{key}[{index}] must be a string")
        item = item.strip()
        if item:
            items.append(item)
    return items


def _number_in_range(data: dict[str, Any], key: str, minimum: float, maximum: float) -> float:
    value = data.get(key)
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise SchemaValidationError(f"{key} must be a number")
    value = float(value)
    if value < minimum or value > maximum:
        raise SchemaValidationError(f"{key} must be between {minimum} and {maximum}")
    return value


def _optional_bool(data: dict[str, Any], key: str, default: bool = False) -> bool:
    value = data.get(key, default)
    if not isinstance(value, bool):
        raise SchemaValidationError(f"{key} must be a boolean when provided")
    return value


@dataclass
class AnalysisRequest:
    industry: str
    region: str
    objective: str
    timeframe: str | None = None
    focusAreas: list[str] = field(default_factory=list)
    saveReport: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AnalysisRequest":
        data = _require_mapping(data, "AnalysisRequest")
        focus_value = data.get("focusAreas", data.get("optional_focus_areas", []))
        normalized = dict(data)
        normalized["focusAreas"] = focus_value
        return cls(
            industry=_require_string(normalized, "industry"),
            region=_require_string(normalized, "region"),
            objective=_require_string(normalized, "objective"),
            timeframe=_optional_string(normalized, "timeframe"),
            focusAreas=_string_list(normalized, "focusAreas", required=False),
            saveReport=_optional_bool(normalized, "saveReport"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AgentTask:
    agentName: str
    task: str
    questions: list[str]
    expectedOutput: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AgentTask":
        data = _require_mapping(data, "AgentTask")
        return cls(
            agentName=_require_string(data, "agentName"),
            task=_require_string(data, "task"),
            questions=_string_list(data, "questions"),
            expectedOutput=_require_string(data, "expectedOutput"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Evidence:
    title: str
    quoteOrSummary: str
    sourceType: str
    reliability: str
    url: str | None = None
    publishedAt: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Evidence":
        data = _require_mapping(data, "Evidence")
        source_type = _require_string(data, "sourceType")
        if source_type not in SOURCE_TYPES:
            raise SchemaValidationError(f"sourceType must be one of {sorted(SOURCE_TYPES)}")
        reliability = _require_string(data, "reliability")
        if reliability not in RELIABILITY_LEVELS:
            raise SchemaValidationError(
                f"reliability must be one of {sorted(RELIABILITY_LEVELS)}"
            )
        return cls(
            title=_require_string(data, "title"),
            url=_optional_string(data, "url"),
            sourceType=source_type,
            publishedAt=_optional_string(data, "publishedAt"),
            quoteOrSummary=_require_string(data, "quoteOrSummary"),
            reliability=reliability,
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AgentResult:
    agentName: str
    summary: str
    keyFindings: list[str]
    opportunities: list[str]
    risks: list[str]
    evidence: list[Evidence]
    confidence: float
    gaps: list[str]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AgentResult":
        data = _require_mapping(data, "AgentResult")
        evidence_value = data.get("evidence")
        if not isinstance(evidence_value, list):
            raise SchemaValidationError("evidence must be an array")
        evidence = [Evidence.from_dict(item) for item in evidence_value]
        return cls(
            agentName=_require_string(data, "agentName"),
            summary=_require_string(data, "summary"),
            keyFindings=_string_list(data, "keyFindings"),
            opportunities=_string_list(data, "opportunities"),
            risks=_string_list(data, "risks"),
            evidence=evidence,
            confidence=_number_in_range(data, "confidence", 0.0, 1.0),
            gaps=_string_list(data, "gaps"),
        )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["evidence"] = [item.to_dict() for item in self.evidence]
        return data


@dataclass
class FinalIndustryReport:
    title: str
    executiveSummary: str
    marketOverview: str
    competitorLandscape: str
    customerInsights: str
    regulationAndBarriers: str
    technologyTrends: str
    opportunities: list[str]
    risks: list[str]
    strategicRecommendations: list[str]
    contradictionsOrUncertainties: list[str]
    nextResearchQuestions: list[str]
    sources: list[Evidence]
    markdown: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["sources"] = [item.to_dict() for item in self.sources]
        return data


@dataclass
class IndustryAnalysisRun:
    requestId: str
    request: AnalysisRequest
    tasks: list[AgentTask]
    agentResults: list[AgentResult]
    report: FinalIndustryReport
    reportDirectory: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "requestId": self.requestId,
            "request": self.request.to_dict(),
            "tasks": [task.to_dict() for task in self.tasks],
            "agentResults": [result.to_dict() for result in self.agentResults],
            "report": self.report.to_dict(),
            "reportDirectory": self.reportDirectory,
        }
