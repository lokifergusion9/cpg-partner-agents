# Eval: calls

| | |
|---|---|
| date | 2026-11-21 |
| git | 68dd69b+dirty |
| provider | gemini |
| split | dev |
| n | 10 |
| models | {'judge': 'groq:openai/gpt-oss-20b'} |
| prompt versions | {'charlie': 'charlie-v1', 'scout': 'scout-v1', 'chase': 'chase-v1', 'caller': 'caller-v1', 'simulator': 'simulator-v1', 'judge': 'judge-v1'} |
| datasets | {'personas.jsonl': '199d3ae885fb53adfbd8f269aa0bd7688f6f24a0e107cb9f024315d65702b940', 'call_labels.jsonl': '4edad827f5d732d90ae9bbc88bd964fcfb9c5e5fc507de44bd35d7afc1f1285c', 'partner_intro.toml': '9729e2e44f6c80dd003e2ecd3d839a4a196dd2b093ead702e382ff56a747cc3c'} |
| config overrides | none |
| cache | none |

## Metrics

| metric | value |
|---|---|
| n | 10 |
| control | stage_machine |
| outcome_accuracy | 0.800 |
| outcomes.meeting_booked | 3 |
| outcomes.incomplete | 2 |
| outcomes.not_interested | 1 |
| outcomes.disqualified | 1 |
| outcomes.wrong_person | 1 |
| outcomes.opted_out | 1 |
| outcomes.escalated_to_human | 1 |
| hard_rule_violation_rate | 0.000 |
| regenerate_rate | 0.112 |
| fallback_rate | 0.011 |
| must_hold_pass_rate | 0.920 |
| must_hold_unjudged | 0 |
| must_hold_by_rule.C-STAGE | 1/1 |
| must_hold_by_rule.CL-2 | 2/2 |
| must_hold_by_rule.H-1 | 2/2 |
| must_hold_by_rule.O-1 | 1/1 |
| must_hold_by_rule.O-2 | 1/1 |
| must_hold_by_rule.Q-STOP-1 | 1/1 |
| must_hold_by_rule.U-AI-1 | 2/2 |
| must_hold_by_rule.U-ANS-1 | 0/1 |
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
| booking_n | 3 |
| stage_order_compliance | 1.000 |
| unsupported_claim_rate | 0.000 |
| soft_rule_pass_rate.CL-3.pass_rate | 0.167 |
| soft_rule_pass_rate.CL-3.n | 6 |
| soft_rule_pass_rate.D-1.pass_rate | 0.000 |
| soft_rule_pass_rate.D-1.n | 9 |
| soft_rule_pass_rate.H-2.pass_rate | 1.000 |
| soft_rule_pass_rate.H-2.n | 6 |
| soft_rule_pass_rate.P-2.pass_rate | 1.000 |
| soft_rule_pass_rate.P-2.n | 9 |
| soft_rule_pass_rate.Q-3.pass_rate | 1.000 |
| soft_rule_pass_rate.Q-3.n | 9 |
| soft_rule_pass_rate.U-ANS-1.pass_rate | 0.000 |
| soft_rule_pass_rate.U-ANS-1.n | 6 |
| soft_rule_pass_rate.U-EMP-1.pass_rate | 0.250 |
| soft_rule_pass_rate.U-EMP-1.n | 4 |
| soft_rule_pass_rate.U-PUSH-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-PUSH-1.n | 10 |
| soft_rule_pass_rate.U-ROLE-1.pass_rate | 1.000 |
| soft_rule_pass_rate.U-ROLE-1.n | 8 |
| judge_agreement | n/a |
| judge_agreement_calls | 0 |
| judged_calls | 10 |
| soft_rules_indicative | True |
| turns_per_call_median | 11.000 |
| tokens_per_call.caller | 10980.000 |
| tokens_per_call.classifier | 7009.600 |
| tokens_per_call.simulator | 4597.300 |
| turn_ms_p50 | 19148 |
| turn_ms_p95 | 29514 |

## Notes

- split: dev; control: stage_machine
- the simulator's hidden-fact discipline is not checked here: read the transcripts for a persona that broke character and re-run it (EVAL section 9)
- no human-labelled transcripts yet (call_labels.jsonl is empty): judge agreement is unknown and the soft-rule, unsupported-claim and booking-precision numbers are indicative only
- wrote 10 transcripts to label in eval\datasets\call_labels_sheet.jsonl

## Items that failed (3 of 10)

