/**
 * The tests of the exercises page (v0.17.0): the resolution, the markup and the
 * controller with a fake ``hass`` that answers the four commands.
 */

import { describe, expect, it } from "vitest";

import { type PanelHass, resolvePanel } from "./panel-model";
import {
  CMD_DELETE_EXERCISE,
  CMD_PREVIEW_EXERCISE,
  CMD_RESET_EXERCISE_RUN,
  CMD_SAVE_EXERCISE,
  ExerciseEditor,
  emptyExercises,
} from "./panel-exercises";
import { renderExercisePage } from "./panel-exercises-view";
import { panelStringsFor } from "./panel-strings";
import { defaultTaskQuery } from "./panel-tasks";
import { renderPanel, type PanelViewState } from "./panel-view";

const DE = panelStringsFor("de");

function resolution() {
  return resolvePanel({
    children: [
      {
        child_id: "anna",
        name: "Anna",
        runs: [
          { run_id: "r1", exercise_id: "uebung-mathe", name: "Mathe-Woche", status: "open", current: true, count: 10, required: 7, right: 5, wrong: 1 },
        ],
      },
      { child_id: "ben", name: "Ben", runs: [] },
    ],
    tasks: [
      { task_id: "t1", question: "Eins?", subject: "math", lang: "de" },
      { task_id: "t2", question: "Zwei?", subject: "german" },
    ],
    task_sets: [{ set_id: "satz-mathe", name: "Mathe", enabled: true, child_ids: [], task_ids: ["t1", "t2"] }],
    reward_defs: ["Tablet"],
    exercises: [
      {
        exercise_id: "uebung-mathe",
        name: "Mathe-Woche",
        source: "filter",
        filter_subject: "math",
        count: 10,
        required: 7,
        all_children: true,
        reward: "Tablet",
        repeat: "again",
        available: { anna: 12, ben: 4 },
      },
    ],
  });
}

function view(exercises = emptyExercises()): PanelViewState {
  return { strings: DE, resolution: resolution(), loading: false, tab: "exercises", taskQuery: defaultTaskQuery(), exercises };
}

function fakeHass(answer: unknown = {}) {
  const messages: Array<Record<string, unknown>> = [];
  const hass: PanelHass = {
    callWS: async <T>(message: Record<string, unknown>) => {
      messages.push(message);
      return answer as T;
    },
  };
  return { hass, messages };
}

function element(data: Record<string, string>): HTMLElement {
  return { dataset: data } as unknown as HTMLElement;
}

function field(data: Record<string, string>, value = "", checked = false): HTMLInputElement {
  return { dataset: data, value, checked } as unknown as HTMLInputElement;
}

