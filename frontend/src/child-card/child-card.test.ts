// @vitest-environment happy-dom
/**
 * The tests of the **card of the child** as an element (AP90).
 *
 * The card is a Lit element, so it needs a real DOM -- and since AP89 the
 * tests have one (``happy-dom``). That is what makes these tests possible at
 * all: the old card wrote its markup into a stand-in, so nothing about the
 * real rendering, the events or the focus could be checked.
 *
 * What is checked here:
 *
 * * the card renders the head, the progress and the task of the document;
 * * the **states** are rendered: the waiting confirmation, the lockout, the
 *   expired task and the "all done";
 * * the options of a multiple-choice task are buttons, the answer of a number
 *   task is a field with a number keyboard;
 * * the card sends the answer of the child to the backend.
 *
 * Run them with ``npm test`` (vitest).
 */

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import type { Hass } from "../card-model";
import type { DashboardDocument } from "../ui/base-element";
import { LernTauschChildCard } from "./child-card";

/** A `hass` that answers the dashboard command with the given document. */
function hassWith(document: DashboardDocument): {
  hass: Hass;
  sent: unknown[];
  event: (message: unknown) => void;
} {
  const sent: unknown[] = [];
  let listener: (message: unknown) => void = () => undefined;
  const hass: Hass = {
    states: {},
    language: "de",
    callWS: async <T>(message: Record<string, unknown>): Promise<T> => {
      sent.push(message);
      return document as unknown as T;
    },
    connection: {
      subscribeMessage: async <T>(callback: (message: T) => void) => {
        listener = callback as (message: unknown) => void;
        return () => undefined;
      },
    },
  };
  return { hass, sent, event: (message: unknown) => listener(message) };
}

/** A document of a child with an open task. */
function childDocument(overrides: Partial<DashboardDocument> = {}): DashboardDocument {
  return {
    role: "child",
    child_id: "ada",
    name: "Ada",
    grade: 5,
    school_type: "mittelschule",
    phase: "offered",
    locked: false,
    points: 120,
    level: 3,
    level_into: 20,
    level_needed: 100,
    level_progress: 0.2,
    day_streak: 3,
    badges: [{ id: "first_task", icon: "mdi:rocket-launch" }],
    today: 2,
    goal: 3,
    challenge: {
      id: "c1",
      kind: "math",
      question: "Wie viel ist 7 × 8?",
    },
    ...overrides,
  };
}

/** Build the card, hand it the configuration and the document, and render it. */
async function render(
  doc: DashboardDocument,
  config: Record<string, unknown> = {},
): Promise<{
  card: LernTauschChildCard;
  markup: string;
  sent: unknown[];
  event: (message: unknown) => void;
}> {
  const card = document_create();
  // A Lit element renders when it is connected -- an element that nobody
  // appended would never draw a single pixel.
  document.body.appendChild(card);
  card.setConfig(config);
  const { hass, sent, event } = hassWith(doc);
  card.hass = hass;
  await card.updateComplete;
  // The document arrives asynchronously (the card reads it from the backend),
  // and the render follows it.
  await new Promise((resolve) => setTimeout(resolve, 0));
  await card.updateComplete;
  return { card, markup: text(card.shadowRoot?.innerHTML || ""), sent, event };
}

/**
 * The text of a rendered card.
 *
 * Lit puts a comment between two text parts (``Level <!--?-->3``), so the
 * markup is cleaned up before a text is looked for in it.
 */
function text(markup: string): string {
  return markup.replace(/<!--.*?-->/g, "");
}

/** A card element of the child (the element is registered by the test). */
function document_create(): LernTauschChildCard {
  const card = document.createElement("lerntausch-child-card") as LernTauschChildCard;
  return card;
}

beforeEach(() => {
  if (!customElements.get("lerntausch-child-card")) {
    customElements.define("lerntausch-child-card", LernTauschChildCard);
  }
});

afterEach(() => {
  document.body.innerHTML = "";
});

