# Eval: e2e

| | |
|---|---|
| date | 2026-11-26 |
| git | 68dd69b+dirty |
| provider | none |
| split | test |
| n | 10 |
| models | none called |
| prompt versions | {'charlie': 'charlie-v1', 'scout': 'scout-v1', 'chase': 'chase-v1'} |
| datasets | {'e2e.jsonl': 'fe79f3c26e849df4c38af89e4e59d102b57bb1ec1cd4055d4c2cfc803b0f7a4e'} |
| config overrides | {'llm_rpm_limit': '3'} |
| cache | none |

## Metrics

| metric | value |
|---|---|
| n | 10 |
| latency_ms_p50 | 61357 |
| latency_ms_p95 | 186305 |
| stage_ms.ask_clarification.p50 | 0 |
| stage_ms.ask_clarification.p95 | 0 |
| stage_ms.charlie_route.p50 | 6102 |
| stage_ms.charlie_route.p95 | 9632 |
| stage_ms.rate_gate.p50 | 0 |
| stage_ms.rate_gate.p95 | 0 |
| stage_ms.scout_evidence.p50 | 394 |
| stage_ms.scout_evidence.p95 | 501 |
| stage_ms.scout_extract.p50 | 45233 |
| stage_ms.scout_extract.p95 | 49353 |
| stage_ms.scout_fetch.p50 | 6811 |
| stage_ms.scout_fetch.p95 | 61062 |
| stage_ms.scout_index.p50 | 5437 |
| stage_ms.scout_index.p95 | 109532 |
| stage_ms.scout_report.p50 | 0 |
| stage_ms.scout_report.p95 | 1 |
| stage_ms.scout_search.p50 | 2649 |
| stage_ms.scout_search.p95 | 4116 |
| stage_ms.scout_verify.p50 | 35 |
| stage_ms.scout_verify.p95 | 92 |
| yield_median | 1.000 |
| verified_ratio | 0.413 |
| tokens_per_run.extractor | 14676.200 |
| tokens_per_run.router | 861.200 |
| errors | 20 |

## Notes

- live web: these numbers are latency and yield, not accuracy (EVAL 1, rule 6)
- cost is not estimated: the config has no price table yet

## Items that failed (4 of 10)

```json
{"id": "q03", "query": "gluten-free snack retailers in Texas", "intent": "clarify", "total_ms": 4313, "leads": 0, "eligible": 0, "errors": ["model_error"], "ok": false}
{"id": "q07", "query": "specialty sauce retailers in Washington", "intent": "discovery", "total_ms": 119427, "leads": 3, "eligible": 0, "errors": ["http_error", "model_error", "model_error"], "ok": false}
{"id": "q09", "query": "health food stores in Bengaluru that stock packaged snacks", "intent": "clarify", "total_ms": 5405, "leads": 0, "eligible": 0, "errors": ["model_error"], "ok": false}
{"id": "q10", "query": "plant-based beverage brokers in New York", "intent": "discovery", "total_ms": 79939, "leads": 1, "eligible": 0, "errors": ["model_error", "model_error"], "ok": false}
```
