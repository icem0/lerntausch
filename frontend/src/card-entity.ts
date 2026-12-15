/**
 * The workflow facts of the status sensor (AP17, AP35).
 *
 * The status entity of a child carries the **rotation**: the phase, the
 * lockout state, the attempts and the due window of the open challenge.
 *
 * It carries **nothing about the person** (AP35/F9): an entity attribute is
 * visible to every browser user -- a sibling included -- so the name, the
 * class, the school type and the lockout time travel in the rights-filtered
 * WebSocket view instead. That is why the two kinds of facts are merged here
 * and not read from one place: the entity knows the rotation, the view knows
 * the person.
 */

import type { ChildStatus, Hass, StatusView } from "./card-model";

/**
 * Read the workflow facts of a status entity.
 *
 * The entity that is not registered (yet) yields nothing -- the card then
 * shows what the view says and waits for the entity.
 */
export function statusFromEntity(
  hass: Hass | undefined,
  entityId: string | undefined,
): StatusView | undefined {
  if (!hass || !entityId) return undefined;
  const entity = hass.states[entityId];
  if (!entity) return undefined;
  const attributes = entity.attributes;
  return {
    phase: entity.state,
    locked: attributes.locked === true,
    attempts: typeof attributes.attempts_used === "number" ? attributes.attempts_used : null,
    maxAttempts:
      typeof attributes.max_attempts === "number" ? attributes.max_attempts : null,
    dueAt:
      typeof attributes.challenge_due_at === "string" ? attributes.challenge_due_at : null,
  };
}

/** Merge the workflow facts of the entity into the status of the card. */
export function withEntityStatus(
  status: StatusView | undefined,
  entity: StatusView,
): StatusView {
  return {
    ...(status ?? { phase: "", locked: false }),
    phase: entity.phase,
    locked: entity.locked,
    attempts: entity.attempts,
    maxAttempts: entity.maxAttempts,
    dueAt: entity.dueAt,
  };
}

/**
 * Merge the person data of the view into the status of the card.
 *
 * The person data is replaced as a whole -- a card that changes its child
 * must not keep the old name.
 */
export function withPersonStatus(
  status: StatusView | undefined,
  person: ChildStatus | undefined,
): StatusView {
  return {
    ...(status ?? { phase: "", locked: false }),
    name: person?.name,
    grade: person?.grade,
    schoolType: person?.schoolType,
    lockedUntil: person?.lockedUntil ?? null,
    exercise: person?.exercise,
  };
}
