"""
The **ChoreOps calls** of the bridge.

The bridge of :mod:`custom_components.lerntausch.choreops_bridge` reports the
parents' decisions back to ChoreOps. This module is the part that speaks:
the three services of ChoreOps that LernTausch calls, the names they take
and the way a failure is reported.

The **services** (ChoreOps 1.6.0, domain ``choreops``):

* ``choreops.approve_reward`` -- ``approver_name``, ``user_name`` and
  ``reward_name`` are required, ``cost_override`` (a number) and
  ``config_entry_id`` are optional. The reward is approved and its points
  debited.
* ``choreops.disapprove_reward`` -- ``approver_name``, ``user_name`` and
  ``reward_name`` are required, ``config_entry_id`` is optional.
* ``choreops.apply_bonus`` -- ``approver_name``, ``user_name`` and
  ``bonus_name`` are required, ``config_entry_id`` is optional.

Three rules shape every call:

* **The context of the parent who decided.** ChoreOps checks the rights of
  the acting account itself (``is_user_authorized_for_action``), so the call
  carries ``context=Context(user_id=...)`` of the parent who decided. A
  decision nobody made (the window closed) carries the system context.
* **The approver label never blocks a call.** ``approver_name`` is a required
  field of ChoreOps' services, but ChoreOps uses it only as the name in its
  log and notifications -- the rights check runs on the context account, and
  ChoreOps creates no approver entity to pick a name from. A mapping without
  an ``approver_name`` therefore falls back to the deciding parent's account
  name and, without an account, to :data:`DEFAULT_ACTOR_NAME`; refusing to
  call would leave every reward of a default mapping unreported.
* **A failure is a repair note, never a silent error.** A name that was
  renamed, a reward that was deleted, an unloaded ChoreOps: the call fails,
  the note ``choreops_link_broken`` says so, and the **LernTausch approval
  stays as it is** -- the decision belongs to the parents, not to ChoreOps.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.core import Context

from .logic import ChoreOpsLink, RewardRequest, approver_for_decision
from .logic.reward_transitions import granted_pairs

if TYPE_CHECKING:
    from homeassistant import HomeAssistant

    from .coordinator import LernTauschCoordinator
    from .logic import State

__all__ = [
    "CHOREOPS_DOMAIN",
    "DEFAULT_ACTOR_NAME",
    "NOTE_BROKEN",
    "actor_name",
    "auto_granted_children",
    "call_choreops",
    "report_auto_bonus",
    "report_bonus",
    "report_choreops_decision",
    "report_choreops_transition",
    "report_decision",
    "report_expiry",
]

#: The domain of the ChoreOps integration -- the only one LernTausch speaks to.
CHOREOPS_DOMAIN = "choreops"

#: The services of ChoreOps the bridge calls.
SERVICE_APPROVE_REWARD = "approve_reward"
SERVICE_DISAPPROVE_REWARD = "disapprove_reward"
SERVICE_APPLY_BONUS = "apply_bonus"

#: The repair note of a broken link: a name that was renamed, a reward that
#: was deleted or a ChoreOps that was unloaded.
NOTE_BROKEN = "choreops_link_broken"

#: The approver label used when the mapping names no approver and nobody is
#: behind the call (the window of a task closed).
DEFAULT_ACTOR_NAME = "LernTausch"


async def actor_name(
    hass: HomeAssistant,
    link: ChoreOpsLink,
    user_id: str | None,
) -> str:
    """
    Return the name ChoreOps records as the approver of a call.

    The mapping's own approver (or the deciding parent's mapped approver)
    wins, because that is the name the family chose. Without one the display
    name of the deciding Home Assistant account is used, and without an
    account -- an expiry nobody decided -- :data:`DEFAULT_ACTOR_NAME`. The
    name is only the label ChoreOps writes into its log and notifications;
    who may act is decided by ChoreOps from the context's ``user_id`` alone.
    """
    approver = approver_for_decision(link, user_id)
    if approver:
        return approver
    if user_id:
        try:
            user = await hass.auth.async_get_user(user_id)
        except Exception:  # noqa: BLE001 -- an unreadable account never blocks the report
            user = None
        name = str(getattr(user, "name", "") or "").strip()
        if name:
            return name
    return DEFAULT_ACTOR_NAME


async def call_choreops(
    hass: HomeAssistant,
    service: str,
    data: dict[str, object],
    *,
    user_id: str | None,
    subject: str,
) -> tuple[str, ...]:
    """
    Call one ChoreOps service and report what went wrong.

    The call carries the **context of the parent who decided** -- or the
    system context, when nobody decided (the window closed) -- so that
    ChoreOps' own rights check sees who acts. A call that fails is the note
    ``choreops_link_broken``: the LernTausch decision stays as it is, and the
    user is told that ChoreOps did not get the word.
    """
    context = Context(user_id=user_id) if user_id else Context()
    try:
        await hass.services.async_call(
            CHOREOPS_DOMAIN,
            service,
            data,
            blocking=True,
            context=context,
        )
    except Exception as err:  # noqa: BLE001 -- a broken link must not break the decision
        return (f"{NOTE_BROKEN}: {subject} ({service} failed: {err})",)
    return ()


async def report_decision(
    hass: HomeAssistant,
    link: ChoreOpsLink,
    *,
    granted: bool,
    user_id: str | None,
) -> tuple[str, ...]:
    """Call ChoreOps: the reward of the pair is approved or refused."""
    data: dict[str, object] = {
        "approver_name": await actor_name(hass, link, user_id),
        "user_name": link.user_name,
        "reward_name": link.reward_name,
        "config_entry_id": link.choreops_entry_id,
    }
    if granted and link.cost_override is not None:
        data["cost_override"] = link.cost_override
    service = SERVICE_APPROVE_REWARD if granted else SERVICE_DISAPPROVE_REWARD
    return await call_choreops(hass, service, data, user_id=user_id, subject=link.child_id)


async def report_bonus(
    hass: HomeAssistant,
    link: ChoreOpsLink,
    *,
    user_id: str | None,
) -> tuple[str, ...]:
    """Award the ChoreOps bonus of the mapping ("Lernen bringt Punkte")."""
    if not link.bonus_name:
        return ()
    data: dict[str, object] = {
        "approver_name": await actor_name(hass, link, user_id),
        "user_name": link.user_name,
        "bonus_name": link.bonus_name,
        "config_entry_id": link.choreops_entry_id,
    }
    return await call_choreops(
        hass,
        SERVICE_APPLY_BONUS,
        data,
        user_id=user_id,
        subject=link.child_id,
    )


async def report_expiry(hass: HomeAssistant, link: ChoreOpsLink) -> tuple[str, ...]:
    """
    Tell ChoreOps that the window of a claimed reward closed.

    Nobody decided here -- the task simply ran out of time -- so the call
    carries the **system context**: there is no parent behind it. The approver
    label is the mapping's default, or :data:`DEFAULT_ACTOR_NAME`.
    """
    data: dict[str, object] = {
        "approver_name": await actor_name(hass, link, None),
        "user_name": link.user_name,
        "reward_name": link.reward_name,
        "config_entry_id": link.choreops_entry_id,
    }
    return await call_choreops(
        hass,
        SERVICE_DISAPPROVE_REWARD,
        data,
        user_id=None,
        subject=link.child_id,
    )


def auto_granted_children(before: State, after: State) -> tuple[str, ...]:
    """
    Return the children whose privilege grew **without** a parent's word.

    A rule that asks for no confirmation unlocks its privilege with the
    answer itself -- that is a granted task too, and its bonus belongs to the
    child of the result. A task that waited for a parent is not counted here:
    its result is not new in this transition, and the approval path of the
    bridge awards the bonus itself.
    """
    known = {result.challenge_id for result in before.results}
    granted = {child_id for child_id, _ in granted_pairs(before, after)}
    children: list[str] = []
    for result in after.results:
        if result.challenge_id in known or not result.correct:
            continue
        if result.child_id in granted and result.child_id not in children:
            children.append(result.child_id)
    return tuple(children)


async def report_auto_bonus(
    hass: HomeAssistant,
    links: tuple[ChoreOpsLink, ...],
    before: State,
    after: State,
) -> tuple[str, ...]:
    """Award the bonus of every task that was granted without a parent."""
    notes: list[str] = []
    for child_id in auto_granted_children(before, after):
        link = next((one for one in links if one.child_id == child_id), None)
        if link is None:
            continue
        notes += await report_bonus(hass, link, user_id=None)
    return tuple(notes)


async def report_choreops_decision(
    coordinator: LernTauschCoordinator,
    challenge_id: str,
    request: RewardRequest | None,
    *,
    granted: bool,
    user_id: str | None,
) -> tuple[str, ...]:
    """
    Report the parent's decision to ChoreOps.

    The coordinator holds the bridge of its entry; an entry without one (no
    mapping, or a test that drives the coordinator directly) reports nothing.
    What went wrong is recorded as a repair note of the coordinator.
    """
    bridge = coordinator.choreops_bridge
    if bridge is None:
        return ()
    notes = await bridge.async_decided(
        challenge_id,
        request,
        granted=granted,
        user_id=user_id,
    )
    if notes:
        coordinator.repair_issues = (*coordinator.repair_issues, *notes)
    return notes


async def report_choreops_transition(
    coordinator: LernTauschCoordinator,
    before: State,
) -> tuple[str, ...]:
    """
    Report what a transition did to ChoreOps.

    The expiry of a claimed reward and the bonus of a task that was granted
    without a parent are reported here -- the hook that runs after every
    transition, next to the entity action of AP60.
    """
    bridge = coordinator.choreops_bridge
    if bridge is None:
        return ()
    return await bridge.async_transition(before, coordinator.state)
