"""
The notify targets **table** of one entry (v1.1.0).

The table holds, per child and per parent, the name of the notify service
Home Assistant should be called for that recipient. The construction is
immutable from the outside: every mutation returns a new instance, so two
readers always see the same view.

The class lives in its own module so the parsing helpers of
:mod:`custom_components.lerntausch.notify.targets` stay under the 400-line
budget.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from .targets import BLOCKED_NOTIFY_SERVICES, normalise_notify_target

__all__ = [
    "NotifyTarget",
    "NotifyTargets",
    "child_collision",
    "child_target_of",
    "child_targets_of",
    "empty_notify_targets",
    "notify_targets_of_entry",
    "parent_collision",
    "parent_target_of",
    "parent_targets_of",
    "targets_for_role",
]


class NotifyTarget:
    """One configured notify target: the recipient, the role and the service."""

    __slots__ = ("_role", "_recipient", "_service")

    def __init__(self, role: str, recipient: str, service: str) -> None:
        self._role = role
        self._recipient = recipient
        self._service = service

    @property
    def role(self) -> str:
        return self._role

    @property
    def recipient(self) -> str:
        return self._recipient

    @property
    def service(self) -> str:
        return self._service

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, NotifyTarget):
            return NotImplemented
        return (
            self._role == other._role
            and self._recipient == other._recipient
            and self._service == other._service
        )

    def __hash__(self) -> int:
        return hash((self._role, self._recipient, self._service))

    def __repr__(self) -> str:
        return (
            f"NotifyTarget(role={self._role!r}, "
            f"recipient={self._recipient!r}, service={self._service!r})"
        )


class NotifyTargets:
    """The table of notify targets for one entry."""

    __slots__ = ("_children", "_parents", "_by_service")

    def __init__(
        self,
        children: Mapping[str, str],
        parents: Mapping[str, str],
    ) -> None:
        cleaned_children: dict[str, str] = {}
        cleaned_parents: dict[str, str] = {}
        for child_id, service in children.items():
            if not isinstance(service, str) or not service:
                continue
            if service in BLOCKED_NOTIFY_SERVICES:
                continue
            cleaned_children[child_id] = service
        for parent_id, service in parents.items():
            if not isinstance(service, str) or not service:
                continue
            if service in BLOCKED_NOTIFY_SERVICES:
                continue
            cleaned_parents[parent_id] = service
        self._children = dict(cleaned_children)
        self._parents = dict(cleaned_parents)
        # A service may name one child and one parent only.
        self._by_service: dict[str, tuple[str, str]] = {}
        for child_id, service in self._children.items():
            self._by_service.setdefault(service, ("child", child_id))
        for parent_id, service in self._parents.items():
            self._by_service[service] = ("parent", parent_id)

    @property
    def children(self) -> Mapping[str, str]:
        return dict(self._children)

    @property
    def parents(self) -> Mapping[str, str]:
        return dict(self._parents)

    def is_empty(self) -> bool:
        return not self._children and not self._parents

    def has_any(self) -> bool:
        return bool(self._children) or bool(self._parents)

    def services(self) -> set[str]:
        return set(self._by_service.keys())

    def owner_of(self, service: str) -> tuple[str, str] | None:
        return self._by_service.get(service)

    def with_child(self, child_id: str, service: str | None) -> NotifyTargets:
        next_children = dict(self._children)
        if service is None or service == "":
            next_children.pop(child_id, None)
        else:
            next_children[child_id] = service
        return NotifyTargets(next_children, self._parents)

    def with_parent(self, parent_id: str, service: str | None) -> NotifyTargets:
        next_parents = dict(self._parents)
        if service is None or service == "":
            next_parents.pop(parent_id, None)
        else:
            next_parents[parent_id] = service
        return NotifyTargets(self._children, next_parents)


def empty_notify_targets() -> NotifyTargets:
    return NotifyTargets({}, {})


def _collect_role_targets(
    subentries: Iterable[Mapping[str, object]],
) -> dict[str, str]:
    result: dict[str, str] = {}
    owners: dict[str, str] = {}
    for subentry in subentries:
        targets = subentry.get("notify_targets")
        if not isinstance(targets, Mapping):
            continue
        for recipient_id, value in targets.items():
            if not isinstance(recipient_id, str) or not recipient_id:
                continue
            name = normalise_notify_target(value)
            if name is None:
                continue
            existing = owners.get(name)
            if existing is not None and existing != recipient_id:
                continue
            result[recipient_id] = name
            owners[name] = recipient_id
    return result


def child_targets_of(subentries: Iterable[Mapping[str, object]]) -> dict[str, str]:
    return _collect_role_targets(subentries)


def parent_targets_of(subentries: Iterable[Mapping[str, object]]) -> dict[str, str]:
    return _collect_role_targets(subentries)


def notify_targets_of_entry(
    children_subentries: Iterable[Mapping[str, object]],
    parent_subentries: Iterable[Mapping[str, object]],
) -> NotifyTargets:
    children = child_targets_of(children_subentries)
    parents = parent_targets_of(parent_subentries)
    for parent_id, service in list(parents.items()):
        if service in children.values():
            parents.pop(parent_id, None)
    return NotifyTargets(children, parents)


def child_target_of(targets: NotifyTargets, child_id: str) -> str | None:
    return targets.children.get(child_id)


def parent_target_of(targets: NotifyTargets, parent_id: str) -> str | None:
    return targets.parents.get(parent_id)


def child_collision(
    targets: NotifyTargets,
    child_id: str,
    service: str,
) -> str | None:
    name = normalise_notify_target(service)
    if name is None:
        return None
    for other_id, other_service in targets.children.items():
        if other_service == name and other_id != child_id:
            return other_id
    return None


def parent_collision(
    targets: NotifyTargets,
    parent_id: str,
    service: str,
) -> str | None:
    name = normalise_notify_target(service)
    if name is None:
        return None
    for other_id, other_service in targets.parents.items():
        if other_service == name and other_id != parent_id:
            return other_id
    return None


def targets_for_role(targets: NotifyTargets, role: str) -> Mapping[str, str]:
    if role == "child":
        return targets.children
    if role == "parent":
        return targets.parents
    return {}


def refused_targets(
    children_subentries: Iterable[Mapping[str, object]],
    parent_subentries: Iterable[Mapping[str, object]],
) -> tuple[str, ...]:
    notes: list[str] = []
    for subentry in children_subentries:
        targets = subentry.get("notify_targets")
        if not isinstance(targets, Mapping):
            continue
        for child_id, value in targets.items():
            if not isinstance(value, str) or not value:
                continue
            name = normalise_notify_target(value)
            if name is None and value not in ("", "none"):
                notes.append(
                    f"child_notify_target_unusable: {child_id}: {value!r}"
                )
                continue
            if name is None:
                continue
            if name in BLOCKED_NOTIFY_SERVICES:
                notes.append(
                    f"notify_target_blocked_service: child {child_id}: {name}"
                )
    for subentry in parent_subentries:
        targets = subentry.get("notify_targets")
        if not isinstance(targets, Mapping):
            continue
        for parent_id, value in targets.items():
            if not isinstance(value, str) or not value:
                continue
            name = normalise_notify_target(value)
            if name is None and value not in ("", "none"):
                notes.append(
                    f"parent_notify_target_unusable: {parent_id}: {value!r}"
                )
                continue
            if name is None:
                continue
            if name in BLOCKED_NOTIFY_SERVICES:
                notes.append(
                    f"notify_target_blocked_service: parent {parent_id}: {name}"
                )
    return tuple(notes)