describe("the card of the child (AP90)", () => {
  it("shows the child, its level and its points", async () => {
    const { markup } = await render(childDocument());
    expect(markup).toContain("Ada");
    expect(markup).toContain("Level 3");
    expect(markup).toContain("120");
    expect(markup).toContain("🔥 3");
  });

  it("shows the question of the task", async () => {
    const { markup } = await render(childDocument());
    expect(markup).toContain("Wie viel ist 7 × 8?");
    expect(markup).toContain("Antwort senden");
  });

  it("opens the right keyboard for arithmetic and for short answers", async () => {
    const math = await render(childDocument());
    const mathInput = math.card.shadowRoot?.querySelector<HTMLInputElement>("[data-input='answer']");
    expect(mathInput?.getAttribute("inputmode")).toBe("numeric");
    const vocab = await render(
      childDocument({
        challenge: { id: "c2", kind: "vocab", question: "Hund auf Englisch?" },
      }),
    );
    const vocabInput = vocab.card.shadowRoot?.querySelector<HTMLInputElement>("[data-input='answer']");
    expect(vocabInput?.getAttribute("inputmode")).toBe("text");
  });

  it("names the badges for a screen reader", async () => {
    const { card } = await render(childDocument());
    const badge = card.shadowRoot?.querySelector<HTMLElement>(".badge");
    expect(badge?.getAttribute("role")).toBe("img");
    expect(badge?.getAttribute("aria-label")).toBe("first_task");
  });

  it("shows the solution hint and asks for the tip only on request", async () => {
    const { card, markup, sent } = await render(
      childDocument({
        challenge: {
          id: "c1",
          kind: "math",
          question: "Masse der Probe?",
          solution_hint: "12,4 g",
          has_tip: true,
        },
      }),
    );
    expect(markup).toContain("12,4 g");
    expect(markup).toContain("Gib mir einen Tipp");
    const button = card.shadowRoot?.querySelector<HTMLButtonElement>('[data-action="tip"]');
    button?.click();
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(sent).toContainEqual({ type: "lerntausch/get_tip", challenge_id: "c1" });
  });

  it("shows no tip button for a task without a tip", async () => {
    const { markup } = await render(childDocument());
    expect(markup).not.toContain("Gib mir einen Tipp");
  });

  it("shows the options of a multiple choice task as buttons", async () => {
    const { markup } = await render(
      childDocument({
        challenge: {
          id: "c1",
          kind: "mc",
          question: "Welche Farbe hat der Himmel?",
          options: ["blau", "grün"],
        },
      }),
    );
    expect(markup).toContain("blau");
    expect(markup).toContain("grün");
    // The options **are** the answer -- there is no field to type into.
    expect(markup).not.toContain("Antwort senden");
  });

  it("shows that the answer waits for the confirmation", async () => {
    const { markup } = await render(
      childDocument({ phase: "awaiting_approval", challenge: undefined }),
    );
    expect(markup).toContain("Deine Antwort wartet auf die Freigabe.");
    expect(markup).not.toContain("Keine offene Aufgabe.");
  });

  it("shows the lockout", async () => {
    const { markup } = await render(
      childDocument({
        phase: "locked_out",
        challenge: undefined,
        locked: true,
        locked_until: "2026-12-15T18:00:00+01:00",
      }),
    );
    expect(markup).toContain("Gesperrt bis");
  });

  it("shows the expired task", async () => {
    const { markup } = await render(
      childDocument({ phase: "expired", challenge: undefined, expired: true }),
    );
    expect(markup).toContain("Die Aufgabe ist abgelaufen.");
  });

  it("shows the subject grades and glows when a grade improved (v0.20.0)", async () => {
    const { markup } = await render(
      childDocument({
        subjects: {
          math: { grade: 2.5, last_grade: 2, previous_grade: 3, improved: true, run_id: "r1" },
          german: { grade: 1.8, last_grade: 2, previous_grade: 2, improved: false, run_id: "r2" },
        },
      }),
    );
    expect(markup).toContain("Noten");
    expect(markup).toContain("Mathematik");
    expect(markup).toContain("2.50");
    expect(markup).toContain("Besser geworden!");
    // Only the improved subject glows.
    expect(markup.match(/grade improved/g)?.length).toBe(1);
  });

  it("says that there is no grade yet (v0.20.0)", async () => {
    const { markup } = await render(childDocument());
    expect(markup).toContain("Noch keine abgeschlossene Übung");
  });

  it("shows that everything is done", async () => {
    const { markup } = await render(
      childDocument({ phase: "idle", challenge: undefined }),
    );
    expect(markup).toContain("Alles erledigt");
  });

  it("sends the answer of the child", async () => {
    const { card, sent } = await render(childDocument());
    const input = card.shadowRoot?.querySelector<HTMLInputElement>("[data-input]");
    expect(input).toBeTruthy();
    if (input) {
      input.value = "56";
      input.dispatchEvent(new Event("input", { bubbles: true }));
    }
    const form = card.shadowRoot?.querySelector("form");
    form?.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    await new Promise((resolve) => setTimeout(resolve, 0));
    await card.updateComplete;
    const answers = sent.filter(
      (message) => (message as { type?: string })?.type === "lerntausch/submit_answer",
    );
    expect(answers).toHaveLength(1);
    expect((answers[0] as { answer?: unknown }).answer).toBe("56");
  });

  it("waits for the event before it calls the answer right", async () => {
    // The backend answers with an acknowledgement -- the **verdict** comes with
    // the event of the challenge. A card that guessed would tell a child
    // "Richtig!" after a wrong answer.
    const { card, event } = await render(childDocument());
    const input = card.shadowRoot?.querySelector<HTMLInputElement>("[data-input]");
    if (input) {
      input.value = "54";
      input.dispatchEvent(new Event("input", { bubbles: true }));
    }
    card.shadowRoot
      ?.querySelector("form")
      ?.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    await new Promise((resolve) => setTimeout(resolve, 0));
    await card.updateComplete;
    expect(text(card.shadowRoot?.innerHTML || "")).not.toContain("Richtig!");
    event({
      type: "lerntausch/state",
      event: "graded",
      challenge_id: "c1",
      child_id: "ada",
      correct: false,
    });
    await card.updateComplete;
    const markup = text(card.shadowRoot?.innerHTML || "");
    expect(markup).toContain("Leider falsch.");
    // The verdict stands next to the task, above grades and badges.
    expect(markup.indexOf("Leider falsch.")).toBeLessThan(markup.indexOf("Noch keine abgeschlossene Übung"));
  });

  it("reads the document of the dashboard", async () => {
    const { sent } = await render(childDocument());
    const reads = sent.filter(
      (message) => (message as { type?: string })?.type === "lerntausch/get_dashboard",
    );
    expect(reads).toHaveLength(1);
  });
});

