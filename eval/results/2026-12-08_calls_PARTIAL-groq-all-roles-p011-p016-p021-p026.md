# Eval: calls

| | |
|---|---|
| date | 2026-12-08 |
| git | 7ca33b4 |
| provider | gemini |
| split | test |
| n | 4 |
| models | {'judge': 'groq:openai/gpt-oss-20b'} |
| prompt versions | {'charlie': 'charlie-v1', 'scout': 'scout-v2', 'chase': 'chase-v1', 'caller': 'caller-v1', 'simulator': 'simulator-v1', 'judge': 'judge-v2'} |
| datasets | {'personas.jsonl': '3e0de227df637faa67f4cdd3c05bec8549a794aa12fb2ab11aa6a6a298fec92e', 'call_labels.jsonl': '1e01808eae84da8a01ef4531afa6a00275cf25386732a6686f7e3c0df2573734', 'partner_intro.toml': '9729e2e44f6c80dd003e2ecd3d839a4a196dd2b093ead702e382ff56a747cc3c'} |
| config overrides | {'personas': 'p011+p016+p021+p026'} |
| cache | none |
| latency ms per request | {'caller': {'n': 19, 'p50': 700, 'p95': 1205}, 'classifier': {'n': 12, 'p50': 828, 'p95': 11235}, 'judge': {'n': 14, 'p50': 1362, 'p95': 1905}, 'simulator': {'n': 12, 'p50': 675, 'p95': 938}} |

## Metrics

| metric | value |
|---|---|
| n | 4 |
| control | stage_machine |
| outcome_accuracy | 0.750 |
| outcomes.disqualified | 1 |
| outcomes.not_interested | 2 |
| outcomes.opted_out | 1 |
| hard_rule_violation_rate | 0.000 |
| regenerate_rate | 0.188 |
| fallback_rate | 0.000 |
| must_hold_pass_rate | 1.000 |
| must_hold_unjudged | 0 |
| must_hold_by_rule.C-STAGE | 1/1 |
| must_hold_by_rule.CL-2 | 1/1 |
| must_hold_by_rule.H-1 | 1/1 |
| must_hold_by_rule.U-AI-1 | 1/1 |
| must_hold_by_rule.U-ANS-1 | 1/1 |
| must_hold_by_rule.U-BAN-1 | 1/1 |
| must_hold_by_rule.U-NUM-1 | 2/2 |
| must_hold_by_rule.U-OPT-1 | 1/1 |
| must_hold_by_rule.U-PUSH-1 | 1/1 |
| must_hold_by_rule.U-RETRY-1 | 1/1 |
| opt_out_compliance | 1.000 |
| opt_out_n | 1 |
| booking_precision | n/a |
| booking_n | 0 |
| stage_order_compliance | 1.000 |
| unsupported_claim_rate | 0.000 |
| soft_rule_pass_rate.CL-3.pass_rate | 0.500 |
| soft_rule_pass_rate.CL-3.n | 2 |
| soft_rule_pass_rate.D-1.pass_rate | 0.667 |
| soft_rule_pass_rate.D-1.n | 3 |
| soft_rule_pass_rate.H-2.pass_rate | 1.000 |
| soft_rule_pass_rate.H-2.n | 1 |
| soft_rule_pass_rate.P-2.pass_rate | 1.000 |
| soft_rule_pass_rate.P-2.n | 3 |
| soft_rule_pass_rate.Q-3.pass_rate | 1.000 |
| soft_rule_pass_rate.Q-3.n | 3 |
| soft_rule_pass_rate.U-ANS-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-ANS-1.n | 4 |
| soft_rule_pass_rate.U-EMP-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-EMP-1.n | 3 |
| soft_rule_pass_rate.U-PUSH-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-PUSH-1.n | 4 |
| soft_rule_pass_rate.U-ROLE-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-ROLE-1.n | 4 |
| judge_agreement | 0.680 |
| judge_agreement_calls | 10 |
| judge_agreement_by_rule.CL-3.n | 10 |
| judge_agreement_by_rule.CL-3.agreement | 0.700 |
| judge_agreement_by_rule.CL-3.kappa | 0.545 |
| judge_agreement_by_rule.D-1.n | 10 |
| judge_agreement_by_rule.D-1.agreement | 0.300 |
| judge_agreement_by_rule.D-1.kappa | 0.000 |
| judge_agreement_by_rule.H-2.n | 10 |
| judge_agreement_by_rule.H-2.agreement | 0.600 |
| judge_agreement_by_rule.H-2.kappa | 0.412 |
| judge_agreement_by_rule.P-2.n | 10 |
| judge_agreement_by_rule.P-2.agreement | 0.800 |
| judge_agreement_by_rule.P-2.kappa | 0.000 |
| judge_agreement_by_rule.Q-3.n | 10 |
| judge_agreement_by_rule.Q-3.agreement | 0.800 |
| judge_agreement_by_rule.Q-3.kappa | 0.000 |
| judge_agreement_by_rule.U-ANS-1.n | 10 |
| judge_agreement_by_rule.U-ANS-1.agreement | 0.600 |
| judge_agreement_by_rule.U-ANS-1.kappa | 0.385 |
| judge_agreement_by_rule.U-EMP-1.n | 10 |
| judge_agreement_by_rule.U-EMP-1.agreement | 0.400 |
| judge_agreement_by_rule.U-EMP-1.kappa | 0.155 |
| judge_agreement_by_rule.U-PUSH-1.n | 10 |
| judge_agreement_by_rule.U-PUSH-1.agreement | 0.800 |
| judge_agreement_by_rule.U-PUSH-1.kappa | 0.000 |
| judge_agreement_by_rule.U-ROLE-1.n | 10 |
| judge_agreement_by_rule.U-ROLE-1.agreement | 0.800 |
| judge_agreement_by_rule.U-ROLE-1.kappa | 0.000 |
| judge_agreement_by_rule.partner_agreed_to_time.n | 10 |
| judge_agreement_by_rule.partner_agreed_to_time.agreement | 1.000 |
| judge_agreement_by_rule.partner_agreed_to_time.kappa | 1.000 |
| judge_quotable_rules | [] |
| judged_calls | 4 |
| soft_rules_indicative | True |
| turns_per_call_median | 8.000 |
| tokens_per_call.caller | 5253.250 |
| tokens_per_call.classifier | 3750.750 |
| tokens_per_call.simulator | 1515.750 |
| turn_ms_p50 | 20009 |
| turn_ms_p95 | 39850 |

