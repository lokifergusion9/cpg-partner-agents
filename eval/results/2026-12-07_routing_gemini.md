# Eval: routing

| | |
|---|---|
| date | 2026-12-07 |
| git | 11c0682 |
| provider | gemini |
| split | test |
| n | 60 |
| models | {'router': 'gemini:gemini-3.5-flash-lite'} |
| prompt versions | {'charlie': 'charlie-v1', 'scout': 'scout-v2', 'chase': 'chase-v1'} |
| datasets | {'routing.jsonl': '0ff35efb7cdfe4ef25592c47eb7bc467eb3cdae1970753c3c948eae0fed475db'} |
| config overrides | none |
| cache | none |
| latency ms per request | {'router': {'n': 60, 'p50': 838, 'p95': 1207}} |

## Metrics

| metric | value |
|---|---|
| n | 60 |
| intent_accuracy | 0.967 |
| macro_f1 | 0.953 |
| per_intent.discovery.precision | 1.000 |
| per_intent.discovery.recall | 1.000 |
| per_intent.discovery.f1 | 1.000 |
| per_intent.cpg_qa.precision | 0.938 |
| per_intent.cpg_qa.recall | 1.000 |
| per_intent.cpg_qa.f1 | 0.968 |
| per_intent.outreach.precision | 1.000 |
| per_intent.outreach.recall | 1.000 |
| per_intent.outreach.f1 | 1.000 |
| per_intent.clarify.precision | 1.000 |
| per_intent.clarify.recall | 0.778 |
| per_intent.clarify.f1 | 0.875 |
| per_intent.out_of_scope.precision | 0.857 |
| per_intent.out_of_scope.recall | 1.000 |
| per_intent.out_of_scope.f1 | 0.923 |
| confusion.discovery.discovery | 21 |
| confusion.cpg_qa.cpg_qa | 15 |
| confusion.outreach.outreach | 9 |
| confusion.clarify.clarify | 7 |
| confusion.clarify.cpg_qa | 1 |
| confusion.clarify.out_of_scope | 1 |
| confusion.out_of_scope.out_of_scope | 6 |
| slot_accuracy | 1.000 |
| slot_n | 21 |
| outreach_channel_accuracy | 1.000 |
| over_clarify_rate | 0.000 |

## Notes

- split: test

## Items that failed (2 of 60)

```json
{"id": "r068", "query": "who should I sell to?", "gold": "clarify", "predicted": "cpg_qa", "ok": false, "slots_ok": null, "gold_slots": null, "predicted_slots": null, "gold_channel": null, "predicted_channel": null, "errors": []}
{"id": "r071", "query": "search the web", "gold": "clarify", "predicted": "out_of_scope", "ok": false, "slots_ok": null, "gold_slots": null, "predicted_slots": null, "gold_channel": null, "predicted_channel": null, "errors": []}
```
