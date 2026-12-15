/**
 * The resolution of a wire document into what the card may show (AP47).
 *
 * The logic lives apart from the element (`lerntausch-cards.ts`) and from the
 * types (`card-model.ts`), because it is the part that decides **which child**
 * a card speaks for -- and that decision is a rights decision, not a cosmetic
 * one. It is a pure function of the document and the card's configuration, so
 * it is testable without a browser (see `card-state.test.ts`).
 *
 * Two rules, both about authority:
 *
 * 1. **The child id comes from the authority, not from the configuration.**
 *    ``state.viewer`` exists only in the child view and names the child the
 *    server filtered the document for; it therefore wins over the card's
 *    ``child_id``. A parent view has no ``viewer`` and falls back to the
 *    configured child. Either way the card speaks for exactly one child.
 * 2. **The offer button hangs on the role, not on the existence of *some*
 *    child.** A child never offers. A parent may offer, but only for the
 *    configured child, and only if that child exists in ``state.children``.
 *
 * The challenge is read for the same authoritative child in both views, so a
 * card never shows the task of another child -- neither in the child's own
 * view (whose document holds the viewer's challenges only) nor in the parent's
 * view (whose document holds the challenges of every child).
 */

import { exerciseFrom } from "./card-exercise";
import type {
  ChallengeView,
  ChildStatus,
  WireChallenge,
  WireChildStatus,
  WireState,
} from "./card-model";

/**
 * The role of the viewer behind a wire document.
 *
 * ``child`` is a child connection: the server filtered the document for that
 * child and it carries nothing else. ``parent`` is a privilege holder: the
 * document is the whole state, with every child. ``unknown`` is a document
 * that fits neither shape -- the card then shows nothing rather than guessing.
 */
export type CardRole = "parent" | "child" | "unknown";

/**
 * What the card may show for one wire document.
 *
 * The **authority** decides the child: the document's own ``viewer`` wins over
 * the card's configuration, because a child may only ever see their own data
 * (``ws_payload_filter.filter_payload`` hands a child their own challenges and
 * nothing else). Only a parent may offer a challenge, and only for a child
 * that really exists in the document.
 */
export interface CardResolution {
  /** The authoritative child id the card speaks for. */
  childId?: string;
  /** The role of the viewer behind the document. */
  role: CardRole;
  /** Whether the card may offer a challenge for ``childId``. */
  canOffer: boolean;
  /** The open challenge of ``childId``, if the document carries one. */
  challenge?: ChallengeView;
  /** The data of the *person* behind the rotation (AP35). */
  status?: ChildStatus;
}

/**
 * Resolve one wire document into what the card may show (AP47).
 *
 * See the module docstring for the two rules this applies.
 */
export function resolveCardState(
  state: WireState | undefined,
  configuredChildId?: string,
): CardResolution {
  const viewer = trimmed(state?.viewer);
  const configured = trimmed(configuredChildId);
  // The viewer's own id is the authority: a child may only see their own data.
  const childId = viewer ?? configured;
  // A child document never carries the other children; a parent document
  // always carries its own list. The viewer wins over the list, so a child
  // document stays a child document even if it ever grows a `children` key.
  const role: CardRole = viewer ? "child" : Array.isArray(state?.children) ? "parent" : "unknown";
  // The child the card speaks for has to exist in the document -- otherwise
  // the card would show the task of somebody else.
  const childExists =
    childId !== undefined &&
    (state?.children ?? []).some((child) => child?.child_id === childId);
  const canOffer = role === "parent" && childExists;
  let challenge: ChallengeView | undefined;
  if (role === "child") {
    challenge = openChallengeFromChildView(state?.open_challenges);
  } else if (role === "parent" && childExists && childId !== undefined && state) {
    challenge = openChallengeFromParentView(state, childId);
  }
  const status = childStatusFrom(state, role, childId);
  return { childId, role, canOffer, challenge, status };
}

/**
 * The data of the person behind the rotation, from the view (AP35).
 *
 * A child reads their own status from the child view; a parent reads the
 * child they configured from the list of children. Neither reads it from the
 * entity attribute -- that one is visible to every browser user.
 */
