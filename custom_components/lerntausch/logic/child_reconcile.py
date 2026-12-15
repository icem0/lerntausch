"""
The **reconciliation** of the stored children with the configured ones (AP86).

The subentry configures the **person** (the account, the birth year, the school
type); the stored document holds the **runtime data** of the child -- its
privileges, its lockout and, since AP86, its score. A child of the document
without a matching subentry is *dropped*: its open challenges and its results
would reference an unknown child and fail the validation, so they are pruned
with it and reported as a repair note.

The module is apart from ``children.py`` because the reconciliation is a
different job from the reading of a subentry -- and because the file would
otherwise grow past the repository's 400-line budget.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from .models_validation import validate_state

if TYPE_CHECKING:
    from .models import Child, State

__all__ = ["reconcile_children"]


def reconcile_children(state: State, children: tuple[Child, ...]) -> tuple[State, tuple[str, ...]]:
    """
    Replace the state's children with the configured ones, pruning orphaned runtime.

    Rule 5 of ``docs/WORKINGPLAN.md`` §5: a ``State`` child without a matching
    subentry is *dropped*, not kept alive. Its open challenges and recorded results
    would otherwise reference an unknown child and fail ``validate_state``, so they
    are pruned together with it and reported as a repair note -- the same named-invariant
    summary shape ``adapter_repair.py`` returns for ``lerntausch_repair_state``.
    """
    keep = {child.child_id for child in children}
    issues: list[str] = []
    dropped = sorted(child.child_id for child in state.children if child.child_id not in keep)
    if dropped:
        issues.append(f"state_children_without_subentry: {dropped}")
    challenges = tuple(
        challenge for challenge in state.challenges if challenge.child_id in keep
    )
    results = tuple(result for result in state.results if result.child_id in keep)
    lost_challenges = len(state.challenges) - len(challenges)
    lost_results = len(state.results) - len(results)
    if lost_challenges or lost_results:
        issues.append(
            f"pruned_runtime_of_dropped_children: {lost_challenges} challenges, "
            f"{lost_results} results"
        )
    reconciled = replace(
        state,
        children=children,
        challenges=challenges,
        results=results,
    )
    validate_state(reconciled)
    return reconciled, tuple(issues)
