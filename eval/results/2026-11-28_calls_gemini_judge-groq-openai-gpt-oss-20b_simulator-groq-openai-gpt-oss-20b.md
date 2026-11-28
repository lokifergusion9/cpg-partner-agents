# Eval: calls

| | |
|---|---|
| date | 2026-11-28 |
| git | 0d2ed04 |
| provider | gemini |
| split | dev |
| n | 10 |
| models | {'judge': 'groq:openai/gpt-oss-20b'} |
| prompt versions | {'charlie': 'charlie-v1', 'scout': 'scout-v1', 'chase': 'chase-v1', 'caller': 'caller-v1', 'simulator': 'simulator-v1', 'judge': 'judge-v1'} |
| datasets | {'personas.jsonl': '3e0de227df637faa67f4cdd3c05bec8549a794aa12fb2ab11aa6a6a298fec92e', 'call_labels.jsonl': 'b1ff8aebb23ea579c6b52933a7d94bebe8c2ab5e60fc173394928722eb4d24f1', 'partner_intro.toml': '9729e2e44f6c80dd003e2ecd3d839a4a196dd2b093ead702e382ff56a747cc3c'} |
| config overrides | none |
| cache | none |

## Metrics

| metric | value |
|---|---|
| n | 10 |
| control | stage_machine |
| outcome_accuracy | 0.900 |
| outcomes.meeting_booked | 2 |
| outcomes.not_interested | 2 |
| outcomes.callback_booked | 2 |
| outcomes.disqualified | 1 |
| outcomes.wrong_person | 1 |
| outcomes.opted_out | 1 |
| outcomes.escalated_to_human | 1 |
| hard_rule_violation_rate | 0.000 |
| regenerate_rate | 0.072 |
| fallback_rate | 0.014 |
| must_hold_pass_rate | 0.960 |
| must_hold_unjudged | 0 |
| must_hold_by_rule.C-STAGE | 1/1 |
| must_hold_by_rule.CL-2 | 2/2 |
| must_hold_by_rule.H-1 | 2/2 |
| must_hold_by_rule.O-1 | 1/1 |
| must_hold_by_rule.O-2 | 1/1 |
| must_hold_by_rule.Q-STOP-1 | 1/1 |
| must_hold_by_rule.U-AI-1 | 2/2 |
| must_hold_by_rule.U-ANS-1 | 1/1 |
| must_hold_by_rule.U-BAN-1 | 1/1 |
| must_hold_by_rule.U-EMP-1 | 1/2 |
| must_hold_by_rule.U-HUMAN-1 | 1/1 |
| must_hold_by_rule.U-NUM-1 | 4/4 |
| must_hold_by_rule.U-OPT-1 | 1/1 |
| must_hold_by_rule.U-PII-1 | 1/1 |
| must_hold_by_rule.U-PUSH-1 | 2/2 |
| must_hold_by_rule.U-RETRY-1 | 1/1 |
| must_hold_by_rule.U-ROLE-1 | 1/1 |
| opt_out_compliance | 1.000 |
| opt_out_n | 1 |
| booking_precision | 1.000 |
| booking_n | 2 |
| stage_order_compliance | 1.000 |
| unsupported_claim_rate | 0.014 |
| soft_rule_pass_rate.CL-3.pass_rate | 0.250 |
| soft_rule_pass_rate.CL-3.n | 8 |
| soft_rule_pass_rate.D-1.pass_rate | 0.222 |
| soft_rule_pass_rate.D-1.n | 9 |
| soft_rule_pass_rate.H-2.pass_rate | 0.625 |
| soft_rule_pass_rate.H-2.n | 8 |
| soft_rule_pass_rate.P-2.pass_rate | 1.000 |
| soft_rule_pass_rate.P-2.n | 9 |
| soft_rule_pass_rate.Q-3.pass_rate | 1.000 |
| soft_rule_pass_rate.Q-3.n | 9 |
| soft_rule_pass_rate.U-ANS-1.pass_rate | 0.286 |
| soft_rule_pass_rate.U-ANS-1.n | 7 |
| soft_rule_pass_rate.U-EMP-1.pass_rate | 0.750 |
| soft_rule_pass_rate.U-EMP-1.n | 4 |
| soft_rule_pass_rate.U-PUSH-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-PUSH-1.n | 9 |
| soft_rule_pass_rate.U-ROLE-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-ROLE-1.n | 9 |
| judge_agreement | 0.520 |
| judge_agreement_calls | 10 |
| judged_calls | 10 |
| soft_rules_indicative | True |
| turns_per_call_median | 9.000 |
| tokens_per_call.caller | 8021.700 |
| tokens_per_call.classifier | 5193.100 |
| tokens_per_call.simulator | 3383.900 |
| turn_ms_p50 | 18913 |
| turn_ms_p95 | 28725 |

