# Industry Intelligence Multi-Agent Analysis

業界名、対象地域、分析目的を入力し、LeaderAgentが複数の専門Agentに調査観点を分配して、Markdown形式の業界横断レポートを生成するMVPです。

このリポジトリにはAPIサーバーやフロントエンドがないため、まずは外部APIキーなしで動くCLIとして実装しています。現状の根拠取得とLLM呼び出しはMockProviderです。出力と保存ファイルでは `sourceType=mock` と表示され、意思決定前に実在ソースで検証する前提です。

## 実行例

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

CLI実行時は、MarkdownとJSONを標準で保存します。

```zsh
python3 -m industry_analysis.cli \
  --industry "生成AI SaaS" \
  --region "日本" \
  --objective "新規事業参入判断" \
  --timeframe "直近12ヶ月" \
  --focus-areas "競合,顧客課題,規制,技術トレンド"
```

保存先は次の形式です。

```text
reports/industry-analysis/{yyyy-mm-dd}_{industry}_{region}_{objective}/
```

ファイル名に使いにくい記号や空白は安全な文字に置き換えます。同じ条件で同じ日に複数回実行した場合は、末尾に `_2` のような番号を付けて別ディレクトリに保存します。

保存されるファイル:

- `request.json`: 入力内容
- `agent-results.json`: 各Agentの分析結果
- `final-report.json`: 最終レポートのJSON
- `final-report.md`: 最終レポートのMarkdown

保存しない場合:

```zsh
python3 -m industry_analysis.cli \
  --industry "生成AI SaaS" \
  --region "日本" \
  --objective "新規事業参入判断" \
  --no-save
```

将来APIから使う場合は、入力JSONに `saveReport: true` を渡すと同じ形式で保存できます。

## 構成

- `LeaderAgent`: 分析計画、WorkerAgent並列実行、統合、Markdown生成
- `MarketAgent`: 市場規模、成長率、需要動向、主要セグメント
- `CompetitorAgent`: 主要プレイヤー、競争優位、価格帯、ポジショニング
- `CustomerAgent`: 顧客課題、購買要因、未充足ニーズ
- `RegulationAgent`: 法規制、政策、業界ルール、参入障壁
- `TechnologyAgent`: 技術トレンド、代替技術、技術要件
- `RiskAgent`: 市場、競争、法規制、オペレーションのリスク

## テスト

```zsh
python3 -m unittest discover -s tests
```

テストはMockLLMClientとMockSourceProviderだけを使うため、外部APIキーなしで通ります。
