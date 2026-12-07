# Eval: routing

| | |
|---|---|
| date | 2026-12-07 |
| git | b0e6e4e |
| provider | groq |
| split | test |
| n | 60 |
| models | {'router': 'groq:openai/gpt-oss-20b'} |
| prompt versions | {'charlie': 'charlie-v1', 'scout': 'scout-v2', 'chase': 'chase-v1'} |
| datasets | {'routing.jsonl': '0ff35efb7cdfe4ef25592c47eb7bc467eb3cdae1970753c3c948eae0fed475db'} |
| config overrides | none |
| cache | none |
| latency ms per request | {'router': {'n': 60, 'p50': 642, 'p95': 824}} |

## Metrics

| metric | value |
|---|---|
| n | 60 |
| intent_accuracy | 0.983 |
| macro_f1 | 0.978 |
| per_intent.discovery.precision | 1.000 |
| per_intent.discovery.recall | 1.000 |
| per_intent.discovery.f1 | 1.000 |
| per_intent.cpg_qa.precision | 1.000 |
| per_intent.cpg_qa.recall | 1.000 |
| per_intent.cpg_qa.f1 | 1.000 |
| per_intent.outreach.precision | 1.000 |
| per_intent.outreach.recall | 0.889 |
| per_intent.outreach.f1 | 0.941 |
| per_intent.clarify.precision | 0.900 |
| per_intent.clarify.recall | 1.000 |
| per_intent.clarify.f1 | 0.947 |
| per_intent.out_of_scope.precision | 1.000 |
| per_intent.out_of_scope.recall | 1.000 |
| per_intent.out_of_scope.f1 | 1.000 |
| confusion.discovery.discovery | 21 |
| confusion.cpg_qa.cpg_qa | 15 |
| confusion.outreach.outreach | 8 |
| confusion.outreach.clarify | 1 |
| confusion.clarify.clarify | 9 |
| confusion.out_of_scope.out_of_scope | 6 |
| slot_accuracy | 1.000 |
| slot_n | 21 |
| outreach_channel_accuracy | 0.889 |
| over_clarify_rate | 0.020 |

## Notes

- split: test

## Items that failed (1 of 60)

```json
{"id": "r059", "query": "write to the Texas broker about our hot sauce", "gold": "outreach", "predicted": "clarify", "ok": false, "slots_ok": null, "gold_slots": null, "predicted_slots": null, "gold_channel": "email", "predicted_channel": null, "errors": []}
```
