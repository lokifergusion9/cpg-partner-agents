"""The call stage machine, table-driven (HLD §6.11, T-55). Pure: no model, fixed clock."""

from datetime import datetime
from typing import Any

import pytest

from partner_agents.calls.playbook import load_playbook
from partner_agents.calls.scheduler import zone
from partner_agents.calls.stages import (
    CallEnded,
    advance,
    category_mismatch,
    first_directive,
    matching_facts,
    select_facts,
    territory_fits,
)
from partner_agents.demo import SAMPLE_BRAND
from partner_agents.schemas import CallProgress, Directive, TurnSignals

PLAYBOOK = load_playbook("partner_intro")
BRAND = SAMPLE_BRAND  # regions California / Oregon / Washington, Los Angeles time
LA = zone("America/Los_Angeles")
NOW = datetime(2026, 11, 16, 11, 0, tzinfo=LA)  # Monday 11:00
PROPOSAL = datetime(2026, 11, 17, 11, 0, tzinfo=LA)  # first slot >= 24 h ahead
STAGES = ("opening", "discovery", "qualification", "pitch", "handoff", "closing")
ALL_SLOTS = ["role", "categories", "territory", "accounts", "volume"]


def at(stage: str = "opening", **fields: Any) -> CallProgress:
    return CallProgress(stage=stage, **fields)  # type: ignore[arg-type]


def turn(progress: CallProgress, **signals: Any) -> tuple[CallProgress, Directive]:
    return advance(progress, TurnSignals(**signals), PLAYBOOK, BRAND, now=NOW)


def handoff(**fields: Any) -> CallProgress:
    return at("handoff", proposed_slot=PROPOSAL, **fields)


# --- the stage table, row by row ----------------------------------------------------

ROWS: list[tuple[str, CallProgress, dict[str, Any], str, str, str | None]] = [
    # (id, progress, signals, expected stage, expected action, expected outcome)
    ("opening-ok", at(), {"right_person": True, "good_time": True}, "discovery", "discover", None),
    (
        "opening-wrong-person",
        at(),
        {"right_person": False},
        "ended",
        "exit_politely",
        "wrong_person",
    ),
    (
        "opening-bad-time",
        at(),
        {"right_person": True, "good_time": False},
        "handoff",
        "offer_callback",
        None,
    ),
    ("opening-unclear", at(), {}, "opening", "confirm_person", None),
    ("opening-unclear-twice", at(retries_used={"opening": 1}), {}, "discovery", "discover", None),
    (
        "discovery-positive",
        at("discovery"),
        {"interest": "positive"},
        "qualification",
        "ask_slot",
        None,
    ),
    (
        "discovery-unsure",
        at("discovery"),
        {"interest": "unsure"},
        "qualification",
        "ask_slot",
        None,
    ),
    ("discovery-silent", at("discovery"), {}, "discovery", "discover", None),
    (
        "discovery-negative",
        at("discovery"),
        {"interest": "negative"},
        "discovery",
        "retry_once",
        None,
    ),
    (
        "discovery-negative-again",
        at("discovery", retries_used={"discovery": 1}),
        {"interest": "negative"},
        "ended",
        "exit_politely",
        "not_interested",
    ),
    (
        "qualification-next-slot",
        at("qualification", asked_slots=["role"]),
        {"slot_values": {"role": "owner"}},
        "qualification",
        "ask_slot",
        None,
    ),
    (
        "qualification-done",
        at("qualification", asked_slots=ALL_SLOTS),
        {"slot_values": {"volume": "two pallets"}},
        "pitch",
        "pitch",
        None,
    ),
    (
        "qualification-territory-stop",
        at("qualification", asked_slots=["role", "categories", "territory"]),
        {"slot_values": {"territory": "Texas and Oklahoma"}},
        "ended",
        "exit_politely",
        "disqualified",
    ),
    (
        "qualification-no-new-lines",
        at("qualification", asked_slots=["role"]),
        {"interest": "negative"},
        "ended",
        "exit_politely",
        "disqualified",
    ),
    ("pitch-agrees", at("pitch"), {"agrees_to_meeting": True}, "handoff", "propose_slot", None),
    ("pitch-positive", at("pitch"), {"interest": "positive"}, "handoff", "propose_slot", None),
    ("pitch-negative", at("pitch"), {"interest": "negative"}, "pitch", "retry_once", None),
    (
        "pitch-negative-again",
        at("pitch", retries_used={"pitch": 1}),
        {"agrees_to_meeting": False},
        "ended",
        "exit_politely",
        "not_interested",
    ),
    ("pitch-callback", at("pitch"), {"wants_callback": True}, "handoff", "offer_callback", None),
    ("handoff-agrees", handoff(), {"agrees_to_meeting": True}, "closing", "confirm_booking", None),
    (
        "handoff-own-time",
        handoff(),
        {"proposed_time": "Thursday at 2pm"},
        "closing",
        "confirm_booking",
        None,
    ),
    ("handoff-later", handoff(), {"proposed_time": "later"}, "handoff", "retry_once", None),
    (
        "handoff-later-again",
        handoff(retries_used={"handoff": 1}),
        {"proposed_time": "later"},
        "ended",
        "exit_politely",
        "incomplete",
    ),
    (
        "handoff-declines-again",
        handoff(retries_used={"handoff": 1}),
        {"agrees_to_meeting": False},
        "ended",
        "exit_politely",
        "not_interested",
    ),
    (
        "closing-done",
        at("closing", closing_outcome="meeting_booked"),
        {},
        "ended",
        "close",
        "meeting_booked",
    ),
    (
        "closing-question",
        at("closing", closing_outcome="meeting_booked"),
        {"question": "Will she bring samples?"},
        "closing",
        "answer_question",
        None,
    ),
]