const tick = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("the exercises page", () => {
  it("reads the exercises, the runs and the rewards", () => {
    const page = resolution().exercisePage;
    expect(page.items[0]).toMatchObject({ id: "uebung-mathe", count: 10, required: 7, repeat: "again", reward: "Tablet" });
    expect(page.children[0].runs[0]).toMatchObject({ right: 5, wrong: 1, current: true });
    expect(page.rewards).toEqual(["Tablet"]);
  });

  it("shows where each child stands and warns about too few tasks", () => {
    const html = renderExercisePage(view());
    expect(html).toContain("So funktionieren Übungen");
    expect(html).toContain("Anna: 6 von 10 erledigt, 5 richtig, braucht noch 2");
    expect(html).toContain("Ben: noch nicht begonnen");
    expect(html).toContain("7 von 10 richtig (70 %)");
    expect(html).toContain("Zu wenig Aufgaben für Ben: 4 passen, 10 werden gebraucht.");
    expect(html).toContain('data-action="x-reset"');
  });

  it("has its own tab between tasks and rewards", () => {
    const html = renderPanel(view());
    expect(html.indexOf('data-tab="exercises"')).toBeGreaterThan(html.indexOf('data-tab="tasks"'));
    expect(html.indexOf('data-tab="exercises"')).toBeLessThan(html.indexOf('data-tab="rewards"'));
  });

  it("saves a new filter exercise with a new reward", async () => {
    const { hass, messages } = fakeHass();
    let reloaded = 0;
    const editor = new ExerciseEditor(() => undefined, () => (reloaded += 1));
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("x-new", element({}), ctx);
    expect(renderExercisePage(view(editor.state))).toContain("Name der Übung");
    editor.input("name", field({}, "Deutsch"), true);
    editor.input("filterSubject", field({}, "german"), false);
    editor.input("filterGrade", field({}, "3"), true);
    editor.input("count", field({}, "5"), true);
    editor.input("required", field({}, "4"), true);
    editor.input("allChildren", field({}, "", false), false);
    editor.input("child", field({ child: "ben" }, "", true), false);
    editor.input("newReward", field({}, "Eis"), true);
    editor.input("repeat", field({}, "again"), false);
    editor.input("retryMinutes", field({}, "60"), true);
    editor.action("x-save", element({}), ctx);
    await tick();
    expect(messages[0]).toEqual({
      type: CMD_SAVE_EXERCISE,
      name: "Deutsch",
      enabled: true,
      source: "filter",
      task_ids: [],
      filter_subject: "german",
      filter_grade: 3,
      filter_tags: [],
      filter_set_ids: [],
      filter_lang: "",
      count: 5,
      required: 4,
      all_children: false,
      child_ids: ["ben"],
      reward: "Eis",
      repeat: "again",
      retry_minutes: 60,
      require_approval: false,
    });
    expect(editor.state.message).toContain("Deutsch");
    expect(reloaded).toBe(1);
  });

  it("takes the tasks of a set into a fixed exercise and refuses an empty one", async () => {
    const { hass, messages } = fakeHass();
    const editor = new ExerciseEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("x-new", element({}), ctx);
    editor.input("name", field({}, "Fest"), true);
    editor.input("source", field({}, "tasks"), false);
    editor.action("x-save", element({}), ctx);
    expect(editor.state.error).toBe(DE.exNeedTasks);
    editor.input("set", field({}, "satz-mathe"), false);
    editor.action("x-take-set", element({}), ctx);
    editor.input("task", field({ task: "t2" }, "", false), false);
    expect(editor.state.form?.taskIds).toEqual(["t1"]);
    editor.action("x-save", element({}), ctx);
    await tick();
    expect(messages[0]).toMatchObject({ type: CMD_SAVE_EXERCISE, source: "tasks", task_ids: ["t1"] });
  });

  it("edits, previews, resets and deletes", async () => {
    const { hass, messages } = fakeHass({ count: 10, children: { anna: 12, ben: 4 } });
    const editor = new ExerciseEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("x-edit", element({ exerciseId: "uebung-mathe" }), ctx);
    expect(editor.state.form).toMatchObject({ id: "uebung-mathe", name: "Mathe-Woche", count: "10" });
    editor.action("x-preview", element({}), ctx);
    await tick();
    expect(messages[0]).toMatchObject({ type: CMD_PREVIEW_EXERCISE, filter_subject: "math" });
    expect(messages[0]).not.toHaveProperty("name");
    expect(renderExercisePage(view(editor.state))).toContain("Ben: 4 passende Aufgaben");
    editor.action("x-reset", element({ exerciseId: "uebung-mathe", child: "anna" }), ctx);
    await tick();
    editor.action("x-delete", element({ exerciseId: "uebung-mathe" }), ctx);
    expect(renderExercisePage(view(editor.state))).toContain("Übung „Mathe-Woche“ löschen?");
    editor.action("x-delete-yes", element({ exerciseId: "uebung-mathe" }), ctx);
    await tick();
    expect(messages.slice(1)).toEqual([
      { type: CMD_RESET_EXERCISE_RUN, exercise_id: "uebung-mathe", child_id: "anna" },
      { type: CMD_DELETE_EXERCISE, exercise_id: "uebung-mathe" },
    ]);
  });
});