function childStatusFrom(
  state: WireState | undefined,
  role: CardRole,
  childId: string | undefined,
): ChildStatus | undefined {
  if (role === "child") {
    return statusFromChildView(state?.status);
  }
  if (role !== "parent" || childId === undefined) return undefined;
  const child = (state?.children ?? []).find((one) => one?.child_id === childId);
  if (!child) return undefined;
  return {
    name: trimmed(child.name),
    grade: typeof child.grade === "number" ? child.grade : undefined,
    schoolType: trimmed(child.school_type),
    lockedUntil: typeof child.locked_until === "string" ? child.locked_until : null,
    exercise: exerciseFrom(state?.exercise_progress?.children?.[childId]),
  };
}

/** The person data of the child view's own status. */
function statusFromChildView(status: WireChildStatus | undefined): ChildStatus | undefined {
  if (!status) return undefined;
  return {
    name: trimmed(status.child_name),
    grade: typeof status.grade === "number" ? status.grade : undefined,
    schoolType: trimmed(status.school_type),
    lockedUntil: typeof status.locked_until === "string" ? status.locked_until : null,
    exercise: exerciseFrom(status.exercise),
  };
}

/**
 * The open challenge of a child view.
 *
 * The server already reduced the document to the viewer's own open challenges
 * (``ws_payload_filter.filter_payload``); the newest one is the current task
 * -- the same one the status entity names (``pending[-1]``).
 */
function openChallengeFromChildView(
  open: WireState["open_challenges"],
): ChallengeView | undefined {
  const usable = (open ?? []).filter((item) => Boolean(item?.challenge_id));
  const newest = usable[usable.length - 1];
  if (!newest) return undefined;
  return {
    id: String(newest.challenge_id),
    kind: newest.kind,
    question: String(newest.question || ""),
    // The alternatives of a multiple-choice task travel with the question
    // (AP35) -- without the key that names the right one, so the child still
    // has to choose.
    options: Array.isArray(newest.options)
      ? newest.options.filter((option): option is string => typeof option === "string")
      : undefined,
    image: taskImage(newest.image),
  };
}

/**
 * The open challenge of one child in a parent view.
 *
 * Only the challenges of ``childId`` count, and only the ones without a
 * result -- the same definition the server uses for a child view. The newest
 * of them is the current task.
 */
function openChallengeFromParentView(
  state: WireState,
  childId: string,
): ChallengeView | undefined {
  // Only the results of *this* child count: the ids of the other children
  // are none of this card's business.
  const resolved = new Set(
    (state.results ?? [])
      .filter((result) => !result.child_id || result.child_id === childId)
      .map((result) => result.challenge_id)
      .filter(Boolean),
  );
  const usable = (state.challenges ?? []).filter(
    (item) => isOpenFor(item, childId) && !resolved.has(item.challenge_id),
  );
  const newest = usable[usable.length - 1];
  if (!newest) return undefined;
  const payload = newest.task?.payload || {};
  return {
    id: String(newest.challenge_id),
    kind: newest.task?.kind,
    question: typeof payload.question === "string" ? payload.question : "",
    options: Array.isArray(payload.options)
      ? payload.options.filter((option): option is string => typeof option === "string")
      : undefined,
    image: taskImage(payload.image),
    attempts: newest.attempts_used,
    maxAttempts: newest.max_attempts,
  };
}

/** Whether a challenge of the parent view belongs to ``childId``. */
function isOpenFor(challenge: WireChallenge, childId: string): boolean {
  return (
    challenge?.child_id === childId &&
    typeof challenge.challenge_id === "string" &&
    challenge.challenge_id.length > 0
  );
}

/** Return a trimmed string, or ``undefined`` for anything empty. */
function trimmed(value: unknown): string | undefined {
  return typeof value === "string" && value.trim() ? value.trim() : undefined;
}

/**
 * The picture of a task, when it is one the card may show.
 *
 * Only a path of this Home Assistant (``/lerntausch/media/...``, ``/local/...``)
 * or an ``https`` URL: never ``javascript:`` or another scheme.
 */
export function taskImage(value: unknown): string | undefined {
  if (typeof value !== "string") return undefined;
  const text = value.trim();
  return /^(\/(?!\/)|https:\/\/)/.test(text) ? text : undefined;
}