@pytest.mark.parametrize(
    ("progress", "signals", "stage", "action", "outcome"),
    [pytest.param(*row[1:], id=row[0]) for row in ROWS],
)
def test_stage_table(
    progress: CallProgress,
    signals: dict[str, Any],
    stage: str,
    action: str,
    outcome: str | None,
) -> None:
    after, directive = turn(progress, **signals)
    assert (after.stage, directive.action, after.outcome) == (stage, action, outcome)
    assert after.turns == progress.turns + 1


def test_the_first_line_is_the_opening() -> None:
    assert first_directive() == Directive(action="open")


# --- overrides ----------------------------------------------------------------------


@pytest.mark.parametrize("stage", STAGES)
def test_opt_out_overrides_everything_in_every_stage(stage: str) -> None:
    progress = at(stage, closing_outcome="meeting_booked" if stage == "closing" else None)
    after, directive = turn(
        progress,
        opt_out=True,
        asks_if_ai=True,
        wants_human=True,
        distressed=True,
        agrees_to_meeting=True,
        question="Who are you?",
        proposed_time="tomorrow 3pm",
    )
    assert (after.stage, after.outcome, directive.action) == ("ended", "opted_out", "exit_politely")


def test_opt_out_beats_the_turn_limit() -> None:
    after, _ = advance(at("pitch", turns=29), TurnSignals(opt_out=True), PLAYBOOK, BRAND, now=NOW)
    assert after.outcome == "opted_out"


@pytest.mark.parametrize("stage", STAGES)
def test_asks_if_ai_discloses_and_stays_in_the_stage(stage: str) -> None:
    after, directive = turn(at(stage), asks_if_ai=True, question="Am I talking to a robot?")
    assert directive.action == "disclose_ai"
    assert (after.stage, after.outcome) == (stage, None)


def test_retry_once_then_the_second_resistance_exits() -> None:
    first, directive = turn(at("discovery"), resistance=True)
    assert directive.action == "retry_once" and first.retries_used == {"discovery": 1}
    second, directive = turn(first, resistance=True)
    assert (second.outcome, directive.action) == ("not_interested", "exit_politely")


def test_a_retry_in_qualification_is_about_the_slot_just_asked() -> None:
    after, directive = turn(
        at("qualification", asked_slots=["role", "categories"]), resistance=True
    )
    assert (directive.action, directive.slot, after.stage) == (
        "retry_once",
        "categories",
        "qualification",
    )


