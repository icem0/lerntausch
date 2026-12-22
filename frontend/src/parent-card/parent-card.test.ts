/**
 * The tests of the **card of the parent** as an element (AP91).
 *
 * The card is a Lit element, so it needs a real DOM -- and since AP89 the
 * tests have one (``happy-dom``).
 *
 * What is checked here:
 *
 * * the card lists the waiting answers, grouped by child, with the answer the
 *   child gave and what the confirmation unlocks;
 * * the two decisions are buttons, and they send the decision to the backend;
 * * the card shows every child with its level and its week;
 * * an account that is no parent gets a sentence instead of an empty card.
 *
 * Run them with ``npm test`` (vitest).
 *
 * @vitest-environment happy-dom
 */

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import type { Hass } from "../card-model";
import type { DashboardDocument } from "../ui/base-element";
import { LernTauschParentCard } from "./parent-card";

/** A `hass` that answers the dashboard command with the given document. */
function hassWith(doc: DashboardDocument): { hass: Hass; sent: unknown[] } {
  const sent: unknown[] = [];
  const hass: Hass = {
    states: {},
    language: "de",
    callWS: async <T>(message: Record<string, unknown>): Promise<T> => {
      sent.push(message);
      return doc as unknown as T;
    },
    connection: {
      subscribeMessage: async () => () => undefined,
    },
  };
  return { hass, sent };
}

/**
 * A `hass` whose offer is refused: Home Assistant answers a refused command
 * with an **object** (``code`` and ``message``), not with an error.
 */
function hassWithRefusedOffer(
  doc: DashboardDocument,
  message: string,
): { hass: Hass; sent: unknown[] } {
  const sent: unknown[] = [];
  const hass: Hass = {
    states: {},
    language: "de",
    callWS: async <T>(request: Record<string, unknown>): Promise<T> => {
      sent.push(request);
      if (request.type === "lerntausch/offer_challenge") {
        throw { code: "home_assistant_error", message };
      }
      return doc as unknown as T;
    },
    connection: {
      subscribeMessage: async () => () => undefined,
    },
  };
  return { hass, sent };
}

/** The document of a parent with one waiting answer. */
function parentDocument(overrides: Partial<DashboardDocument> = {}): DashboardDocument {
  return {
    role: "parent",
    children: [
      {
        child_id: "ada",
        name: "Ada",
        grade: 5,
        phase: "awaiting_approval",
        level: 3,
        points: 120,
        day_streak: 3,
        today: 2,
        goal: 3,
        badges: [],
      },
    ],
    pending_approvals: [
      {
        challenge_id: "c1",
        child_id: "ada",
        child_name: "Ada",
        kind: "math",
        question: "7 - 3 = ?",
        given_answer: 4,
        attempts: 1,
        resolved_at: "2026-12-15T16:01:00",
        reward: "Garten",
      },
    ],
    week: { ada: [1, 0, 2, 1, 3, 0, 2] },
    ...overrides,
  };
}

/** The text of a rendered card (without the comments Lit puts between texts). */
function text(markup: string): string {
  return markup.replace(/<!--.*?-->/g, "");
}

/** Build the card, hand it the document and render it. */
async function render(
  doc: DashboardDocument,
): Promise<{ card: LernTauschParentCard; markup: string; sent: unknown[] }> {
  const card = document.createElement("lerntausch-parent-card") as LernTauschParentCard;
  document.body.appendChild(card);
  card.setConfig({});
  const { hass, sent } = hassWith(doc);
  card.hass = hass;
  await card.updateComplete;
  await new Promise((resolve) => setTimeout(resolve, 0));
  await card.updateComplete;
  return { card, markup: text(card.shadowRoot?.innerHTML || ""), sent };
}

beforeEach(() => {
  if (!customElements.get("lerntausch-parent-card")) {
    customElements.define("lerntausch-parent-card", LernTauschParentCard);
  }
});

afterEach(() => {
  document.body.innerHTML = "";
});

describe("the card of the parent (AP91)", () => {
  it("lists the waiting answers with the answer and the reward", async () => {
    const { markup } = await render(parentDocument());
    expect(markup).toContain("Offene Freigaben");
    expect(markup).toContain("7 - 3 = ?");
    expect(markup).toContain("Antwort: 4");
    expect(markup).toContain("Garten");
  });

  it("offers the two decisions", async () => {
    const { markup } = await render(parentDocument());
    expect(markup).toContain("Freigeben");
    expect(markup).toContain("Ablehnen");
  });

  it("shows every child with its level", async () => {
    const { markup } = await render(parentDocument());
    expect(markup).toContain("Ada");
    expect(markup).toContain("Level 3");
    expect(markup).toContain("120");
  });

  it("sends the decision to the backend", async () => {
    const { card, sent } = await render(parentDocument());
    const buttons = card.shadowRoot?.querySelectorAll<HTMLButtonElement>("button") || [];
    const approve = Array.from(buttons).find((one) => one.textContent?.includes("Freigeben"));
    expect(approve).toBeTruthy();
    approve?.click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    await card.updateComplete;
    const decisions = sent.filter(
      (message) => (message as { type?: string })?.type === "lerntausch/approve_answer",
    );
    expect(decisions).toHaveLength(1);
    expect((decisions[0] as { challenge_id?: string }).challenge_id).toBe("c1");
  });

  it("asks once before approving every waiting answer", async () => {
    const { card, sent } = await render(parentDocument());
    const buttons = card.shadowRoot?.querySelectorAll<HTMLButtonElement>("button") || [];
    const start = Array.from(buttons).find((one) => one.textContent?.includes("Alle freigeben"));
    expect(start).toBeTruthy();
    start?.click();
    await card.updateComplete;
    expect(sent.filter((message) => (message as { type?: string })?.type === "lerntausch/approve_answer")).toHaveLength(0);
    const markup = text(card.shadowRoot?.innerHTML || "");
    expect(markup).toContain("Alle 1 offenen Antworten freigeben?");
    const confirm = Array.from(
      card.shadowRoot?.querySelectorAll<HTMLButtonElement>('[role="alertdialog"] button') || [],
    ).find((one) => one.textContent?.includes("Alle freigeben"));
    confirm?.click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    await card.updateComplete;
    expect(sent.filter((message) => (message as { type?: string })?.type === "lerntausch/approve_answer")).toHaveLength(1);
  });

  it("gives the week bars a readable summary", async () => {
    const { markup } = await render(parentDocument());
    expect(markup).toContain('role="img" aria-label="Diese Woche: 1 / 0 / 2 / 1 / 3 / 0 / 2"');
  });

  it("says that it is for parents when the account is no parent", async () => {
    const { markup } = await render(parentDocument({ role: "child" }));
    expect(markup).toContain("Diese Karte ist für Elternkonten.");
  });

  it("links to the exercises instead of offering single tasks", async () => {
    const { markup } = await render(parentDocument());
    expect(markup).toContain("Übungen verwalten");
    expect(markup).not.toContain("Nächste Aufgabe starten");
  });
});
