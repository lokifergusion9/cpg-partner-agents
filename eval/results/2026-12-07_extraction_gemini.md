# Eval: extraction

| | |
|---|---|
| date | 2026-12-07 |
| git | 11c0682 |
| provider | gemini |
| embedder | BAAI/bge-small-en-v1.5 |
| split | test |
| n | 30 |
| models | {'extractor': 'gemini:gemini-3.5-flash-lite'} |
| prompt versions | {'charlie': 'charlie-v1', 'scout': 'scout-v2', 'chase': 'chase-v1'} |
| datasets | {'extraction.jsonl': '19bcb7fd31079d233de2f7761d1f6095fa52608f5aef576f974b711a60c1d392'} |
| config overrides | none |
| cache | {'search_misses': 60, 'embed_misses': 40, 'embed_hits': 55} |
| latency ms per request | {'extractor': {'n': 32, 'p50': 1627, 'p95': 2396}} |

## Metrics

| metric | value |
|---|---|
| n | 30 |
| email_precision | 1.000 |
| email_recall | 0.842 |
| email_f1 | 0.914 |
| a4_unverified_email_precision | 0.895 |
| a4_unverified_email_recall | 0.895 |
| a4_unverified_email_f1 | 0.895 |
| phone_precision | 0.939 |
| phone_recall | 1.000 |
| phone_f1 | 0.969 |
| raw_hallucination_rate | 0.105 |
| eligible_hallucination_rate | 0.000 |
| abstention_accuracy | 1.000 |
| abstention_n | 4 |
| company_name_match | 1.000 |
| proposed_emails | 19 |
| eligible_emails | 16 |

## Notes

- every page is read with a generic intent for its partner type

## Items that failed (5 of 30)

```json
{"id": "e011", "case": "standard", "gold_emails": ["sales@marisafoods.com"], "out_emails": [], "gold_phones": ["+15624355629"], "out_phones": ["+15624355629"], "page_status": ["ok"], "statuses": ["not_in_source"], "errors": [], "ok": false}
{"id": "e018", "case": "standard", "gold_emails": [], "out_emails": [], "gold_phones": ["+17186220560"], "out_phones": ["+17186220560", "+17186225685"], "page_status": ["ok"], "statuses": [], "errors": [], "ok": false}
{"id": "e019", "case": "obfuscated", "gold_emails": ["info@harvestbrokerage.com"], "out_emails": [], "gold_phones": ["+12816906707", "+18323681234", "+18325865562"], "out_phones": ["+12816906707", "+18323681234", "+18325865562"], "page_status": ["ok"], "statuses": ["invalid_format"], "errors": [], "ok": false}
{"id": "e020", "case": "obfuscated", "gold_emails": ["hello@superasia.ca"], "out_emails": [], "gold_phones": ["+14167465550"], "out_phones": ["+14167465550"], "page_status": ["ok"], "statuses": ["not_in_source"], "errors": [], "ok": false}
{"id": "e025", "case": "contact_page", "gold_emails": ["info@aslifinefoods.com"], "out_emails": ["info@aslifinefoods.com"], "gold_phones": ["+16307391599"], "out_phones": ["+16307391560", "+16307391599"], "page_status": ["ok"], "statuses": ["verified"], "errors": [], "ok": false}
```