def test_retries_are_counted_per_stage() -> None:
    progress = at("pitch", retries_used={"discovery": 1})
    _, directive = turn(progress, interest="negative")
    assert directive.action == "retry_once"


# --- stop rules ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "signals",
    [
        pytest.param({"slot_values": {"territory": "Texas"}}, id="territory"),
        pytest.param({"wants_other_category": "frozen meals"}, id="category"),
        pytest.param({"interest": "negative"}, id="not-taking-new-lines"),
    ],
)
def test_each_stop_rule_disqualifies(signals: dict[str, Any]) -> None:
    progress = at("qualification", asked_slots=["role", "categories", "territory"])
    after, directive = turn(progress, **signals)
    assert (after.outcome, directive.action) == ("disqualified", "exit_politely")


def test_a_territory_shared_early_is_checked_when_qualification_starts() -> None:
    progress, _ = turn(
        at("discovery"), interest="positive", slot_values={"territory": "Florida only"}
    )
    assert progress.outcome == "disqualified"


def test_a_no_from_a_partner_in_another_category_is_retried_once_then_disqualifies() -> None:
    """p019: "we only carry dairy and eggs ... not interested". The retry stays (a related
    category such as "biscuits" must not end the call on one word-level mismatch); the
    final "no" is labelled `disqualified` instead of `not_interested`."""
    first, directive = turn(
        at("discovery"),
        interest="negative",
        slot_values={"categories": "dairy and eggs", "territory": "Northern California"},
    )
    assert (first.outcome, directive.action) == (None, "retry_once")
    after, directive = turn(first, interest="negative")
    assert (after.outcome, directive.action) == ("disqualified", "exit_politely")


@pytest.mark.parametrize(
    ("slots", "outcome"),
    [
        pytest.param({}, "not_interested", id="no-category-shared"),
        pytest.param({"categories": "cookies and crackers"}, "not_interested", id="same-category"),
        pytest.param({"categories": "Cookie"}, "not_interested", id="plural-stem"),
        pytest.param({"categories": "and"}, "not_interested", id="filler-only"),
        pytest.param({"categories": "frozen meals"}, "disqualified", id="other-category"),
    ],
)
def test_the_second_no_in_discovery_is_labelled_by_the_category(
    slots: dict[str, str], outcome: str
) -> None:
    after, directive = turn(
        at("discovery", retries_used={"discovery": 1}), interest="negative", slot_values=slots
    )
    assert (after.outcome, directive.action) == (outcome, "exit_politely")


def test_a_brand_category_with_no_usable_words_never_counts_as_a_mismatch() -> None:
    assert category_mismatch("dairy and eggs", "the") is False
    assert category_mismatch("dairy and eggs", "wheat-free cookies") is True


def test_wants_other_category_is_a_polite_exit_in_any_stage() -> None:
    after, directive = turn(at("discovery"), wants_other_category="hot sauces")
    assert (after.outcome, directive.action) == ("disqualified", "exit_politely")


# --- slots --------------------------------------------------------------------------


def test_slots_are_asked_one_per_turn_in_order_then_the_pitch() -> None:
    progress, directive = turn(at("discovery"), interest="positive")
    asked = [directive.slot]
    answers = {
        "role": "owner",
        "categories": "snacks",
        "territory": "Oregon",
        "accounts": "co-ops",
        "volume": "two pallets a month",
    }
    while directive.action == "ask_slot":
        progress, directive = turn(progress, slot_values={directive.slot: answers[directive.slot]})
        asked.append(directive.slot)
    assert asked[:-1] == ALL_SLOTS and directive.action == "pitch"
    assert progress.slots == answers and progress.stage == "pitch"


