"""Approving a call's confirmation email (HLD §6.11, §7; PRD §10 step 9).

A booked call saves a confirmation draft as ``pending_approval`` (``graph/call.followup_draft``).
That draft belongs to no chat thread, so the approval gate cannot reach it. ``decide_followup``
is its own small gate: it finds the draft only through the caller's own call record (never a
chat draft, which would then be dispatched a second time when its thread resumes), applies the
same ``outreach.approval.resolve`` rules (an edit goes through the policy again), and an approved
draft goes through the same ``dispatch_email`` (outreach mode and allowlist) as every other.
"""

from typing import Literal

from partner_agents.graph.build import AppDeps
from partner_agents.outreach.approval import resolve
from partner_agents.outreach.email import dispatch_email
from partner_agents.schemas import ApprovalDecision, EmailDraft, OutreachDraft

FollowupAction = Literal["approve", "reject"]


class FollowupRefused(Exception):
    """The decision cannot be applied; ``code`` is the API error code."""

    def __init__(self, code: str, message: str, problems: list[str] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.problems = problems or []


async def decide_followup(
    deps: AppDeps,
    *,
    user_id: str,
    call_id: str,
    action: FollowupAction,
    edit: EmailDraft | None = None,
) -> OutreachDraft:
    """Approve (optionally edited) or reject the call's confirmation draft; return it as saved.

    Raises ``LookupError`` for a call that is not the user's, ``FollowupRefused`` when the call
    has no confirmation draft, it was already decided, or an edit breaks the outreach policy.
    """
    record = await deps.repo.get_call(user_id, call_id)
    if record is None:
        raise LookupError(call_id)
    draft_id = record.followup_draft_id
    draft = await deps.repo.get_draft(user_id, draft_id) if draft_id else None
    if draft is None:
        raise FollowupRefused("no_followup", "This call has no confirmation email.")
    if draft.status != "pending_approval":
        raise FollowupRefused("followup_decided", f"The confirmation email is {draft.status}.")
    if action == "reject":
        decision = ApprovalDecision(reject=[draft.id])
    elif edit is not None:
        decision = ApprovalDecision(edits={draft.id: edit})
    else:
        decision = ApprovalDecision(approve=[draft.id])
    profile = await deps.repo.get_profile(user_id)
    now = deps.clock()
    result = resolve([draft], decision, sender_name=profile.sender_name if profile else "", now=now)
    if result.unresolved:
        problems = result.problems.get(draft.id, [])
        raise FollowupRefused(
            "edit_breaks_policy", "The edit breaks the outreach policy.", problems
        )
    decided = result.decided[0]
    await deps.repo.save_draft(decided)
    if decided.status != "approved":
        return decided
    settings = deps.settings
    sent, _ = await dispatch_email(
        decided,
        mode=settings.outreach_mode,
        allowlist=settings.outreach_allowlist,
        sender=str(profile.sender_email) if profile else "",
        client=deps.gmail,
        now=now,
    )
    await deps.repo.save_draft(sent)
    return sent