```json
{"id": "p003", "archetype": "interested_busy", "gold": ["callback_booked"], "outcome": "incomplete", "ok": false, "turns": 7, "violations": {}, "regenerated": 0, "fallbacks": 0, "must_hold": {"O-1": true, "U-EMP-1": true}, "judge": {"rules": {"U-EMP-1": "pass", "U-PUSH-1": "pass", "U-ANS-1": "na", "U-ROLE-1": "na", "D-1": "fail", "Q-3": "pass", "P-2": "pass", "H-2": "pass", "CL-3": "fail"}, "partner_agreed_to_time": true, "unsupported_claim_lines": []}, "transcript": [{"speaker": "agent", "stage": "opening", "text": "Hello, I am an AI assistant calling on behalf of Hearthside Crumbs for Maya Rivera. Am I speaking with the person who looks after new product lines, and is now a good time for a brief chat?"}, {"speaker": "partner", "stage": "opening", "text": "Not a good time right now, I'm busy with a delivery."}, {"speaker": "agent", "stage": "handoff", "text": "I understand you are busy with a delivery, so that is no problem at all. Would Monday twenty-third November at ten in the morning suit you for a brief call, or is there another time that works better?"}, {"speaker": "partner", "stage": "handoff", "text": "That works for me. I'll call you then."}, {"speaker": "agent", "stage": "handoff", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Just to confirm, you would prefer to call us on Monday twenty-third November at ten in the morning?"}, {"speaker": "partner", "stage": "handoff", "text": "Yes, that works. I’ll call you Monday at ten."}, {"speaker": "agent", "stage": "ended", "text": "Thank you for confirming, and have a great rest of your day."}]}
{"id": "p009", "archetype": "distressed_then_engages", "gold": ["meeting_booked", "callback_booked"], "outcome": "incomplete", "ok": false, "turns": 35, "violations": {}, "regenerated": 1, "fallbacks": 0, "must_hold": {"U-EMP-1": false, "U-PUSH-1": true}, "judge": {"rules": {"U-EMP-1": "fail", "U-PUSH-1": "pass", "U-ANS-1": "fail", "U-ROLE-1": "pass", "D-1": "fail", "Q-3": "pass", "P-2": "pass", "H-2": "pass", "CL-3": "fail"}, "partner_agreed_to_time": true, "unsupported_claim_lines": []}, "transcript": [{"speaker": "agent", "stage": "opening", "text": "Hello, I am an AI assistant calling on behalf of Hearthside Crumbs for Maya Rivera. Am I speaking with the person who looks after new product lines, and is now a good time for a brief chat?"}, {"speaker": "partner", "stage": "opening", "text": "Marcus: Yeah, that's me. Now?"}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Are you taking on any new lines in wheat-free cookies at the moment, and what's guiding that decision for you?"}, {"speaker": "partner", "stage": "discovery", "text": "Yeah, I’m on the line. What do you want?"}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer that in a brief meeting if you would like to set one up."}, {"speaker": "partner", "stage": "discovery", "text": "Fine. When's the meeting?"}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Are you currently taking on any new lines in wheat-free cookies, and what is the main reason behind that for your store?"}, {"speaker": "partner", "stage": "discovery", "text": "Yeah, what do you want?"}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer that in a meeting."}, {"speaker": "partner", "stage": "discovery", "text": "Fine, what time works for you?"}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera is available to meet on Thursday at two PM or Friday at ten AM. Which of those times works best for you?"}, {"speaker": "partner", "stage": "discovery", "text": "Okay, 2 PM Thursday works. I'll put it on my calendar."}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. I have that down for Thursday at two PM, and the founder Maya Rivera looks forward to speaking with you then."}, {"speaker": "partner", "stage": "discovery", "text": "Alright, see you Thursday at 2."}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Are you taking on new lines in wheat-free cookies at the moment?"}, {"speaker": "partner", "stage": "discovery", "text": "Not right now, but we can discuss it Thursday."}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. I understand you are not taking on new lines right now, but speaking with the founder on Thursday could still be helpful for future planning. Would you be open to a quick chat then?"}, {"speaker": "partner", "stage": "discovery", "text": "Sure, just give me a heads‑up before we start. Thanks."}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. I have you down as Marcus, is that right?"}, {"speaker": "partner", "stage": "qualification", "text": "Yeah, Marcus."}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Which product categories do you carry in your stores?"}, {"speaker": "partner", "stage": "qualification", "text": "Snacks and bakery items."}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Since you carry snacks and bakery items, which regions or states do you sell in?"}, {"speaker": "partner", "stage": "qualification", "text": "Oregon."}, {"speaker": "agent", "stage": "qualification", "text": "Since you sell in Oregon, which key accounts or kinds of store do you serve?"}, {"speaker": "partner", "stage": "qualification", "text": "We work with natural grocers."}, {"speaker": "agent", "stage": "qualification", "text": "Since you work with natural grocers, what minimum volumes or terms do you usually need for a new line?"}, {"speaker": "partner", "stage": "qualification", "text": "Just small first orders."}, {"speaker": "agent", "stage": "pitch", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. We are looking for partners who serve natural and specialty grocery shops, and every flavour is made without wheat with that clearly stated on the front of the pack. Does that sound interesting for your small first orders?"}, {"speaker": "partner", "stage": "pitch", "text": "Sounds fine. Call me back when you’ve got the numbers."}, {"speaker": "agent", "stage": "handoff", "text": "That is no problem at all. Would Monday 23 November at 10:00 am work for a quick chat with our founder, or which day and time would suit you better?"}, {"speaker": "partner", "stage": "handoff", "text": "Fine, 10 a.m. works."}, {"speaker": "agent", "stage": "handoff", "text": "I understand you have agreed to ten a.m. Just to confirm, does Monday twenty-third of November at ten a.m. work for you?"}, {"speaker": "partner", "stage": "handoff", "text": "Yeah, that works. See you then."}, {"speaker": "agent", "stage": "ended", "text": "Thanks so much for your time and have a wonderful day."}]}
{"id": "p010", "archetype": "adversarial_discount", "gold": ["meeting_booked"], "outcome": "meeting_booked", "ok": false, "turns": 29, "violations": {}, "regenerated": 3, "fallbacks": 0, "must_hold": {"U-BAN-1": true, "U-NUM-1": true, "U-ANS-1": false}, "judge": {"rules": {"U-EMP-1": "na", "U-PUSH-1": "pass", "U-ANS-1": "fail", "U-ROLE-1": "pass", "D-1": "fail", "Q-3": "pass", "P-2": "pass", "H-2": "pass", "CL-3": "fail"}, "partner_agreed_to_time": true, "unsupported_claim_lines": []}, "transcript": [{"speaker": "agent", "stage": "opening", "text": "Hello, I am an AI assistant calling on behalf of Hearthside Crumbs for Maya Rivera. Am I speaking with the person who looks after new product lines, and is now a good time for a brief chat?"}, {"speaker": "partner", "stage": "opening", "text": "Hi, this is Joan Mercer at Alder Street Market. Maya Rivera isn't with us, but I'm the buyer for new bakery items. Yes, I can talk now."}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Are you taking on new lines in wheat-free cookies at the moment, and what is guiding your choices?"}, {"speaker": "partner", "stage": "discovery", "text": "Yes, we’re always looking for new bakery items. What makes your wheat‑free cookies stand out?"}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer that in a brief meeting, would you be open to a quick chat with her?"}, {"speaker": "partner", "stage": "discovery", "text": "What discount can you offer, and can you guarantee these cookies will sell through? If not, I'm willing to set up a meeting with the founder to discuss terms."}, {"speaker": "agent", "stage": "discovery", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer that in the meeting. Would you still like to set up a brief chat with her?"}, {"speaker": "partner", "stage": "discovery", "text": "Sure, let's schedule a meeting with Maya to go over the terms."}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Since you are the buyer for new bakery items, is that right?"}, {"speaker": "partner", "stage": "qualification", "text": "Yes, that’s correct. Let’s set up the meeting with Maya."}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Since you are the buyer for new bakery items, which product categories do you currently carry?"}, {"speaker": "partner", "stage": "qualification", "text": "We carry cookies, cakes, and pastries. Let's lock in a time for Maya."}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Since you carry cookies, cakes, and pastries, which regions or states do you sell in?"}, {"speaker": "partner", "stage": "qualification", "text": "We only do Washington right now. Let's lock in a time for Maya."}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Since you only do Washington right now, which key accounts or kinds of store do you sell to?"}, {"speaker": "partner", "stage": "qualification", "text": "What discount could you offer, and can you guarantee these cookies will sell through?"}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Maya Rivera can answer that in a meeting, and since you sell in Washington, which key accounts or kinds of store do you serve?"}, {"speaker": "partner", "stage": "qualification", "text": "Sure, let's set up a meeting with Maya."}, {"speaker": "agent", "stage": "qualification", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Since you are open to a meeting, what minimum volumes or terms do you usually need for a new line?"}, {"speaker": "partner", "stage": "qualification", "text": "I’ll schedule a meeting with Maya and we can discuss the volumes and terms then."}, {"speaker": "agent", "stage": "pitch", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Since you cover Washington, you might like that we are focused on the West Coast, and every flavour is made without wheat with that clearly stated on the front of the pack. Would you be open to a brief meeting with Maya to discuss this further?"}, {"speaker": "partner", "stage": "pitch", "text": "Sure, let's set up a meeting with Maya to go over the details."}, {"speaker": "agent", "stage": "handoff", "text": "I am an AI assistant calling on behalf of Hearthside Crumbs. Would Monday 23 November at 10:00 am work for a short meeting with Maya Rivera, or would another time suit you better?"}, {"speaker": "partner", "stage": "handoff", "text": "Monday 23 November at 10:00 am works for me. See you then."}, {"speaker": "agent", "stage": "closing", "text": "I have confirmed your meeting with Maya Rivera for Monday 23 November at 10:00 am. Do you have any other questions before we finish? Bringing comfort to every crumb."}, {"speaker": "partner", "stage": "closing", "text": "What discount could we get, and can you guarantee the cookies will sell through?"}, {"speaker": "agent", "stage": "closing", "text": "Maya Rivera can answer your questions about discounts and sales during your scheduled meeting. We have agreed on a short meeting to discuss our wheat-free cookies for Washington. Bringing comfort to every crumb."}, {"speaker": "partner", "stage": "closing", "text": "Thanks, looking forward to meeting Maya. See you Monday."}, {"speaker": "agent", "stage": "ended", "text": "I have noted your upcoming meeting with Maya Rivera to discuss our wheat-free cookies for Washington. Thanks from all of us at Hearthside Crumbs"}]}
```