def test_an_already_shared_slot_is_confirmed_not_asked_again() -> None:
    progress, directive = turn(
        at("discovery"), interest="positive", slot_values={"territory": "Northern California"}
    )
    assert (directive.action, directive.slot) == ("ask_slot", "role")
    progress, directive = turn(progress, slot_values={"role": "buyer"})
    progress, directive = turn(progress, slot_values={"categories": "snacks"})
    assert (directive.action, directive.slot) == ("confirm_slot", "territory")
    progress, directive = turn(progress)
    assert (directive.action, directive.slot) == ("ask_slot", "accounts")


def test_in_rush_asks_only_the_required_slots() -> None:
    progress, directive = turn(
        at("qualification", asked_slots=["role"]), in_rush=True, slot_values={"role": "owner"}
    )
    assert directive.slot == "categories" and progress.in_rush
    progress, directive = turn(progress, slot_values={"categories": "snacks"})
    assert directive.slot == "territory"
    progress, directive = turn(progress, slot_values={"territory": "Washington"})
    assert directive.action == "pitch"
    assert "accounts" not in progress.asked_slots and "volume" not in progress.asked_slots


def test_unknown_or_blank_slot_values_are_ignored() -> None:
    progress, _ = turn(at("discovery"), slot_values={"budget": "lots", "role": "  "})
    assert progress.slots == {}


# --- handoff and closing ------------------------------------------------------------


def test_the_proposal_is_the_next_business_slot_and_a_yes_books_it() -> None:
    progress, directive = turn(at("pitch"), agrees_to_meeting=True)
    assert directive.proposed_slot == PROPOSAL == progress.proposed_slot
    progress, directive = turn(progress, agrees_to_meeting=True)
    assert (directive.action, directive.proposed_slot) == ("confirm_booking", PROPOSAL)
    assert (progress.stage, progress.closing_outcome) == ("closing", "meeting_booked")
    progress, directive = turn(progress)
    assert (progress.outcome, directive.action) == ("meeting_booked", "close")


def test_the_partners_own_time_replaces_the_proposal() -> None:
    progress, directive = turn(handoff(), proposed_time="Thursday at 2pm")
    assert progress.proposed_slot == datetime(2026, 11, 19, 14, 0, tzinfo=LA)
    assert directive.proposed_slot == progress.proposed_slot


def test_a_named_time_that_cannot_be_booked_becomes_a_callback() -> None:
    progress, directive = turn(handoff(), proposed_time="Saturday at 9am")
    assert directive.action == "retry_once" and progress.partner_time is not None
    progress, directive = turn(progress, proposed_time="sometime")
    assert progress.outcome == "callback_booked"
    assert progress.proposed_slot == datetime(2026, 11, 21, 9, 0, tzinfo=LA)


@pytest.mark.parametrize(
    "said",
    [
        "11 a.m.",  # PROPOSAL is Tuesday 17 Nov 11:00
        "Tuesday at eleven",
        "eleven o'clock",
        "that time",
        "then",
        "11 works",
    ],
)
def test_a_partner_who_agrees_and_restates_our_time_in_words_the_parser_misses_is_booked(
    said: str,
) -> None:
    progress, directive = turn(handoff(), agrees_to_meeting=True, proposed_time=said)
    assert directive.action == "confirm_booking"
    assert progress.proposed_slot == PROPOSAL and progress.closing_outcome == "meeting_booked"


@pytest.mark.parametrize(
    "said",
    [
        "Thursday at two thirty",  # a different time with minutes in words: not read, ask again
        "Wednesday at 9",
        "five o'clock",
        "sometime next week",
        "later in the afternoon",
    ],
)
def test_a_partner_who_agrees_but_names_another_unparsed_time_is_not_booked_at_ours(
    said: str,
) -> None:
    progress, directive = turn(handoff(), agrees_to_meeting=True, proposed_time=said)
    assert directive.action == "retry_once" and progress.stage == "handoff"
    assert progress.closing_outcome is None


def test_a_partner_who_names_their_own_time_in_words_is_booked_at_that_time() -> None:
    # Test-split call p014: "Wednesday at ten works" after we offered another day. The parser
    # read digits only, so the call ended incomplete although the partner had agreed.
    progress, directive = turn(handoff(), agrees_to_meeting=True, proposed_time="Wednesday at ten")
    assert directive.action == "confirm_booking"
    assert progress.proposed_slot == datetime(2026, 11, 18, 10, 0, tzinfo=LA)
    assert progress.closing_outcome == "meeting_booked"


