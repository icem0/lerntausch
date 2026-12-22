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
  CMD_RESET_EXERCISE_RUN,
  CMD_SAVE_EXERCISE,
  ExerciseEditor,
  emptyExercises,
  formOfSet,
  formOfTasks,
} from "./panel-exercises";
import { pickMatches, renderPickHead, renderPickList, renderPickSummary } from "./panel-exercise-pick";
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

  it("lists what matches the filters, and ticks single tasks (v1.3.0)", () => {
    const filter = { ...exerciseForm(), filterSubject: "math", count: "1" };
    const all = renderExercisePage(view({ form: filter, busy: false }));
    expect(all).toContain("1 Treffer");
    expect(all).toContain("Eins?");
    expect(all).not.toContain("Zwei?");
    expect(all).not.toContain('data-exercise="task"');
    expect(all).toContain("1 Aufgaben passen, 1 pro Runde.");
    const ticks = { ...filter, source: "tasks" as const, taskIds: ["t2"] };
    const one = renderExercisePage(view({ form: ticks, busy: false }));
    expect(one).toContain('data-task="t1"');
    expect(one).toContain("1 davon liegen außerhalb der Treffer oben.");
    expect(renderPickList({ ...ticks, onlyChosen: true }, view())).toContain("Zwei?");
  });

  it("matches like the backend: any topic, any set, no calculation made at runtime", () => {
    const tasks = resolvePanel({
      tasks: [
        { task_id: "a", question: "A", tags: ["bruch"], sets: ["s1"], grade: 5 },
        { task_id: "b", question: "B", tags: ["tiere"], sets: ["s2"], grade: 6 },
        { task_id: "math:g3:7-3", question: "7 - 3 = ?", subject: "math" },
      ],
    }).tasks;
    const found = (patch: object) => pickMatches(tasks, { ...exerciseForm(), ...patch }).map((task) => task.id);
    expect(found({})).toEqual(["a", "b"]);
    expect(found({ filterTags: ["bruch", "tiere"] })).toEqual(["a", "b"]);
    expect(found({ filterSetIds: ["s2"] })).toEqual(["b"]);
    expect(found({ filterGrade: "5" })).toEqual(["a"]);
    // The search is not stored, so it narrows the ticks only.
    expect(found({ search: "tiere" })).toEqual(["a", "b"]);
    expect(found({ search: "tiere", source: "tasks" })).toEqual(["b"]);
  });

  it("renders only the picker while tasks are ticked and searched", () => {
    const parts: string[] = [];
    let renders = 0;
    const editor = new ExerciseEditor(() => (renders += 1), () => undefined, (part) => parts.push(part));
    const ctx = { strings: DE, resolution: resolution() };
    editor.action("x-new", element({}), ctx);
    editor.action("x-source", element({ source: "tasks" }), ctx);
    renders = 0;
    editor.input("task", field({ task: "t1" }, "", true), false, ctx);
    editor.input("search", field({}, "zwei"), true, ctx);
    editor.input("all", field({}, "", true), false, ctx);
    expect(parts).toEqual(["sums", "all", "all"]);
    expect(renders).toBe(0);
    expect(editor.state.form?.taskIds).toEqual(["t1", "t2"]);
    expect(renderPickHead(editor.state.form!, view())).toContain("Alle 1 Treffer anhaken");
    editor.input("count", field({}, "5"), true, ctx);
    expect(renderPickSummary(editor.state.form!, view())).toContain("Eine Runde hat dann nur 2 Aufgaben.");
  });

  it("adds and drops topics and sets", () => {
    const editor = new ExerciseEditor(() => undefined, () => undefined);
    const ctx = { strings: DE, resolution: resolution() };
    editor.action("x-new", element({}), ctx);
    editor.input("addSet", field({}, "satz-mathe"), false, ctx);
    editor.input("addTag", field({}, "bruch"), false, ctx);
    expect(editor.state.form).toMatchObject({ filterSetIds: ["satz-mathe"], filterTags: ["bruch"] });
    editor.action("x-drop-set", element({ value: "satz-mathe" }), ctx);
    editor.action("x-drop-tag", element({ value: "bruch" }), ctx);
    expect(editor.state.form).toMatchObject({ filterSetIds: [], filterTags: [] });
  });

  it("starts from ticked tasks or a set and goes on to the assignment", async () => {
    const { hass, messages } = fakeHass({ exercise_id: "uebung-mathe-2" });
    const assigned: string[] = [];
    const editor = new ExerciseEditor(() => undefined, () => undefined, undefined, (id) => assigned.push(id));
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.start(formOfTasks(["t2", "gone"], ctx.resolution));
    expect(editor.state.form).toMatchObject({ source: "tasks", taskIds: ["t2"], count: "1" });
    editor.start(formOfSet("satz-mathe", ctx.resolution));
    expect(editor.state.form).toMatchObject({ name: "Mathe", filterSetIds: ["satz-mathe"], count: "2" });
    expect(renderExercisePage(view(editor.state))).toContain("Speichern und Kind zuteilen");
    editor.action("x-save-assign", element({}), ctx);
    await tick();
    expect(messages[0]).toMatchObject({ source: "filter", filter_set_ids: ["satz-mathe"] });
    expect(assigned).toEqual(["uebung-mathe-2"]);
  });

  it("marks a filter that still follows the ticks on the sets", () => {
    const old = resolvePanel({ exercises: [{ exercise_id: "u", name: "Alt", source: "filter", legacy_sets: true }] });
    const form = exerciseForm(old.exercisePage.items[0]);
    const html = renderExercisePage({ ...view({ form, busy: false }), resolution: old });
    expect(html).toContain("Beachtet noch die Kinder-Häkchen");
    expect(html).toContain("Nach dem Speichern bekommt jedes zugeteilte Kind alle Treffer unten.");
    expect(renderExercisePage(view())).not.toContain("Beachtet noch die Kinder-Häkchen");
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

  it("saves ticked tasks without the filters that found them, and refuses an empty choice", async () => {
    const { hass, messages } = fakeHass();
    const editor = new ExerciseEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("x-new", element({}), ctx);
    editor.input("name", field({}, "Fest"), true);
    editor.action("x-source", element({ source: "tasks" }), ctx);
    editor.input("filterSubject", field({}, "math"), false);
    editor.action("x-save", element({}), ctx);
    expect(editor.state.error).toBe(DE.exNeedTasks);
    editor.input("all", field({}, "", true), false, ctx);
    expect(editor.state.form?.taskIds).toEqual(["t1"]);
    editor.action("x-save", element({}), ctx);
    await tick();
    expect(messages[0]).toMatchObject({ type: CMD_SAVE_EXERCISE, source: "tasks", task_ids: ["t1"], filter_subject: "" });
  });

  it("edits, resets and deletes", async () => {
    const { hass, messages } = fakeHass({ count: 10, children: { anna: 12, ben: 4 } });
    const editor = new ExerciseEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("x-edit", element({ exerciseId: "uebung-mathe" }), ctx);
    expect(editor.state.form).toMatchObject({ id: "uebung-mathe", name: "Mathe-Woche", count: "10" });
    editor.action("x-reset", element({ exerciseId: "uebung-mathe", child: "anna" }), ctx);
    expect(renderExercisePage(view(editor.state))).toContain("Übung für Anna wirklich neu starten?");
    expect(messages).toHaveLength(0);
    editor.action("x-reset-yes", element({ exerciseId: "uebung-mathe", child: "anna" }), ctx);
    await tick();
    expect(editor.state.confirmReset).toBeUndefined();
    editor.action("x-delete", element({ exerciseId: "uebung-mathe" }), ctx);
    expect(renderExercisePage(view(editor.state))).toContain("Übung „Mathe-Woche“ löschen?");
    editor.action("x-delete-yes", element({ exerciseId: "uebung-mathe" }), ctx);
    await tick();
    expect(messages).toEqual([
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
