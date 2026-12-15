/**
 * The tests of the exercise line and the exercise statistics of the card (v0.17.2).
 */

import { describe, expect, it } from "vitest";

import { exerciseFrom, renderExercise, tallyExercises } from "./card-exercise";
import { EXERCISE_CARD_DE } from "./card-exercise-strings";
import { resolveStatistics } from "./card-statistics";

const RECORD = { exercise: "Mathe-Woche", status: "open", right: 5, required: 7, left: 4, count: 10, reward: "Tablet" };

describe("the exercise line of the card", () => {
  it("shows the progress of an open run", () => {
    const html = renderExercise(exerciseFrom(RECORD), EXERCISE_CARD_DE, "de");
    expect(html).toContain("Mathe-Woche: 5 von 7 richtig, noch 4 Aufgaben");
  });

  it("names the reward of a passed run and the next try of a failed one", () => {
    expect(renderExercise(exerciseFrom({ ...RECORD, status: "passed" }), EXERCISE_CARD_DE)).toContain(
      "Mathe-Woche: Geschafft! Belohnung: Tablet",
    );
    const failed = renderExercise(
      exerciseFrom({ ...RECORD, status: "failed", retry_at: "2026-12-16T15:30:00" }),
      EXERCISE_CARD_DE,
      "de",
    );
    expect(failed).toContain("Nicht geschafft. Neuer Anlauf ab");
    expect(failed).toContain("15:30");
  });

  it("shows nothing without an exercise", () => {
    expect(renderExercise(exerciseFrom(null), EXERCISE_CARD_DE)).toBe("");
    expect(renderExercise(exerciseFrom({ ...RECORD, status: "not_started" }), EXERCISE_CARD_DE)).toBe("");
  });
});

describe("the exercise statistics", () => {
  it("counts the finished runs per exercise by name", () => {
    const rows = tallyExercises(
      [
        { exercise_id: "uebung-mathe", status: "passed" },
        { exercise_id: "uebung-mathe", status: "failed" },
        { exercise_id: "uebung-mathe", status: "expired" },
        { exercise_id: "uebung-mathe", status: "open" },
      ],
      { "uebung-mathe": "Mathe-Woche" },
    );
    expect(rows).toEqual([{ name: "Mathe-Woche", passed: 1, failed: 1, expired: 1 }]);
  });

  it("does not count an expired task without an answer as wrong", () => {
    const view = resolveStatistics(
      {
        children: [{ child_id: "anna", name: "Anna" }],
        results: [
          { challenge_id: "c1", child_id: "anna", correct: true, attempts: 1, resolved_at: "2026-12-15T10:00:00" },
          { challenge_id: "c2", child_id: "anna", correct: false, attempts: 0, resolved_at: "2026-12-15T10:05:00" },
        ],
      },
      new Date("2026-12-15T12:00:00"),
    );
    expect(view.children[0].total).toEqual({ solved: 1, correct: 1 });
  });
});