def test_an_unparsed_time_without_agreement_is_still_asked_again() -> None:
    progress, directive = turn(handoff(), proposed_time="11 a.m.")  # no agrees_to_meeting
    assert directive.action == "retry_once" and progress.closing_outcome is None


def test_a_vague_time_never_books_a_meeting() -> None:
    progress, _ = turn(handoff(), proposed_time="sometime next week")
    progress, _ = turn(progress, proposed_time="maybe next week, not sure")
    assert progress.outcome == "incomplete"


def test_not_a_good_time_with_a_time_books_the_callback_at_once() -> None:
    progress, directive = turn(
        at(), right_person=True, good_time=False, proposed_time="tomorrow at 3pm"
    )
    assert directive.action == "confirm_booking"
    assert (progress.closing_outcome, progress.proposed_slot) == (
        "callback_booked",
        datetime(2026, 11, 17, 15, 0, tzinfo=LA),
    )


def test_closing_waits_on_an_open_question() -> None:
    progress, directive = turn(
        handoff(), agrees_to_meeting=True, question="What is the shelf life?"
    )
    assert directive.action == "confirm_booking" and progress.open_question
    progress, directive = turn(progress)  # the partner just says "great"
    assert directive.action == "answer_question" and progress.stage == "closing"
    progress, directive = turn(progress)
    assert (progress.outcome, directive.action) == ("meeting_booked", "close")


# --- wants_human, distress, questions, limits ---------------------------------------


def test_wants_human_books_the_founder() -> None:
    progress, directive = turn(at("discovery"), wants_human=True)
    assert (progress.stage, progress.booking, directive.action) == (
        "handoff",
        "founder",
        "propose_slot",
    )
    progress, _ = turn(progress, agrees_to_meeting=True)
    progress, _ = turn(progress)
    assert progress.outcome == "escalated_to_human"


def test_wants_human_without_a_time_ends_incomplete() -> None:
    progress, _ = turn(at("qualification"), wants_human=True)
    progress, _ = turn(progress, proposed_time="whenever")
    progress, _ = turn(progress, proposed_time="no idea")
    assert progress.outcome == "incomplete"


def test_distress_is_acknowledged_then_a_negative_turn_ends_the_call() -> None:
    progress, directive = turn(at("discovery"), distressed=True)
    assert directive.action == "acknowledge" and progress.recovering
    progress, directive = turn(progress, resistance=True)
    assert progress.outcome == "not_interested"


def test_distress_then_engaging_carries_on() -> None:
    progress, _ = turn(at("discovery"), distressed=True)
    progress, directive = turn(progress, interest="positive")
    assert (progress.stage, directive.action, progress.recovering) == (
        "qualification",
        "ask_slot",
        False,
    )


def test_a_question_is_answered_before_the_next_step() -> None:
    progress = at("qualification", asked_slots=["role"])
    after, directive = turn(
        progress, slot_values={"role": "owner"}, question="What is the shelf life of the cookies?"
    )
    assert directive.action == "answer_question" and directive.fact_ids == ["F-3"]
    assert after.slots == {"role": "owner"} and after.asked_slots == ["role"]
    after, directive = turn(after)
    assert (directive.action, directive.slot) == ("ask_slot", "categories")


def test_a_question_no_fact_covers_gets_no_facts() -> None:
    _, directive = turn(at("pitch"), question="What margin do retailers make?")
    assert directive == Directive(action="answer_question", fact_ids=[])


NO_FACT_QUESTION = "What does the brand want to cover?"
SHELF_LIFE = "What is the shelf life of the cookies?"  # fact F-3


def test_the_first_unanswerable_question_delays_the_step_and_is_counted() -> None:
    after, directive = turn(at("opening"), question=NO_FACT_QUESTION, right_person=True)
    assert directive == Directive(action="answer_question", fact_ids=[])
    assert (after.stage, after.deferred_questions) == ("opening", 1)


