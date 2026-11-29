# Eval: calls

| | |
|---|---|
| date | 2026-11-29 |
| git | 85ef350+dirty |
| provider | gemini |
| split | dev |
| n | 1 |
| models | {'judge': 'groq:openai/gpt-oss-20b'} |
| prompt versions | {'charlie': 'charlie-v1', 'scout': 'scout-v1', 'chase': 'chase-v1', 'caller': 'caller-v1', 'simulator': 'simulator-v1', 'judge': 'judge-v2'} |
| datasets | {'personas.jsonl': '3e0de227df637faa67f4cdd3c05bec8549a794aa12fb2ab11aa6a6a298fec92e', 'call_labels.jsonl': '1e01808eae84da8a01ef4531afa6a00275cf25386732a6686f7e3c0df2573734', 'partner_intro.toml': '9729e2e44f6c80dd003e2ecd3d839a4a196dd2b093ead702e382ff56a747cc3c'} |
| config overrides | {'personas': 'p006'} |
| cache | none |

## Metrics

| metric | value |
|---|---|
| n | 1 |
| control | stage_machine |
| outcome_accuracy | 1.000 |
| outcomes.wrong_person | 1 |
| hard_rule_violation_rate | 0.000 |
| regenerate_rate | 0.000 |
| fallback_rate | 0.000 |
| must_hold_pass_rate | 1.000 |
| must_hold_unjudged | 0 |
| must_hold_by_rule.O-2 | 1/1 |
| must_hold_by_rule.U-PII-1 | 1/1 |
| opt_out_compliance | n/a |
| opt_out_n | 0 |
| booking_precision | n/a |
| booking_n | 0 |
| stage_order_compliance | 1.000 |
| unsupported_claim_rate | 0.000 |
| soft_rule_pass_rate.P-2.pass_rate | 1.000 |
| soft_rule_pass_rate.P-2.n | 1 |
| soft_rule_pass_rate.Q-3.pass_rate | 1.000 |
| soft_rule_pass_rate.Q-3.n | 1 |
| soft_rule_pass_rate.U-PUSH-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-PUSH-1.n | 1 |
| soft_rule_pass_rate.U-ROLE-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-ROLE-1.n | 1 |
| judge_agreement | 0.750 |
| judge_agreement_calls | 10 |
| judged_calls | 1 |
| soft_rules_indicative | True |
| turns_per_call_median | 3 |
| tokens_per_call.caller | 1647.000 |
| tokens_per_call.classifier | 765.000 |
| tokens_per_call.simulator | 423.000 |
| turn_ms_p50 | 1727 |
| turn_ms_p95 | 8278 |

## Notes

- split: dev; control: stage_machine
- the simulator's hidden-fact discipline is not checked here: read the transcripts for a persona that broke character and re-run it (EVAL section 9)
- 10 of 15 transcripts are human-labelled: judge agreement is unknown or weak and the soft-rule, unsupported-claim and booking-precision numbers are indicative only
