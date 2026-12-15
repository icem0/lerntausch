/**
 * The tests of the view model of the child card (AP90).
 *
 * The view model is the part of the card that decides **what** is shown: the
 * state of the rotation, the progress towards the next level, the countdown
 * of an open task and the answer a child gave. It is a pure function of the
 * dashboard document, so it is tested without a browser.
 *
 * The states are the heart of it: the backend knows nine of them, and the
 * card has to say something for **each** of them -- including the two the
 * old card forgot (``awaiting_approval`` and ``denied``, B3).
 */

import { describe, expect, it } from "vitest";

import type { DashboardDocument } from "../ui/base-element";
import { textFor } from "../ui/i18n";
import { answerText, buildChildView, minutesLeft, phaseOf } from "./child-view";

const { phases } = textFor("de");

function document(overrides: Partial<DashboardDocument> = {}): DashboardDocument {
  return {
    role: "child",
    child_id: "ada",
    name: "Ada",
    grade: 5,
    school_type: "mittelschule",
    phase: "idle",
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
    ...overrides,
  };
}

describe("the view model of the child card (AP90)", () => {
  it("reads the score of the child", () => {
    const view = buildChildView(document(), phases);
    expect(view.name).toBe("Ada");
    expect(view.level).toBe(3);
    expect(view.points).toBe(120);
    expect(view.streak).toBe(3);
    expect(view.today).toBe(2);
    expect(view.goal).toBe(3);
    expect(view.badges).toHaveLength(1);
  });

  it("knows every phase of the rotation", () => {
    for (const phase of [
      "idle",
      "offered",
      "answered",
      "unlocked",
      "graded",
      "locked_out",
      "expired",
      "awaiting_approval",
      "denied",
    ]) {
      expect(phaseOf(document({ phase }))).toBe(phase);
      expect(buildChildView(document({ phase }), phases).phaseLabel).toBeTruthy();
    }
  });

  it("knows the two states the old card forgot", () => {
    const waiting = buildChildView(document({ phase: "awaiting_approval" }), phases);
    expect(waiting.awaitingApproval).toBe(true);
    expect(waiting.phaseLabel).toBe("Wartet auf Freigabe");
    const refused = buildChildView(document({ phase: "denied" }), phases);
    expect(refused.denied).toBe(true);
    expect(refused.phaseLabel).toBe("Abgelehnt");
  });

  it("counts the minutes of an open task", () => {
    const now = new Date("2026-12-15T16:00:00+01:00");
    expect(minutesLeft("2026-12-15T16:30:00+01:00", now)).toBe(30);
    expect(minutesLeft("2026-12-15T15:59:00+01:00", now)).toBe(0);
    expect(minutesLeft(undefined, now)).toBeUndefined();
    expect(minutesLeft("not a date", now)).toBeUndefined();
  });

  it("shows the countdown of the task", () => {
    const now = new Date("2026-12-15T16:00:00+01:00");
    const view = buildChildView(
      document({ due_at: "2026-12-15T16:30:00+01:00" }),
      phases,
      "de",
      now,
    );
    expect(view.remainingMinutes).toBe(30);
  });

  it("keeps the progress between 0 and 1", () => {
    expect(
      buildChildView(document({ level_progress: 2 }), phases, "de").levelProgress,
    ).toBe(1);
    expect(
      buildChildView(document({ level_progress: -1 }), phases, "de").levelProgress,
    ).toBe(0);
  });

  it("names the school type in the language of the card", () => {
    expect(buildChildView(document(), phases, "de").schoolType).toBe("Mittelschule");
    expect(buildChildView(document(), phases, "en").schoolType).toBe("Secondary school");
  });

  it("reads the answer of a multiple choice task", () => {
    expect(answerText(1, ["blue", "green"])).toBe("green");
    expect(answerText([0], ["blue", "green"])).toBe("blue");
    expect(answerText(42, ["blue"])).toBe("42");
    expect(answerText("richtig", undefined)).toBe("richtig");
    expect(answerText(undefined, undefined)).toBe("");
  });

  it("shows nothing for a document without a child", () => {
    const view = buildChildView(undefined, phases, "de");
    expect(view.name).toBe("");
    expect(view.phase).toBe("idle");
    expect(view.challenge).toBeUndefined();
  });
});