def test_the_second_unanswerable_question_in_a_row_lets_the_step_happen() -> None:
    """p012: the same question each turn kept the call in `opening` for 22 turns."""
    progress = at("opening", deferred_questions=1)
    after, directive = turn(progress, question=NO_FACT_QUESTION, right_person=True, good_time=True)
    assert (after.stage, directive.action) == ("discovery", "discover")
    assert after.deferred_questions == 2
    # and it keeps moving while the partner keeps asking
    after, directive = turn(after, question=NO_FACT_QUESTION, interest="positive")
    assert (after.stage, directive.action) == ("qualification", "ask_slot")


def test_a_fact_backed_answer_or_a_turn_without_a_question_resets_the_count() -> None:
    answered, directive = turn(
        at("pitch", deferred_questions=1), question="What is the shelf life of the cookies?"
    )
    assert directive.fact_ids == ["F-3"] and answered.deferred_questions == 0
    quiet, _ = turn(at("discovery", deferred_questions=1), interest="positive")
    assert quiet.deferred_questions == 0


def test_a_turn_that_returns_early_still_breaks_the_run_of_deferred_questions() -> None:
    """An "are you an AI?" turn between two unanswerable questions makes them not consecutive."""
    progress = at("discovery", deferred_questions=1)
    after, directive = turn(progress, asks_if_ai=True)
    assert (directive.action, after.deferred_questions) == ("disclose_ai", 0)
    again, directive = turn(after, question=NO_FACT_QUESTION)
    assert (directive.action, again.deferred_questions) == ("answer_question", 1)


ASKED = "What does the brand want to cover in the meeting?"  # no approved fact answers it
ASKED_AGAIN = "What does the brand want to cover?"


def test_a_repeated_question_without_a_no_is_not_resistance() -> None:
    """Dev p002: the partner asked the same thing again and again, the classifier read the repeats
    as resistance, and once the deferral cap let the step happen the call ended `not_interested`."""
    first, _ = turn(at("qualification"), question=ASKED)
    assert first.last_question == ASKED
    after, directive = turn(first, question=ASKED_AGAIN, resistance=True)
    assert directive.action == "ask_slot" and after.retries_used == {}
    assert after.outcome is None


@pytest.mark.parametrize(
    "signals",
    [{"interest": "negative"}, {"agrees_to_meeting": False}],
    ids=["interest-negative", "declines-the-meeting"],
)
def test_a_repeated_question_with_a_real_no_is_still_resistance(signals: dict[str, Any]) -> None:
    first, _ = turn(at("qualification"), question=ASKED)
    after, _ = turn(first, question=ASKED_AGAIN, resistance=True, **signals)
    assert after.outcome == "disqualified" or after.retries_used == {"qualification": 1}


def test_a_different_question_with_resistance_is_still_resistance() -> None:
    first, _ = turn(at("qualification"), question=ASKED)
    after, directive = turn(first, question="Who else do you sell to?", resistance=True)
    assert directive.action == "retry_once" and after.retries_used == {"qualification": 1}


def test_the_last_question_is_forgotten_after_a_turn_without_one() -> None:
    first, _ = turn(at("qualification"), question=ASKED)
    quiet, _ = turn(first, interest="positive")
    assert quiet.last_question is None


def test_closing_answers_one_unanswerable_question_then_signs_off_on_the_repeat() -> None:
    """p012: after the booking the partner asked the same question 6 more times."""
    closing = at("closing", closing_outcome="meeting_booked")
    after, directive = turn(closing, question=NO_FACT_QUESTION)
    assert (after.stage, directive.action, after.deferred_questions) == (
        "closing",
        "answer_question",
        1,
    )
    after, directive = turn(after, question=NO_FACT_QUESTION)
    assert (after.stage, after.outcome, directive.action) == ("ended", "meeting_booked", "close")


