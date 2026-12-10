/**
 * The tests of the waiting answers in the card element (AP62).
 *
 * A parent document carries the answers that wait for a confirmation
 * (``pending_approvals``), a child document never does. The card lists them
 * grouped by child and offers the two decisions the backend commands expect.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import type { WireApproval, WireState } from "./card-model";
import {
  FakeElement,
  FakeShadowRoot,
  buttonTarget,
  hassWithChild,
  markupOf,
  settle,
  withWindow,
} from "./card-test-dom";

// The element has to exist before the module that extends it is imported.
(globalThis as unknown as { HTMLElement: unknown }).HTMLElement = FakeElement;

const { LernTauschCardsCard } = await import("./lerntausch-cards");

describe("the waiting answers of a parent (AP62)", () => {
  /** One record of the parent's list, as the backend builds it. */
  const RECORD: WireApproval = {
    challenge_id: "ch-ada-f8385cda453343f4-0",
    child_id: "ada",
    child_name: "Ada",
    kind: "math",
    question: "7 - 3 = ?",
    given_answer: 4,
    attempts: 1,
    resolved_at: "2026-12-03T16:01:00",
  };

  /** A parent document with the given waiting answers. */
  function parentDocument(records: WireApproval[] = [RECORD]): WireState {
    return {
      children: [{ child_id: "ada", name: "Ada" }],
      challenges: [],
      results: [],
      pending_approvals: records,
    };
  }

  it("shows the waiting answers of a parent document", async () => {
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status", show_approvals: true });
    const hass = hassWithChild();
    hass.callWS = async <T>(_message: Record<string, unknown>): Promise<T> =>
      parentDocument() as unknown as T;
    card.hass = hass;
    await settle();
    const markup = markupOf(card);
    expect(markup).toContain("Open approvals");
    expect(markup).toContain("7 - 3 = ?");
    // The answer the child gave and the attempts it took.
    expect(markup).toContain("Answer: 4");
    expect(markup).toContain("Attempt 1");
    expect(markup).toContain("Approve");
    expect(markup).toContain("Deny");
  });

  it("shows no waiting answers in the document of a child", async () => {
    // The child document carries no list at all -- not even for their own
    // answer.
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status", show_approvals: true });
    const hass = hassWithChild();
    hass.callWS = async <T>(_message: Record<string, unknown>): Promise<T> =>
      ({
        viewer: "ada",
        status: { child_name: "Ada" },
        open_challenges: [],
      }) as unknown as T;
    card.hass = hass;
    await settle();
    const markup = markupOf(card);
    expect(markup).not.toContain("Open approvals");
    expect(markup).not.toContain("Approve");
  });

  it("shows no waiting answers when the switch is off", async () => {
    // The card is the child's card today: the approvals are the parent's
    // opt-in.
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status" });
    const hass = hassWithChild();
    hass.callWS = async <T>(_message: Record<string, unknown>): Promise<T> =>
      parentDocument() as unknown as T;
    card.hass = hass;
    await settle();
    expect(markupOf(card)).not.toContain("Open approvals");
  });

  it("shows the waiting answers when the switch is turned on later", async () => {
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status" });
    const hass = hassWithChild();
    hass.callWS = async <T>(_message: Record<string, unknown>): Promise<T> =>
      parentDocument() as unknown as T;
    card.hass = hass;
    await settle();
    expect(markupOf(card)).not.toContain("Open approvals");
    // The switch is turned on in the editor: the list the card already knows
    // shows up.
    card.setConfig({ child_entity: "sensor.anna_status", show_approvals: true });
    await settle();
    expect(markupOf(card)).toContain("Open approvals");
    expect(markupOf(card)).toContain("7 - 3 = ?");
  });

  it("approves a waiting answer with its challenge id", async () => {
    await withWindow(async () => {
      const sent: Array<Record<string, unknown>> = [];
      const card = new LernTauschCardsCard();
      card.setConfig({ child_entity: "sensor.anna_status", show_approvals: true });
      const hass = hassWithChild();
      hass.callWS = async <T>(message: Record<string, unknown>): Promise<T> => {
        sent.push(message);
        return parentDocument() as unknown as T;
      };
      card.hass = hass;
      await settle();
      (card.shadowRoot as unknown as FakeShadowRoot).click(
        buttonTarget("approve", "ch-ada-f8385cda453343f4-0"),
      );
      await settle();
      expect(sent).toContainEqual({
        type: "lerntausch/approve_answer",
        challenge_id: "ch-ada-f8385cda453343f4-0",
      });
      // The outcome is announced (AP62).
      expect(markupOf(card)).toContain('role="status"');
      expect(markupOf(card)).toContain("Answer approved.");
    });
  });

  it("denies a waiting answer with its challenge id", async () => {
    await withWindow(async () => {
      const sent: Array<Record<string, unknown>> = [];
      const card = new LernTauschCardsCard();
      card.setConfig({ child_entity: "sensor.anna_status", show_approvals: true });
      const hass = hassWithChild();
      hass.callWS = async <T>(message: Record<string, unknown>): Promise<T> => {
        sent.push(message);
        return parentDocument() as unknown as T;
      };
      card.hass = hass;
      await settle();
      (card.shadowRoot as unknown as FakeShadowRoot).click(
        buttonTarget("deny", "ch-ada-f8385cda453343f4-0"),
      );
      await settle();
      expect(sent).toContainEqual({
        type: "lerntausch/deny_answer",
        challenge_id: "ch-ada-f8385cda453343f4-0",
      });
      expect(markupOf(card)).toContain("Answer denied.");
    });
  });

  it("reads the state again after a decision", async () => {
    await withWindow(async () => {
      let decided = false;
      const card = new LernTauschCardsCard();
      card.setConfig({ child_entity: "sensor.anna_status", show_approvals: true });
      const hass = hassWithChild();
      hass.callWS = async <T>(message: Record<string, unknown>): Promise<T> => {
        if (message.type === "lerntausch/approve_answer") {
          decided = true;
          return {} as unknown as T;
        }
        return parentDocument(decided ? [] : [RECORD]) as unknown as T;
      };
      card.hass = hass;
      await settle();
      (card.shadowRoot as unknown as FakeShadowRoot).click(
        buttonTarget("approve", "ch-ada-f8385cda453343f4-0"),
      );
      // The refresh of the state is debounced -- wait for it.
      await new Promise((resolve) => setTimeout(resolve, 250));
      const markup = markupOf(card);
      expect(markup).not.toContain("7 - 3 = ?");
      expect(markup).toContain("No open approvals.");
    });
  });

  it("shows the error of a failed decision", async () => {
    await withWindow(async () => {
      const card = new LernTauschCardsCard();
      card.setConfig({ child_entity: "sensor.anna_status", show_approvals: true });
      const hass = hassWithChild();
      hass.callWS = async <T>(message: Record<string, unknown>): Promise<T> => {
        if (message.type === "lerntausch/approve_answer") {
          throw new Error("no right");
        }
        return parentDocument() as unknown as T;
      };
      card.hass = hass;
      await settle();
      (card.shadowRoot as unknown as FakeShadowRoot).click(
        buttonTarget("approve", "ch-ada-f8385cda453343f4-0"),
      );
      await settle();
      expect(markupOf(card)).toContain("no right");
    });
  });
});