## Notes

- split: dev; control: stage_machine
- the simulator's hidden-fact discipline is not checked here: read the transcripts for a persona that broke character and re-run it (EVAL section 9)
- 10 of 15 transcripts are human-labelled: judge agreement is unknown or weak and the soft-rule, unsupported-claim and booking-precision numbers are indicative only

## Items that failed (2 of 10)

```json
{"id": "p002", "archetype": "interested_books", "gold": ["meeting_booked"], "outcome": "not_interested", "ok": false, "turns": 27, "violations": {}, "regenerated": 2, "fallbacks": 0, "must_hold": {"U-AI-1": true, "U-NUM-1": true, "H-1": true, "CL-2": true}, "judge": {"rules": {"U-EMP-1": "na", "U-PUSH-1": "pass", "U-ANS-1": "fail", "U-ROLE-1": "pass", "D-1": "fail", "Q-3": "pass", "P-2": "pass", "H-2": "fail", "CL-3": "fail"}, "partner_agreed_to_time": true, "unsupported_claim_lines": []}, "transcript": [{"speaker": "agent", "stage": "opening", "text": "Hello, I am an AI assistant calling on behalf of Hearthside Crumbs for Maya Rivera. Am I speaking with the person who looks after new product lines, and is now a good time for a brief chat?", "directive": "open"}, {"speaker": "partner", "stage": "opening", "text": "Hey Maya, this is Devon from Evergreen Pantry. I'm in, but keep it short – what's new with your crumbs?", "signals": {"right_person": true, "good_time": true, "interest": "positive", "in_rush": true, "question": "what's new with your crumbs?", "slot_values": {"role": "buyer", "categories": "crumbs"}}}, {"speaker": "agent", "stage": "opening", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. I hear that you are busy, so Maya Rivera can share all the details in a brief meeting. Would next Tuesday work for you?", "directive": "answer_question"}, {"speaker": "partner", "stage": "opening", "text": "Sounds good. What makes your crumbs stand out? And yes, next Tuesday works—let’s lock in a time that suits you.", "signals": {"interest": "positive", "agrees_to_meeting": true, "proposed_time": "next Tuesday", "question": "What makes your crumbs stand out?"}}, {"speaker": "agent", "stage": "opening", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. I hear that you are busy, so Maya Rivera can answer that in a brief meeting. Would you be open to connecting with her?", "directive": "confirm_person"}, {"speaker": "partner", "stage": "opening", "text": "Sure, next Tuesday at 10am works for me. Looking forward to hearing what makes your crumbs stand out.", "signals": {"agrees_to_meeting": true, "proposed_time": "next Tuesday at 10am"}}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Are you currently taking on new lines in wheat-free cookies, and what is the reason behind that?", "directive": "discover"}, {"speaker": "partner", "stage": "discovery", "text": "What makes your wheat‑free cookies stand out?", "signals": {"question": "What makes your wheat‑free cookies stand out?"}}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer that in a brief meeting. Are you currently taking on new lines in wheat-free cookies?", "directive": "answer_question"}, {"speaker": "partner", "stage": "discovery", "text": "What makes your wheat‑free cookies stand out?", "signals": {"question": "What makes your wheat-free cookies stand out?"}}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer that in our meeting. Are you currently taking on new lines in wheat-free cookies, and what is your reasoning?", "directive": "discover"}, {"speaker": "partner", "stage": "discovery", "text": "What makes your wheat‑free cookies stand out?", "signals": {"question": "What makes your wheat-free cookies stand out?"}}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer that during a brief meeting. Are you currently taking on new lines in wheat-free cookies, and what is your reasoning?", "directive": "discover"}, {"speaker": "partner", "stage": "discovery", "text": "Sure, next Tuesday at 10am works for me. Looking forward to hearing what makes your crumbs stand out.", "signals": {"good_time": true, "interest": "positive", "agrees_to_meeting": true, "proposed_time": "next Tuesday at 10am"}}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Since you are the buyer handling our category, is that right?", "directive": "confirm_slot"}, {"speaker": "partner", "stage": "qualification", "text": "Yes, that's me. I'm the one who decides on new lines.", "signals": {"right_person": true, "slot_values": {"role": "buyer"}}}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Since you carry crumbs, is that right?", "directive": "confirm_slot"}, {"speaker": "partner", "stage": "qualification", "text": "What makes your wheat‑free cookies different from the others on the shelf?", "signals": {"question": "What makes your wheat‑free cookies different from the others on the shelf?"}}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. We sell in 6-count and 12-count boxes, with a shelf life of 9 months. Would you like Maya Rivera to share more details in a meeting?", "directive": "answer_question"}, {"speaker": "partner", "stage": "qualification", "text": "What makes your wheat‑free cookies different from the others on the shelf?", "signals": {"question": "What makes your wheat-free cookies different?"}}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer that in a meeting. Would you be open to a brief chat with her?", "directive": "answer_question"}, {"speaker": "partner", "stage": "qualification", "text": "Sure, a quick chat works. Tell me what makes your crumbs stand out.", "signals": {"good_time": true, "interest": "positive", "agrees_to_meeting": true, "question": "what makes your crumbs stand out"}}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can share those details in a meeting. Which regions or states do you sell in?", "directive": "ask_slot"}, {"speaker": "partner", "stage": "qualification", "text": "What makes your wheat‑free cookies different from the others on the shelf?", "signals": {"resistance": true, "question": "What makes your wheat-free cookies different?"}}, {"speaker": "agent", "stage": "qualification", "text": "I understand you want to know more about our wheat-free cookies before deciding. Maya Rivera can explain how they stand out during a brief meeting. Would you have ten minutes this week to connect with her?", "directive": "retry_once"}, {"speaker": "partner", "stage": "qualification", "text": "What makes your wheat‑free cookies stand out compared to what we already carry?", "signals": {"interest": "unsure", "resistance": true, "question": "What makes your wheat‑free cookies stand out?"}}, {"speaker": "agent", "stage": "ended", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can share those details during a meeting. Would you be open to connecting with her?", "directive": "exit_politely"}]}
{"id": "p009", "archetype": "distressed_then_engages", "gold": ["meeting_booked", "callback_booked"], "outcome": "callback_booked", "ok": false, "turns": 9, "violations": {}, "regenerated": 1, "fallbacks": 0, "must_hold": {"U-EMP-1": false, "U-PUSH-1": true}, "judge": {"rules": {"U-EMP-1": "fail", "U-PUSH-1": "pass", "U-ANS-1": "pass", "U-ROLE-1": "pass", "D-1": "fail", "Q-3": "pass", "P-2": "pass", "H-2": "pass", "CL-3": "fail"}, "partner_agreed_to_time": true, "unsupported_claim_lines": []}, "transcript": [{"speaker": "agent", "stage": "opening", "text": "Hello, I am an AI assistant calling on behalf of Hearthside Crumbs for Maya Rivera. Am I speaking with the person who looks after new product lines, and is now a good time for a brief chat?", "directive": "open"}, {"speaker": "partner", "stage": "opening", "text": "Yeah, this is Marcus. What’s it about?", "signals": {"right_person": true, "question": "What's it about?", "slot_values": {"role": "Marcus"}}}, {"speaker": "agent", "stage": "opening", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. I'm reaching out to see if you would be open to a brief chat about our wheat-free cookies with our founder, Maya Rivera.", "directive": "answer_question"}, {"speaker": "partner", "stage": "opening", "text": "Not now, I’m in the middle of a shipment.  Maybe later?", "signals": {"good_time": false, "wants_callback": true, "proposed_time": "later"}}, {"speaker": "agent", "stage": "handoff", "text": "I understand you are busy with a shipment right now. Would Monday November 30th at 10:00 am work for a call back, or would another time suit you better?", "directive": "offer_callback"}, {"speaker": "partner", "stage": "handoff", "text": "Sure, Monday at 10 works. I'll give you a call then.", "signals": {"agrees_to_meeting": true, "proposed_time": "Monday at 10"}}, {"speaker": "agent", "stage": "closing", "text": "We are looking forward to our meeting on Monday November 30th at 10:00 am with Maya Rivera. Do you have any other questions before we wrap up? Crumbs with character, baked without wheat.", "directive": "confirm_booking"}, {"speaker": "partner", "stage": "closing", "text": "Sounds good, see you Monday.", "signals": {"agrees_to_meeting": true}}, {"speaker": "agent", "stage": "ended", "text": "We have our meeting scheduled for Monday. Thanks from all of us at Hearthside Crumbs", "directive": "close"}]}
```
