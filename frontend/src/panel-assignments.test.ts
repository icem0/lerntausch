/**
 * The tests of the assignments page (v0.20.0): the resolution, the markup and
 * the controller with a fake ``hass`` that answers the two commands.
 *
 * An assignment says **who** gets which exercise, **when**, **what for** and
 * **which grade passes** -- the four things the exercise of v0.17.0 carried
 * and does not carry any more.
 */

import { describe, expect, it } from "vitest";

import { type PanelHass, resolvePanel } from "./panel-model";
import {
  AssignmentEditor,
  CMD_DELETE_ASSIGNMENT,
  CMD_SAVE_ASSIGNMENT,
  assignmentFields,
  assignmentForm,
  emptyAssignments,
} from "./panel-assignments";
import { renderAssignmentPage } from "./panel-assignments-view";
import { panelStringsFor } from "./panel-strings";
import { defaultTaskQuery } from "./panel-tasks";
import { renderPanel, type PanelViewState } from "./panel-view";

const DE = panelStringsFor("de");

function resolution() {
  return resolvePanel({
    children: [
      { child_id: "anna", name: "Anna", subject_grades: { math: 2.5 } },
      { child_id: "ben", name: "Ben" },
    ],
    tasks: [{ task_id: "t1", question: "Eins?" }],
    reward_defs: ["Tablet"],
    exercises: [{ exercise_id: "uebung-mathe", name: "Mathe-Woche", count: 10 }],
    assignments: [
      {
        assignment_id: "zuteilung-anna-uebung-mathe",
        exercise_id: "uebung-mathe",
        child_id: "anna",
        reward: "Tablet",
        pass_grade: 3,
        start_date: "2026-12-01",
        end_date: "2026-12-24",
        enabled: true,
      },
    ],
  });
}

function view(assignments = emptyAssignments()): PanelViewState {
  return {
    strings: DE,
    resolution: resolution(),
    loading: false,
    language: "de",
    tab: "assignments",
    taskQuery: defaultTaskQuery(),
    assignments,
  };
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

describe("the assignments page", () => {
  it("reads the assignments, the exercises, the children and the grades", () => {
    const page = resolution().assignmentPage;
    expect(page.items[0]).toMatchObject({
      id: "zuteilung-anna-uebung-mathe",
      exerciseId: "uebung-mathe",
      childId: "anna",
      reward: "Tablet",
      passGrade: 3,
    });
    expect(page.exercises[0].name).toBe("Mathe-Woche");
    expect(page.children.map((one) => one.name)).toEqual(["Anna", "Ben"]);
    expect(page.grades.anna).toEqual([{ subject: "math", grade: 2.5 }]);
  });

  it("shows the assignment with its child, its grade and its period", () => {
    const html = renderAssignmentPage(view());
    expect(html).toContain("So funktionieren Zuteilungen");
    expect(html).toContain("Mathe-Woche");
    expect(html).toContain("Anna");
    expect(html).toContain("Belohnung: Tablet");
    expect(html).toContain("ab 2026-12-01, bis 2026-12-24");
    expect(html).toContain("Noten");
    expect(html).toContain("Mathematik: 2.50");
    expect(html).toContain("Noch keine abgeschlossene Übung");
  });

  it("has its own tab between the exercises and the rewards", () => {
    const html = renderPanel(view());
    expect(html.indexOf('data-tab="exercises"')).toBeLessThan(html.indexOf('data-tab="assignments"'));
    expect(html.indexOf('data-tab="assignments"')).toBeLessThan(html.indexOf('data-tab="rewards"'));
  });

  it("saves an assignment with a new reward", async () => {
    const { hass, messages } = fakeHass();
    let reloaded = 0;
    const editor = new AssignmentEditor(() => undefined, () => (reloaded += 1));
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("z-new", element({}), ctx);
    expect(renderAssignmentPage(view(editor.state))).toContain("Bestanden ab Note");
    editor.input("exerciseId", field({}, "uebung-mathe"), false);
    editor.input("childId", field({}, "anna"), false);
    editor.input("newReward", field({}, "Eis"), true);
    editor.input("passGrade", field({}, "2"), true);
    editor.input("startDate", field({}, "2026-12-01"), false);
    editor.action("z-save", element({}), ctx);
    await tick();
    expect(messages[0]).toEqual({
      type: CMD_SAVE_ASSIGNMENT,
      exercise_id: "uebung-mathe",
      child_id: "anna",
      reward: "Eis",
      pass_grade: 2,
      start_date: "2026-12-01",
      end_date: "",
      enabled: true,
    });
    expect(editor.state.message).toContain("Mathe-Woche");
    expect(reloaded).toBe(1);
  });

  it("starts a new assignment at grade 3 and saves a changed grade", async () => {
    const { hass, messages } = fakeHass();
    const editor = new AssignmentEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("z-new", element({}), ctx);
    expect(editor.state.form?.passGrade).toBe("3");
    editor.action("z-cancel", element({}), ctx);
    editor.action("z-edit", element({ assignmentId: "zuteilung-anna-uebung-mathe" }), ctx);
    // A select emits "change", so typing is false and the form must still update.
    editor.input("passGrade", field({}, "5"), false);
    expect(editor.state.form?.passGrade).toBe("5");
    editor.action("z-save", element({}), ctx);
    await tick();
    expect(messages[0]?.type).toBe(CMD_SAVE_ASSIGNMENT);
    expect(messages[0]?.assignment_id).toBe("zuteilung-anna-uebung-mathe");
    expect(messages[0]?.pass_grade).toBe(5);
  });

  it("refuses an incomplete assignment before it calls anything", () => {
    const { hass, messages } = fakeHass();
    const editor = new AssignmentEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("z-new", element({}), ctx);
    editor.action("z-save", element({}), ctx);
    expect(messages).toEqual([]);
    expect(editor.state.error).toBe(DE.asNeedExercise);
    editor.input("exerciseId", field({}, "uebung-mathe"), false);
    editor.action("z-save", element({}), ctx);
    expect(editor.state.error).toBe(DE.asNeedChild);
  });

  it("edits and deletes after the question", async () => {
    const { hass, messages } = fakeHass();
    const editor = new AssignmentEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.action("z-edit", element({ assignmentId: "zuteilung-anna-uebung-mathe" }), ctx);
    expect(editor.state.form).toMatchObject({
      id: "zuteilung-anna-uebung-mathe",
      exerciseId: "uebung-mathe",
      childId: "anna",
      passGrade: "3",
    });
    editor.action("z-delete", element({ assignmentId: "zuteilung-anna-uebung-mathe" }), ctx);
    expect(renderAssignmentPage(view(editor.state))).toContain("Zuteilung „Mathe-Woche“ löschen?");
    editor.action("z-delete-yes", element({ assignmentId: "zuteilung-anna-uebung-mathe" }), ctx);
    await tick();
    expect(messages).toEqual([
      { type: CMD_DELETE_ASSIGNMENT, assignment_id: "zuteilung-anna-uebung-mathe" },
    ]);
  });

  it("keeps the numbers of the form as the command takes them", () => {
    const form = { ...assignmentForm(), passGrade: "3" };
    expect(assignmentFields(form).pass_grade).toBe(3);
    expect(assignmentFields({ ...form, passGrade: "" }).pass_grade).toBe(0);
  });
});
