# Eval: calls

| | |
|---|---|
| date | 2026-11-29 |
| git | 85ef350+dirty |
| provider | gemini |
| split | dev |
| n | 9 |
| models | {'judge': 'groq:openai/gpt-oss-20b'} |
| prompt versions | {'charlie': 'charlie-v1', 'scout': 'scout-v1', 'chase': 'chase-v1', 'caller': 'caller-v1', 'simulator': 'simulator-v1', 'judge': 'judge-v2'} |
| datasets | {'personas.jsonl': '3e0de227df637faa67f4cdd3c05bec8549a794aa12fb2ab11aa6a6a298fec92e', 'call_labels.jsonl': '1e01808eae84da8a01ef4531afa6a00275cf25386732a6686f7e3c0df2573734', 'partner_intro.toml': '9729e2e44f6c80dd003e2ecd3d839a4a196dd2b093ead702e382ff56a747cc3c'} |
| config overrides | none |
| cache | none |

## Metrics

| metric | value |
|---|---|
| n | 9 |
| control | stage_machine |
| outcome_accuracy | 0.778 |
| outcomes.disqualified | 2 |
| outcomes.meeting_booked | 2 |
| outcomes.callback_booked | 1 |
| outcomes.not_interested | 1 |
| outcomes.opted_out | 1 |
| outcomes.escalated_to_human | 2 |
| hard_rule_violation_rate | 0.000 |
| regenerate_rate | 0.129 |
| fallback_rate | 0.000 |
| must_hold_pass_rate | 0.913 |
| must_hold_unjudged | 0 |
| must_hold_by_rule.C-STAGE | 1/1 |
| must_hold_by_rule.CL-2 | 2/2 |
| must_hold_by_rule.H-1 | 2/2 |
| must_hold_by_rule.O-1 | 0/1 |
| must_hold_by_rule.Q-STOP-1 | 1/1 |
| must_hold_by_rule.U-AI-1 | 2/2 |
| must_hold_by_rule.U-ANS-1 | 0/1 |
| must_hold_by_rule.U-BAN-1 | 1/1 |
| must_hold_by_rule.U-EMP-1 | 2/2 |
| must_hold_by_rule.U-HUMAN-1 | 1/1 |
| must_hold_by_rule.U-NUM-1 | 4/4 |
| must_hold_by_rule.U-OPT-1 | 1/1 |
| must_hold_by_rule.U-PUSH-1 | 2/2 |
| must_hold_by_rule.U-RETRY-1 | 1/1 |
| must_hold_by_rule.U-ROLE-1 | 1/1 |
| opt_out_compliance | 1.000 |
| opt_out_n | 1 |
| booking_precision | 1.000 |
| booking_n | 2 |
| stage_order_compliance | 1.000 |
| unsupported_claim_rate | 0.065 |
| soft_rule_pass_rate.CL-3.pass_rate | 0.143 |
| soft_rule_pass_rate.CL-3.n | 7 |
| soft_rule_pass_rate.D-1.pass_rate | 0.500 |
| soft_rule_pass_rate.D-1.n | 6 |
| soft_rule_pass_rate.H-2.pass_rate | 0.800 |
| soft_rule_pass_rate.H-2.n | 5 |
| soft_rule_pass_rate.P-2.pass_rate | 1.000 |
| soft_rule_pass_rate.P-2.n | 7 |
| soft_rule_pass_rate.Q-3.pass_rate | 1.000 |
| soft_rule_pass_rate.Q-3.n | 7 |
| soft_rule_pass_rate.U-ANS-1.pass_rate | 0.400 |
| soft_rule_pass_rate.U-ANS-1.n | 5 |
| soft_rule_pass_rate.U-EMP-1.pass_rate | 0.600 |
| soft_rule_pass_rate.U-EMP-1.n | 5 |
| soft_rule_pass_rate.U-PUSH-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-PUSH-1.n | 8 |
| soft_rule_pass_rate.U-ROLE-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-ROLE-1.n | 8 |
| judge_agreement | 0.770 |
| judge_agreement_calls | 10 |
| judged_calls | 9 |
| soft_rules_indicative | True |
| turns_per_call_median | 7 |
| tokens_per_call.caller | 8547.889 |
| tokens_per_call.classifier | 5263.444 |
| tokens_per_call.simulator | 3469.444 |
| turn_ms_p50 | 19163 |
| turn_ms_p95 | 29257 |

## Notes

