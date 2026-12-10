/**
 * The parent's waiting answers (AP62).
 *
 * **AP59** gave a correct answer a lifecycle: it waits in ``pending`` until a
 * parent grants or refuses it. The backend lists those answers in the
 * **parent** document (``pending_approvals``, ``ws_parent_view``) -- a child
 * document carries no such key at all, not even for their own answer.
 *
 * This module turns that list into what the card shows: the answers **grouped
 * by child**, so a parent with two children sees whose answer it is, and each
 * answer as the facts a parent decides about -- the question, the answer the
 * child gave, the attempts it took and the moment it came in.
 *
 * The logic lives apart from the element (``lerntausch-cards.ts``) and from the
 * markup (``card-approvals-view.ts``), because it is a pure function of the
 * wire document and therefore testable without a browser.
 */

import type { WireApproval, WireState } from "./card-model";

/** One waiting answer, as the card shows it. */
export interface ApprovalEntry {
  /** The challenge the decision is about -- the id the command takes. */
  challengeId: string;
  childId: string;
  childName: string;
  question: string;
  /** The answer the child gave, in words. */
  answer: string;
  attempts?: number;
  resolvedAt?: string;
}

/** The waiting answers of one child. */
export interface ApprovalGroup {
  childId: string;
  childName: string;
  entries: ApprovalEntry[];
}

/** What the card may show about the waiting answers. */
export interface ApprovalView {
  /**
   * Whether the document carries the list at all.
   *
   * The parent document always does -- with an empty list when nothing waits.
   * A child document never does, so the card tells the two apart by this.
   */
  present: boolean;
  groups: ApprovalGroup[];
}

/**
 * Resolve the waiting answers of a wire document.
 *
 * The records arrive oldest first and are grouped by the child they belong to;
 * the groups keep the order of the first answer of their child, so the list
 * reads the way the answers came in.
 */
export function resolveApprovals(state?: WireState): ApprovalView {
  const records = state?.pending_approvals;
  if (!Array.isArray(records)) return { present: false, groups: [] };
  const groups: ApprovalGroup[] = [];
  const byChild = new Map<string, ApprovalGroup>();
  for (const record of records) {
    const entry = approvalEntry(record);
    if (!entry) continue;
    let group = byChild.get(entry.childId);
    if (!group) {
      group = { childId: entry.childId, childName: entry.childName, entries: [] };
      byChild.set(entry.childId, group);
      groups.push(group);
    }
    group.entries.push(entry);
  }
  return { present: true, groups };
}

/**
 * Turn one record of the wire list into an entry of the card.
 *
 * A record without a challenge id cannot be decided about, so it is dropped:
 * the buttons address a challenge, and a button without one would do nothing.
 */
function approvalEntry(record: WireApproval | undefined): ApprovalEntry | undefined {
  const challengeId = trimmed(record?.challenge_id);
  if (!challengeId) return undefined;
  return {
    challengeId,
    childId: trimmed(record?.child_id) ?? "",
    childName: trimmed(record?.child_name) ?? "",
    question: trimmed(record?.question) ?? "",
    answer: answerText(record?.given_answer, record?.options),
    attempts: typeof record?.attempts === "number" ? record.attempts : undefined,
    resolvedAt: trimmed(record?.resolved_at),
  };
}

/**
 * Return the answer the child gave, in words.
 *
 * A multiple-choice task stores the **index** of the chosen option, so the
 * index is mapped against the options -- the parent reads "blue" and not "1".
 * An index that does not fit the list, and an answer that is a text (a child
 * may type a word that matches no option), are shown as they are.
 */
export function answerText(given: unknown, options?: string[]): string {
  if (options && options.length > 0) {
    const values = Array.isArray(given) ? given : [given];
    return values.map((value) => optionText(value, options)).join(", ");
  }
  return rawText(given);
}

/** Return the wording of the chosen option, or the raw value. */
function optionText(value: unknown, options: string[]): string {
  if (
    typeof value === "number" &&
    Number.isInteger(value) &&
    value >= 0 &&
    value < options.length
  ) {
    return options[value];
  }
  return rawText(value);
}

/** Return the raw value of an answer as text. */
function rawText(value: unknown): string {
  if (value === null || value === undefined) return "";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  return JSON.stringify(value) ?? "";
}

/** Return a trimmed string, or ``undefined`` for anything empty. */
function trimmed(value: unknown): string | undefined {
  return typeof value === "string" && value.trim() ? value.trim() : undefined;
}