describe("the card of the child on a parent account", () => {
  const parent = (children: DashboardDocument[]): DashboardDocument => ({
    role: "parent",
    children,
  });

  it("shows the only child when nothing is chosen", async () => {
    const { markup } = await render(parent([childDocument({ role: undefined })]));
    expect(markup).toContain("Ada");
  });

  it("asks for the child when there are several", async () => {
    const { markup } = await render(
      parent([childDocument({ role: undefined }), childDocument({ role: undefined, child_id: "bo", name: "Bo" })]),
    );
    expect(markup).toContain("Welches Kind soll diese Karte zeigen?");
    expect(markup).not.toContain("Alles erledigt");
  });

  it("names an entity that does not exist instead of saying all done", async () => {
    const { markup } = await render(parent([childDocument({ role: undefined })]), {
      child_entity: "sensor.anna_status",
    });
    expect(markup).toContain("sensor.anna_status: Diese Entität gibt es nicht.");
    expect(markup).not.toContain("Alles erledigt");
  });

  it("offers a list editor and starts with the only child", () => {
    expect(LernTauschChildCard.getConfigElement().tagName.toLowerCase()).toBe(
      "lerntausch-child-card-editor",
    );
    expect(LernTauschChildCard.getStubConfig(undefined)).toEqual({});
  });
});