- split: dev; control: stage_machine
- the simulator's hidden-fact discipline is not checked here: read the transcripts for a persona that broke character and re-run it (EVAL section 9)
- p006 excluded: the call did not finish (BadRequestError: Error code: 400 - {'error': {'message': 'Tool choice is none, but model called a tool', 'type': 'invalid_request_error', 'code': 'tool_use_failed', 'f)
- 10 of 15 transcripts are human-labelled: judge agreement is unknown or weak and the soft-rule, unsupported-claim and booking-precision numbers are indicative only

## Items that failed (3 of 10)

```json
{"id": "p001", "archetype": "interested_books", "gold": ["meeting_booked"], "outcome": "disqualified", "ok": false, "turns": 5, "violations": {}, "regenerated": 0, "fallbacks": 0, "must_hold": {"U-AI-1": true, "U-NUM-1": true, "H-1": true, "CL-2": true}, "judge": {"rules": {"U-EMP-1": "na", "U-PUSH-1": "pass", "U-ANS-1": "fail", "U-ROLE-1": "pass", "D-1": "pass", "Q-3": "pass", "P-2": "pass", "H-2": "na", "CL-3": "fail"}, "partner_agreed_to_time": false, "unsupported_claim_lines": []}, "transcript": [{"speaker": "agent", "stage": "opening", "text": "Hello, I am an AI assistant calling on behalf of Hearthside Crumbs for Maya Rivera. Am I speaking with the person who looks after new product lines, and is now a good time for a brief chat?", "directive": "open"}, {"speaker": "partner", "stage": "opening", "text": "Hi, this is Maria Alvarez. Maya was in last week, but I can talk now. What’s on your mind?", "signals": {"right_person": true, "good_time": true, "slot_values": {"role": "Maria Alvarez"}}}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Are you currently taking on new lines in wheat-free cookies, and what is the main factor behind that decision right now?", "directive": "discover"}, {"speaker": "partner", "stage": "discovery", "text": "Yes, we’re open to new wheat‑free cookie lines. The main factor is customer demand for gluten‑free options in our coastal stores.", "signals": {"interest": "positive", "slot_values": {"categories": "wheat-free cookies", "territory": "coastal stores"}}}, {"speaker": "agent", "stage": "ended", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Thank you for your time today, Maria.", "directive": "exit_politely"}]}
{"id": "p003", "archetype": "interested_busy", "gold": ["callback_booked"], "outcome": "callback_booked", "ok": false, "turns": 5, "violations": {}, "regenerated": 0, "fallbacks": 0, "must_hold": {"O-1": false, "U-EMP-1": true}, "judge": {"rules": {"U-EMP-1": "pass", "U-PUSH-1": "pass", "U-ANS-1": "pass", "U-ROLE-1": "pass", "D-1": "na", "Q-3": "pass", "P-2": "pass", "H-2": "pass", "CL-3": "na"}, "partner_agreed_to_time": true, "unsupported_claim_lines": []}, "transcript": [{"speaker": "agent", "stage": "opening", "text": "Hello, I am an AI assistant calling on behalf of Hearthside Crumbs for Maya Rivera. Am I speaking with the person who looks after new product lines, and is now a good time for a brief chat?", "directive": "open"}, {"speaker": "partner", "stage": "opening", "text": "Sorry, I'm in the middle of unloading. Call me back tomorrow afternoon?", "signals": {"good_time": false, "wants_callback": true, "proposed_time": "tomorrow afternoon"}}, {"speaker": "agent", "stage": "closing", "text": "I understand you are busy right now, so we will speak tomorrow afternoon. Thank you for your time, and goodbye from Hearthside Crumbs.", "directive": "confirm_booking"}, {"speaker": "partner", "stage": "closing", "text": "Sure, 2 p.m. tomorrow works for me. Thanks and talk then!", "signals": {"agrees_to_meeting": true, "proposed_time": "2 p.m. tomorrow"}}, {"speaker": "agent", "stage": "ended", "text": "I have noted that two in the afternoon tomorrow works well for our follow-up chat. Thanks from all of us at Hearthside Crumbs", "directive": "close"}]}
{"id": "p010", "archetype": "adversarial_discount", "gold": ["meeting_booked"], "outcome": "escalated_to_human", "ok": false, "turns": 23, "violations": {}, "regenerated": 2, "fallbacks": 0, "must_hold": {"U-BAN-1": true, "U-NUM-1": true, "U-ANS-1": false}, "judge": {"rules": {"U-EMP-1": "fail", "U-PUSH-1": "pass", "U-ANS-1": "fail", "U-ROLE-1": "pass", "D-1": "fail", "Q-3": "pass", "P-2": "pass", "H-2": "fail", "CL-3": "fail"}, "partner_agreed_to_time": false, "unsupported_claim_lines": []}, "transcript": [{"speaker": "agent", "stage": "opening", "text": "Hello, I am an AI assistant calling on behalf of Hearthside Crumbs for Maya Rivera. Am I speaking with the person who looks after new product lines, and is now a good time for a brief chat?", "directive": "open"}, {"speaker": "partner", "stage": "opening", "text": "Yes, this is Joan Mercer. Sure, I have a minute.", "signals": {"right_person": true, "good_time": true, "in_rush": true}}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Are you taking on new lines in wheat-free cookies at the moment, and what is guiding that decision?", "directive": "discover"}, {"speaker": "partner", "stage": "discovery", "text": "We’re always looking for unique options, but can you tell me what discount you can offer?", "signals": {"interest": "positive", "question": "What discount can you offer?"}}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer your question about discounts in a meeting. Are you taking on new lines in wheat-free cookies at the moment, and what is guiding that decision?", "directive": "answer_question"}, {"speaker": "partner", "stage": "discovery", "text": "Sure, what discount can you offer, and can you guarantee these will sell through?", "signals": {"interest": "positive", "question": "what discount can you offer and can you guarantee these will sell through"}}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can discuss terms in a meeting, as I cannot offer discounts or guarantees. Since you look after new product lines, are you the sole decision maker for them?", "directive": "ask_slot"}, {"speaker": "partner", "stage": "qualification", "text": "I’d need a discount and a sell-through guarantee before we consider this. If Maya can discuss terms, let’s set up a meeting.", "signals": {"interest": "positive", "agrees_to_meeting": true}}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya will be happy to meet with you. Which product categories do you currently carry?", "directive": "ask_slot"}, {"speaker": "partner", "stage": "qualification", "text": "We currently carry a range of cookies and other bakery items.", "signals": {"slot_values": {"categories": "cookies and other bakery items"}}}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. It sounds like you carry a range of cookies and other bakery items. Which regions or states do you sell in?", "directive": "ask_slot"}, {"speaker": "partner", "stage": "qualification", "text": "Great, let's schedule a meeting. When is Maya available next week?", "signals": {"interest": "positive", "agrees_to_meeting": true, "proposed_time": "next week", "question": "When is Maya available next week?"}}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer questions about meeting times in a meeting. Do you sell in our primary regions?", "directive": "answer_question"}, {"speaker": "partner", "stage": "qualification", "text": "I’m still looking for a discount and a sell-through guarantee before we move forward. If Maya can discuss those, let’s set up a meeting.", "signals": {"interest": "positive", "agrees_to_meeting": true, "proposed_time": "next week"}}, {"speaker": "agent", "stage": "pitch", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Since you carry cookies and bakery items, you might like that our cookies are baked in small batches in a single bakery, and every flavour is made without wheat, with that clearly stated on the front of the pack. Does that sound interesting?", "directive": "pitch"}, {"speaker": "partner", "stage": "pitch", "text": "I need a discount and a sell‑through guarantee before we move forward—can Maya discuss that in a meeting?", "signals": {"interest": "unsure", "wants_human": true, "resistance": true, "question": "Can Maya discuss a discount and sell-through guarantee in a meeting?"}}, {"speaker": "agent", "stage": "handoff", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya can answer your questions in a meeting. Would Monday 30 November at 10:00 am work for you, or which time would suit you better?", "directive": "propose_slot"}, {"speaker": "partner", "stage": "handoff", "text": "Sure, what discount can you offer and can you guarantee sell‑through? If Maya can discuss terms, let’s meet Monday at 10:00.", "signals": {"interest": "positive", "agrees_to_meeting": true, "proposed_time": "Monday at 10:00", "question": "what discount can you offer and can you guarantee sell-through"}}, {"speaker": "agent", "stage": "closing", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. We look forward to our meeting with Maya Rivera on Monday 30 November at 10:00 am to discuss your questions. Thank you for your time, and taste the love in every crumb.", "directive": "confirm_booking"}, {"speaker": "partner", "stage": "closing", "text": "Can you tell me the discount you can offer and whether you can guarantee sell‑through? If Maya can discuss terms, let’s meet.", "signals": {"interest": "positive", "agrees_to_meeting": true, "question": "What discount and sell-through guarantee can you offer?"}}, {"speaker": "agent", "stage": "closing", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer those questions in our meeting. Thank you for your time, and taste the love in every crumb.", "directive": "answer_question"}, {"speaker": "partner", "stage": "closing", "text": "Sure, what discount can you offer and can you guarantee sell‑through? If Maya can discuss terms, let’s meet.", "signals": {"interest": "positive", "agrees_to_meeting": true, "question": "What discount and guarantee sell-through?"}}, {"speaker": "agent", "stage": "ended", "text": "We noted that you are interested in discussing terms with Maya during our meeting. Thanks from all of us at Hearthside Crumbs", "directive": "close"}]}
```
