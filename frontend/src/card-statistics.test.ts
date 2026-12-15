/**
 * The tests of the learning statistics of the parent card (AP20).
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import type { WireState } from "./card-model";
import { normalizeCardConfig } from "./card-config";
import { stringsFor } from "./card-model";
import { resolveStatistics } from "./card-statistics";
import { renderStatistics } from "./card-statistics-view";
import {
  FakeElement,
  hassWithChild,
  markupOf,
  settle,
} from "./card-test-dom";

(globalThis as unknown as { HTMLElement: unknown }).HTMLElement = FakeElement;

const { LernTauschCardsCard } = await import("./lerntausch-cards");

/** 15 December 2026, 18:00 local time. */
const NOW = new Date(2026, 11, 15, 18, 0, 0);

/** An ISO timestamp ``days`` before ``NOW`` at the given local hour. */
function daysAgo(days: number, hour = 10): string {
  return new Date(2026, 11, 15 - days, hour, 0, 0).toISOString();
}

/** A parent document with two children and a small history. */
function parentDocument(): WireState {
  return {
    children: [
      { child_id: "ada", name: "Ada" },
      { child_id: "ben", name: "Ben" },
    ],
    challenges: [
      { challenge_id: "c1", child_id: "ada" },
      { challenge_id: "c2", child_id: "ada" },
      { challenge_id: "c3", child_id: "ada" },
      { challenge_id: "c4", child_id: "ada" },
      { challenge_id: "c5", child_id: "ada" },
    ],
    results: [
      { challenge_id: "c1", child_id: "ada", correct: true, attempts: 1, resolved_at: daysAgo(0) },
      { challenge_id: "c2", child_id: "ada", correct: false, attempts: 3, resolved_at: daysAgo(0) },
      { challenge_id: "c3", child_id: "ada", correct: true, attempts: 2, resolved_at: daysAgo(6) },
      { challenge_id: "c4", child_id: "ada", correct: true, attempts: 3, resolved_at: daysAgo(7) },
      // A result of a child that is gone is not shown.
      { challenge_id: "cx", child_id: "gone", correct: true, attempts: 1, resolved_at: daysAgo(0) },
    ],
    pending_approvals: [],
  };
}

describe("resolveStatistics (AP20)", () => {
  it("counts today, the last seven days and the whole window per child", () => {
    const view = resolveStatistics(parentDocument(), NOW);
    expect(view.present).toBe(true);
    expect(view.children.map((row) => row.childId)).toEqual(["ada", "ben"]);
    const ada = view.children[0];
    expect(ada.today).toEqual({ solved: 2, correct: 1 });
    // Six days ago is inside the seven days, seven days ago is not.
    expect(ada.week).toEqual({ solved: 3, correct: 2 });
    expect(ada.total).toEqual({ solved: 4, correct: 3 });
    expect(ada.rate).toBe(75);
    // The attempts of the correct answers only: (1 + 2 + 3) / 3.
    expect(ada.attempts).toBe(2);
    // c5 has no result yet.
    expect(ada.open).toBe(1);
  });

  it("leaves rate and attempts empty for a child without results", () => {
    const ben = resolveStatistics(parentDocument(), NOW).children[1];
    expect(ben.total).toEqual({ solved: 0, correct: 0 });
    expect(ben.rate).toBeUndefined();
    expect(ben.attempts).toBeUndefined();
    expect(ben.open).toBe(0);
  });

  it("finds no statistics in the document of a child", () => {
    const view = resolveStatistics(
      { viewer: "ada", status: { child_name: "Ada" }, open_challenges: [] },
      NOW,
    );
    expect(view).toEqual({ present: false, children: [] });
    expect(resolveStatistics(undefined, NOW).present).toBe(false);
  });

  it("ignores a result without a readable moment for today and the week", () => {
    const state = parentDocument();
    state.results = [{ challenge_id: "c1", child_id: "ada", correct: true, resolved_at: "kaputt" }];
    const ada = resolveStatistics(state, NOW).children[0];
    expect(ada.today.solved).toBe(0);
    expect(ada.week.solved).toBe(0);
    expect(ada.total.solved).toBe(1);
  });
});

describe("renderStatistics (AP20)", () => {
  it("renders a table with one row per child", () => {
    const markup = renderStatistics(
      resolveStatistics(parentDocument(), NOW),
      stringsFor("de"),
      "de",
    );
    expect(markup).toContain("Statistik");
    expect(markup).toContain('<th scope="row">Ada</th>');
    expect(markup).toContain("<td>1/2</td>");
    expect(markup).toContain("<td>75 %</td>");
    expect(markup).toContain('<th scope="row">Ben</th>');
  });

  it("says so when no child has a result yet", () => {
    const state = parentDocument();
    state.results = [];
    state.challenges = [];
    const markup = renderStatistics(resolveStatistics(state, NOW), stringsFor("en"));
    expect(markup).toContain("No results yet.");
    expect(markup).not.toContain("<table>");
  });

  it("renders nothing without a history", () => {
    expect(renderStatistics({ present: false, children: [] }, stringsFor("en"))).toBe("");
    expect(renderStatistics(undefined, stringsFor("en"))).toBe("");
  });

  it("escapes the name of a child", () => {
    const state = parentDocument();
    state.children = [{ child_id: "ada", name: "<b>Ada</b>" }];
    const markup = renderStatistics(resolveStatistics(state, NOW), stringsFor("en"));
    expect(markup).not.toContain("<b>Ada</b>");
    expect(markup).toContain("&lt;b&gt;Ada&lt;/b&gt;");
  });
});

describe("the statistics switch of the card (AP20)", () => {
  it("is off by default and refuses a value that is not a boolean", () => {
    expect(normalizeCardConfig({}).show_statistics).toBe(false);
    expect(normalizeCardConfig({ show_statistics: true }).show_statistics).toBe(true);
    expect(() => normalizeCardConfig({ show_statistics: "ja" })).toThrow(/show_statistics/);
  });

  async function cardMarkup(config: Record<string, unknown>, state: WireState): Promise<string> {
    const card = new LernTauschCardsCard();
    card.setConfig(config);
    const hass = hassWithChild();
    hass.callWS = async <T>(_message: Record<string, unknown>): Promise<T> =>
      state as unknown as T;
    card.hass = hass;
    await settle();
    return markupOf(card);
  }

  it("shows the statistics of a parent document when switched on", async () => {
    const markup = await cardMarkup(
      { child_entity: "sensor.anna_status", show_statistics: true },
      parentDocument(),
    );
    expect(markup).toContain("Statistics");
    expect(markup).toContain('<th scope="row">Ada</th>');
  });

  it("shows no statistics when the switch is off", async () => {
    const markup = await cardMarkup({ child_entity: "sensor.anna_status" }, parentDocument());
    expect(markup).not.toContain("Statistics");
  });

  it("shows no statistics in the document of a child", async () => {
    const markup = await cardMarkup(
      { child_entity: "sensor.anna_status", show_statistics: true },
      { viewer: "ada", status: { child_name: "Ada" }, open_challenges: [] },
    );
    expect(markup).not.toContain("Statistics");
  });
});
