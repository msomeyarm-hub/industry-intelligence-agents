# Industry Intelligence Agents

Offline-first multi-agent MVP for generating structured industry analysis reports.

The project takes an industry, region, objective, timeframe, and focus areas, then
runs several specialist agents over a mock evidence provider. It is designed as a
safe starting point for maintainer automation, research workflow prototyping, and
future integration with real source providers.

## What It Does

- Creates a task plan for six specialist agents:
  - MarketAgent
  - CompetitorAgent
  - CustomerAgent
  - RegulationAgent
  - TechnologyAgent
  - RiskAgent
- Runs agents in parallel.
- Validates agent outputs with lightweight schema checks.
- Produces a final report in Markdown and JSON.
- Saves reproducible report artifacts under `reports/industry-analysis/`.
- Works without API keys by default through `MockLLMClient` and
  `MockSourceProvider`.

## Important Limitation

The default provider is mock-only. Reports with `sourceType=mock` are useful for
workflow design and hypothesis generation, but they are not factual research.
Validate all findings against real sources before using them for business,
financial, legal, hiring, or investment decisions.

## Quickstart

Requirements:

- Python 3.10+

Run the CLI from the repository root:

```zsh
python3 -m industry_analysis.cli \
  --industry "生成AI SaaS" \
  --region "日本" \
  --objective "新規事業参入判断" \
  --timeframe "直近12ヶ月" \
  --focus-area "競合" \
  --focus-area "顧客課題" \
  --focus-area "規制" \
  --focus-area "技術トレンド"
```

You can also pass focus areas as a comma-separated value:

```zsh
python3 -m industry_analysis.cli \
  --industry "AI coding tools" \
  --region "Global" \
  --objective "Open source roadmap planning" \
  --timeframe "next 12 months" \
  --focus-areas "competition,developer workflow,security" \
  --format markdown
```

Skip file output when you only want stdout:

```zsh
python3 -m industry_analysis.cli \
  --industry "AI coding tools" \
  --region "Global" \
  --objective "Open source roadmap planning" \
  --no-save
```

## Saved Artifacts

By default, saved reports go to:

```text
reports/industry-analysis/{yyyy-mm-dd}_{industry}_{region}_{objective}/
```

Each run writes:

- `request.json`
- `agent-results.json`
- `final-report.json`
- `final-report.md`

If a directory already exists, the saver appends `_2`, `_3`, and so on.

## Run Tests

```zsh
python3 -m unittest discover -s tests
```

The test suite uses only mock providers and does not need network access or API
keys.

## Project Structure

```text
industry_analysis/
  agents.py      # LeaderAgent and WorkerAgent orchestration
  cli.py         # CLI entry point
  models.py      # dataclasses and schema validation
  providers.py   # mock provider interfaces
  service.py     # reusable application entry point
  storage.py     # report persistence helpers
tests/
  test_industry_analysis.py
docs/
  industry-intelligence-analysis.md
```

## Maintainer Automation Ideas

This repo is intentionally small enough for coding agents to help with:

- Pull request review and test coverage suggestions.
- Issue triage for provider integrations.
- Documentation updates from usage examples.
- Security review of future real-source connectors.
- Release checklist generation.

## Roadmap

- Add a real web/source provider interface implementation.
- Add pluggable LLM provider adapters.
- Add confidence scoring based on evidence quality.
- Add richer report templates.
- Add examples for API or scheduled automation usage.

## License

MIT. See [LICENSE](LICENSE).