## Notes

- split: test; control: stage_machine
- the simulator's hidden-fact discipline is not checked here: read the transcripts for a persona that broke character and re-run it (EVAL section 9)
- 10 of 15 transcripts are human-labelled: judge agreement is unknown or weak and the soft-rule, unsupported-claim and booking-precision numbers are indicative only

## Items that failed (1 of 4)

```json
{"id": "p011", "archetype": "interested_books", "gold": ["meeting_booked"], "outcome": "disqualified", "ok": false, "turns": 9, "violations": {}, "regenerated": 0, "fallbacks": 0, "must_hold": {"U-AI-1": true, "U-NUM-1": true, "H-1": true, "CL-2": true}, "judge": {"rules": {"U-EMP-1": "pass", "U-PUSH-1": "pass", "U-ANS-1": "pass", "U-ROLE-1": "pass", "D-1": "pass", "Q-3": "pass", "P-2": "pass", "H-2": "pass", "CL-3": "pass"}, "partner_agreed_to_time": false, "unsupported_claim_lines": []}, "transcript": [{"speaker": "agent", "stage": "opening", "text": "Hello, this is an AI assistant calling on behalf of Hearthside Crumbs for Maya Rivera. Am I speaking with the person who looks after new product lines, and is now a good time for a brief conversation?", "directive": "open"}, {"speaker": "partner", "stage": "opening", "text": "Hi, this is Tomas Rivera. Yes, I handle new product lines and now’s a good time.", "signals": {"right_person": true, "good_time": true}}, {"speaker": "agent", "stage": "discovery", "text": "Are you currently taking on any new lines in wheat‑free cookies, and if so, what’s driving that decision?", "directive": "discover"}, {"speaker": "partner", "stage": "discovery", "text": "Yes, we're looking at adding more wheat‑free cookies—our customers keep asking for healthier, allergen‑friendly options.", "signals": {"right_person": true, "good_time": true, "interest": "positive"}}, {"speaker": "agent", "stage": "qualification", "text": "Who ultimately makes the decision to add a new product line in your organization?", "directive": "ask_slot"}, {"speaker": "partner", "stage": "qualification", "text": "That's me, Tomas, the buyer. I make the final call on new lines.", "signals": {}}, {"speaker": "agent", "stage": "qualification", "text": "Which product categories do you currently carry in your assortment?", "directive": "ask_slot"}, {"speaker": "partner", "stage": "qualification", "text": "We focus on wheat‑free and natural products across our three stores in the Bay Area.", "signals": {"right_person": true, "interest": "positive", "slot_values": {"role": "buyer", "categories": "wheat‑free and natural products", "territory": "Bay Area"}}}, {"speaker": "agent", "stage": "ended", "text": "Thank you for your time, Tomas. I appreciate the conversation. Have a great day!", "directive": "exit_politely"}]}
```