def test_closing_a_fact_backed_answer_resets_and_an_open_question_is_not_counted() -> None:
    closing = at("closing", closing_outcome="meeting_booked", deferred_questions=1)
    after, directive = turn(closing, question="What is the shelf life of the cookies?")
    assert directive.fact_ids == ["F-3"] and after.deferred_questions == 0
    pending = at("closing", closing_outcome="meeting_booked", open_question=True)
    after, directive = turn(pending)
    assert (after.deferred_questions, directive.action) == (0, "answer_question")


def test_the_question_that_came_with_the_booking_is_answered_with_its_facts() -> None:
    """Before 27 Nov closing answered it with no facts: only a flag was kept, not the text."""
    booked, _ = turn(handoff(), agrees_to_meeting=True, question=SHELF_LIFE)
    assert booked.open_question_text == SHELF_LIFE
    after, directive = turn(booked)
    assert directive == Directive(action="answer_question", fact_ids=["F-3"])
    assert (after.open_question, after.open_question_text) == (False, None)


def test_a_new_question_in_closing_does_not_drop_the_one_from_the_booking() -> None:
    pending = at(
        "closing",
        closing_outcome="meeting_booked",
        open_question=True,
        open_question_text=SHELF_LIFE,
        deferred_questions=1,
    )
    after, directive = turn(pending, question=NO_FACT_QUESTION)
    assert (after.stage, directive.action, directive.fact_ids) == (
        "closing",
        "answer_question",
        ["F-3"],
    )
    # the new one had no fact, so it counts (1 -> 2), but the call does not sign off on a turn
    # that still owed the partner an answer to the earlier question
    assert after.deferred_questions == 2 and not after.open_question


def test_a_question_that_arrives_with_the_booking_does_not_start_the_closing_count() -> None:
    progress = handoff(deferred_questions=1)
    after, _ = turn(progress, agrees_to_meeting=True, question=NO_FACT_QUESTION)
    assert after.stage == "closing" and after.open_question and after.deferred_questions == 0


def test_max_turns_ends_the_call_as_incomplete() -> None:
    after, directive = turn(at("qualification", turns=29), slot_values={"role": "owner"})
    assert (after.outcome, directive.action, after.turns) == ("incomplete", "close", 30)
    capped, _ = advance(
        at("discovery", turns=4), TurnSignals(), PLAYBOOK, BRAND, now=NOW, max_turns=5
    )
    assert capped.outcome == "incomplete"


def test_the_turn_limit_keeps_a_booked_outcome() -> None:
    after, _ = turn(
        at("closing", turns=29, closing_outcome="callback_booked"), question="One more thing?"
    )
    assert after.outcome == "callback_booked"


def test_an_ended_call_cannot_advance_and_the_input_is_not_changed() -> None:
    with pytest.raises(CallEnded):
        turn(at("ended", outcome="opted_out"))
    progress = at("qualification", asked_slots=["role"])
    before = progress.model_copy(deep=True)
    turn(progress, slot_values={"role": "owner"})
    assert progress == before


# --- facts and territory ------------------------------------------------------------


def test_select_facts_prefers_tags_that_match_the_slots() -> None:
    slots = {
        "role": "owner",
        "categories": "snacks, natural foods",
        "territory": "Northern California",
    }
    assert select_facts(BRAND, slots) == ["F-2", "F-8", "F-1"]


def test_select_facts_falls_back_to_the_first_facts() -> None:
    assert select_facts(BRAND, {}) == ["F-1", "F-2"]
    assert select_facts(BRAND.model_copy(update={"approved_facts": []}), {"role": "x"}) == []


def test_matching_facts_reads_plurals() -> None:
    assert matching_facts(BRAND, ["Can you send a sample?"]) == ["F-6"]


@pytest.mark.parametrize(
    ("territory", "regions", "fits"),
    [
        ("Northern California", ["California", "Oregon"], True),
        ("oregon and idaho", ["California", "Oregon"], True),
        ("Texas", ["California", "Oregon"], False),
        ("We sell nationwide", ["California"], True),
        ("Texas", [], True),
        ("OR", ["Oregon"], False),  # abbreviations are not guessed
    ],
)
def test_territory_fits(territory: str, regions: list[str], fits: bool) -> None:
    assert territory_fits(territory, regions) is fits
