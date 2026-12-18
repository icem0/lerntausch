/**
 * The tests of the exercises page (v0.17.0, v0.20.0): the resolution, the
 * markup and the controller with a fake ``hass`` that answers the four
 * commands.
 *
 * Since v0.20.0 the exercise is only the task definition: *who* gets it,
 * *when*, *what for* and *which grade passes* live on the assignment
 * (``panel-assignments.test.ts``).
 */

import { describe, expect, it } from "vitest";

import { errorMessage } from "./card-model";
import { type PanelHass, resolvePanel } from "./panel-model";
import {
  exerciseForm,
  exerciseFields,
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
          { run_id: "r2", exercise_id: "uebung-mathe", name: "Mathe-Woche", status: "open", current: true, count: 10, right: 5, wrong: 1 },
          { run_id: "r1", exercise_id: "uebung-mathe", name: "Mathe-Woche", status: "expired", count: 10, grade: 4, right: 3, wrong: 0, started_at: "2026-12-07T09:00:00+01:00", finished_at: "2026-12-14T00:00:00+01:00" },
        ],
      },
      { child_id: "ben", name: "Ben", runs: [] },
    ],
    tasks: [
      { task_id: "t1", question: "Eins?", subject: "math", lang: "de" },
      { task_id: "t2", question: "Zwei?", subject: "german" },
    ],
    task_sets: [{ set_id: "satz-mathe", name: "Mathe", enabled: true, child_ids: [], task_ids: ["t1", "t2"] }],
    assignments: [
      { assignment_id: "zuteilung-anna-uebung-mathe", exercise_id: "uebung-mathe", child_id: "anna", reward: "Tablet", pass_grade: 3 },
      { assignment_id: "zuteilung-ben-uebung-mathe", exercise_id: "uebung-mathe", child_id: "ben", pass_grade: 4 },
    ],
    exercises: [
      {
        exercise_id: "uebung-mathe",
        name: "Mathe-Woche",
        source: "filter",
        filter_subject: "math",
        count: 10,
        repeat: "weekly",
        period_weekday: 0,
        period_time: "00:00",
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
  it("reads the exercises and their runs", () => {
    const page = resolution().exercisePage;
    expect(page.items[0]).toMatchObject({ id: "uebung-mathe", count: 10, repeat: "weekly" });
    expect(page.children[0].runs[0]).toMatchObject({ right: 5, wrong: 1, current: true });
    expect(page.children[0].runs[1].grade).toBe(4);
  });

  it("shows where each child stands and warns about too few tasks", () => {
    const html = renderExercisePage(view());
    expect(html).toContain("So funktionieren Übungen");
    expect(html).toContain("Anna: 6 von 10 erledigt, 5 richtig");
    expect(html).toContain("Ben: noch nicht begonnen");
    expect(html).toContain("Zu wenig Aufgaben für Ben: 4 passen, 10 werden gebraucht.");
    expect(html).toContain('data-action="x-reset"');
    expect(html).toContain("wöchentlich ab Montag 00:00");
    expect(html).toContain("Verlauf");
    expect(html).toContain("Anna: verfallen (Note 4)");
  });

  it("offers the tasks of a fixed exercise as ticks that wrap (AP102)", () => {
    const html = renderExercisePage(view({ form: { ...exerciseForm(), source: "tasks", taskIds: ["t1"] }, busy: false }));
    const pick = /<div class="task-pick">([\s\S]*?)<\/div>/.exec(html);
    const box = pick === null ? "" : pick[1];
    expect(box).toContain('data-exercise="task"');
    expect(box).not.toContain("<br>");
  });

  it("asks for the day and time of a recurring exercise", async () => {
    const { hass, messages } = fakeHass();
    const editor = new ExerciseEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("x-new", element({}), ctx);
    expect(renderExercisePage(view(editor.state))).not.toContain("Neue Woche beginnt am");
    editor.input("name", field({}, "Woche"), true);
    editor.input("repeat", field({}, "monthly"), false);
    expect(renderExercisePage(view(editor.state))).toContain("Neuer Monat beginnt am Tag");
    editor.input("periodDay", field({}, "15"), true);
    editor.input("periodTime", field({}, "18:30"), true);
    editor.action("x-save", element({}), ctx);
    await tick();
    expect(messages[0]).toMatchObject({ repeat: "monthly", period_day: 15, period_time: "18:30" });
  });

  it("has its own tab between tasks and rewards", () => {
    const html = renderPanel(view());
    expect(html.indexOf('data-tab="exercises"')).toBeGreaterThan(html.indexOf('data-tab="tasks"'));
    expect(html.indexOf('data-tab="exercises"')).toBeLessThan(html.indexOf('data-tab="assignments"'));
  });

  it("saves a new filter exercise", async () => {
    const { hass, messages } = fakeHass();
    let reloaded = 0;
    const editor = new ExerciseEditor(() => undefined, () => (reloaded += 1));
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("x-new", element({}), ctx);
    expect(renderExercisePage(view(editor.state))).toContain("Name der Übung");
    editor.input("name", field({}, "Deutsch"), true);
    editor.input("filterSubject", field({}, "german"), false);
    editor.input("filterGrade", field({}, "3"), false);
    editor.input("count", field({}, "5"), true);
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
      filter_school_type: "",
      filter_tags: [],
      filter_set_ids: [],
      filter_lang: "",
      count: 5,
      repeat: "again",
      retry_minutes: 60,
      require_approval: false,
      period_weekday: 0,
      period_day: 1,
      period_time: "00:00",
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
    expect(renderExercisePage(view(editor.state))).toContain("Übung für Anna wirklich neu starten?");
    expect(messages).toHaveLength(1);
    editor.action("x-reset-yes", element({ exerciseId: "uebung-mathe", child: "anna" }), ctx);
    await tick();
    expect(editor.state.confirmReset).toBeUndefined();
    editor.action("x-delete", element({ exerciseId: "uebung-mathe" }), ctx);
    expect(renderExercisePage(view(editor.state))).toContain("Übung „Mathe-Woche“ löschen?");
    editor.action("x-delete-yes", element({ exerciseId: "uebung-mathe" }), ctx);
    await tick();
    expect(messages.slice(1)).toEqual([
      { type: CMD_RESET_EXERCISE_RUN, exercise_id: "uebung-mathe", child_id: "anna" },
      { type: CMD_DELETE_EXERCISE, exercise_id: "uebung-mathe" },
    ]);
  });

  it("shows what went wrong when the save is refused", async () => {
    const hass: PanelHass = {
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        // Home Assistant refuses a command with an **object**, not with an Error
        throw { code: "home_assistant_error", message: "no LernTausch entry is set up" };
      },
    };
    const editor = new ExerciseEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("x-new", element({}), ctx);
    editor.input("name", field({}, "Deutsch"), true);
    editor.action("x-save", element({}), ctx);
    await tick();
    expect(editor.state.error).toBe("no LernTausch entry is set up");
    expect(editor.state.error).not.toBe("[object Object]");
    expect(renderExercisePage(view(editor.state))).toContain("no LernTausch entry is set up");
  });

  it("turns the refusal of the websocket into words", () => {
    expect(errorMessage({ code: "home_assistant_error", message: "no entry" })).toBe("no entry");
    expect(errorMessage({ code: "unknown_error" })).toBe("unknown_error");
    expect(errorMessage(new Error("boom"))).toBe("boom");
    expect(errorMessage("boom")).toBe("boom");
  });
});

describe("the tasks of a filter exercise", () => {
  it("are not sent: switching to the filter leaves no hidden task list", () => {
    const form = { ...exerciseForm(), name: "Brüche", source: "tasks" as const, taskIds: ["ki-math-1-n01"] };
    expect(exerciseFields(form).task_ids).toEqual(["ki-math-1-n01"]);
    expect(exerciseFields({ ...form, source: "filter" }).task_ids).toEqual([]);
  });
});
