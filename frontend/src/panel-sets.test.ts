/**
 * The tests of the task management of the task page: task sets, selection, deleting.
 *
 * The resolution, the query and the markup are pure; the controller is driven
 * with a fake ``hass`` that answers the three commands.
 */

import { describe, expect, it } from "vitest";

import {
  CMD_DELETE_TASKS,
  CMD_DELETE_TASK_SET,
  CMD_SAVE_CHILD_PLAN,
  CMD_SAVE_TASK_SET,
  TaskManager,
  manageContext,
} from "./panel-manage";
import { type PanelHass, resolvePanel } from "./panel-model";
import { renderSelectionBar, renderSetsBlock } from "./panel-sets";
import { panelStringsFor } from "./panel-strings";
import { NONE, defaultTaskQuery, queryTasks } from "./panel-tasks";
import { renderTaskPage } from "./panel-tasks-view";

const DE = panelStringsFor("de");

function resolution() {
  return resolvePanel({
    children: [
      {
        child_id: "anna",
        name: "Anna",
        grade: 3,
        task_ids: ["t1"],
        set_task_ids: ["t1", "t3"],
        exceptions: ["t2"],
      },
      { child_id: "ben", name: "Ben", grade: 5, task_ids: [], set_task_ids: [], generate_math: false },
    ],
    tasks: [
      { task_id: "t1", kind: "mc", question: "Eins?", sets: ["mathe"] },
      { task_id: "t2", kind: "mc", question: "Zwei?", sets: [] },
      { task_id: "t3", kind: "mc", question: "Drei?", sets: ["mathe", "alt"] },
    ],
    rules: [{ rule_id: "r", privilege: "tv", task_ids: ["t1"] }],
    task_sets: [
      { set_id: "mathe", name: "Mathe 3", enabled: true, child_ids: ["anna"], task_ids: ["t1", "t3"] },
      { set_id: "alt", name: "Alt", enabled: false, all_children: true, match_grade: false, task_ids: ["t3"] },
    ],
  });
}

function fakeHass(answer: (message: Record<string, unknown>) => unknown = () => ({})) {
  const messages: Array<Record<string, unknown>> = [];
  const hass: PanelHass = {
    callWS: async <T>(message: Record<string, unknown>) => {
      messages.push(message);
      return answer(message) as T;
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

function manager() {
  const renders: string[] = [];
  let changed = 0;
  const exported: string[] = [];
  const instance = new TaskManager(
    (part) => renders.push(part),
    () => (changed += 1),
    (setId) => exported.push(setId),
  );
  return { instance, renders, exported, changed: () => changed };
}

function context(hass?: PanelHass) {
  return manageContext({ strings: DE, resolution: resolution(), taskQuery: defaultTaskQuery() }, hass, "eid");
}

describe("the task sets of the panel", () => {
  it("resolves the sets, the membership and who gets what", () => {
    const view = resolution();
    expect(view.taskSets.map((set) => [set.id, set.enabled, set.allChildren, set.matchGrade, set.childIds])).toEqual([
      ["mathe", true, false, true, ["anna"]],
      ["alt", false, true, false, []],
    ]);
    expect(view.tasks.map((task) => task.sets)).toEqual([["mathe"], [], ["mathe", "alt"]]);
    expect(view.children[0].taskIds).toEqual(["t1"]);
    expect(view.children[0].exceptions).toEqual(["t2"]);
    expect([view.children[0].generateMath, view.children[1].generateMath]).toEqual([true, false]);
  });

  it("filters by set, by no set and by the child the tasks reach", () => {
    const tasks = resolution().tasks;
    const ids = (query: object, offered?: Set<string>) =>
      queryTasks(tasks, { ...defaultTaskQuery(), group: "none", ...query }, offered).matchedIds.sort();
    expect(ids({ set: "mathe" })).toEqual(["t1", "t3"]);
    expect(ids({ set: NONE })).toEqual(["t2"]);
    expect(ids({ child: "anna" }, new Set(["t1", "t2"]))).toEqual(["t1", "t2"]);
    expect(queryTasks(tasks, { ...defaultTaskQuery(), set: "alt" }).filtered).toBe(true);
  });

  it("shows the table of sets and children, the orphans and what each child practises", () => {
    const html = renderSetsBlock({ strings: DE, resolution: resolution() });
    expect(html).toContain("Mathe 3");
    expect(html).toContain("Alle (auch neue Kinder)");
    expect(html).toContain("inaktiv");
    expect(html).toContain('data-manage="set-enabled"');
    expect(html).toContain('data-manage="set-match"');
    expect(html.match(/data-manage="set-child"/g)).toHaveLength(4);
    expect(html).toContain("1 Aufgaben sind in keinem Satz");
    expect(html).toContain("übt: Mathe 3");
    expect(html).toContain("2 Aufgaben, davon 1 passend zur Klasse");
    expect(html).toContain("kein Satz angehakt");
    expect(html).toContain('data-action="m-show-again"');
    expect(html.match(/data-manage="child-math"/g)).toHaveLength(2);
    expect(html).toContain('data-manage="target"');
  });

  it("shows a set as a folder once an exercise exists (v1.3.0)", () => {
    const document = { ...resolution(), exercisePage: resolvePanel({ exercises: [{ exercise_id: "u", name: "U" }] }).exercisePage };
    const html = renderSetsBlock({ strings: DE, resolution: document });
    expect(html).toContain("Ein Satz ist ein Ordner");
    expect(html).not.toContain('data-manage="set-child"');
    expect(html).not.toContain('data-manage="set-enabled"');
    expect(html).toContain('data-action="m-set-exercise"');
    expect(html).toContain("Ausgeblendet (1)");
  });

  it("ticks a child for a set, switches the class match and all children", async () => {
    const { instance } = manager();
    const { hass, messages } = fakeHass();
    instance.input("set-child", field({ set: "mathe", child: "ben" }, "", true), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    instance.input("set-child", field({ set: "mathe", child: "anna" }, "", false), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    instance.input("set-match", field({ set: "mathe" }, "", false), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    instance.input("set-all", field({ set: "mathe" }, "", true), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[0]).toMatchObject({ set_id: "mathe", child_ids: ["anna", "ben"] });
    expect(messages[1]).toMatchObject({ set_id: "mathe", child_ids: [] });
    expect(messages[2]).toMatchObject({ set_id: "mathe", match_grade: false });
    expect(messages[3]).toMatchObject({ set_id: "mathe", all_children: true });
  });

  it("hides ticked tasks for a child, shows one again and switches its calculations", async () => {
    const { instance } = manager();
    const { hass, messages } = fakeHass();
    instance.input("select", field({ task: "t1" }, "", true), context(hass));
    instance.input("bulk-child", field({}, "anna"), context(hass));
    const bar = renderSelectionBar(
      { strings: DE, resolution: resolution(), manage: instance.state },
      queryTasks(resolution().tasks, defaultTaskQuery()),
    );
    expect(bar).toContain('data-action="m-hide"');
    instance.action("m-hide", element({}), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[0]).toEqual({
      type: CMD_SAVE_CHILD_PLAN,
      child_id: "anna",
      hide_task_ids: ["t1"],
      config_entry_id: "eid",
    });
    expect(instance.state.message).toContain("1 Aufgaben für Anna ausgeblendet");
    expect(instance.state.selected).toEqual([]);
    instance.action("m-show-again", element({ child: "anna", task: "t2" }), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[1]).toMatchObject({ child_id: "anna", show_task_ids: ["t2"] });
    instance.input("child-math", field({ child: "ben" }, "", true), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[2]).toMatchObject({ child_id: "ben", generate_math: true });
  });

  it("puts a checkbox, the sets and a delete button into every row", () => {
    const html = renderTaskPage({ strings: DE, resolution: resolution(), loading: false, taskQuery: defaultTaskQuery() });
    expect(html.match(/data-manage="select"/g)).toHaveLength(3);
    expect(html).toContain('data-manage="select-page"');
    expect(html.match(/data-action="m-delete" data-task=/g)).toHaveLength(3);
    expect(html).toContain('data-filter="set"');
    expect(html).toContain('data-filter="child"');
  });
});

describe("the selection and the question before deleting", () => {
  it("ticks a page, every match, and asks before it deletes", async () => {
    const { instance, changed } = manager();
    const { hass, messages } = fakeHass(() => ({ deleted: ["t1", "t3"], rules_removed: ["tv"] }));
    instance.input("select", field({ task: "t1" }, "", true), context(hass));
    instance.input("select", field({ task: "t1" }, "", true), context(hass), "input");
    expect(instance.state.selected).toEqual(["t1"]);
    instance.action("m-select-matches", element({}), context(hass));
    expect(instance.state.selected.sort()).toEqual(["t1", "t2", "t3"]);
    instance.input("select", field({ task: "t2" }, "", false), context(hass));
    instance.action("m-delete", element({}), context(hass));
    expect(messages).toHaveLength(0);
    const bar = renderSelectionBar(
      { strings: DE, resolution: resolution(), manage: instance.state },
      queryTasks(resolution().tasks, defaultTaskQuery()),
    );
    expect(bar).toContain("2 Aufgaben endgültig löschen?");
    expect(bar).toContain("tv");
    expect(bar).toContain('data-action="m-delete-yes"');
    instance.action("m-delete-yes", element({}), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[0]).toMatchObject({ type: CMD_DELETE_TASKS, task_ids: ["t1", "t3"], config_entry_id: "eid" });
    expect(instance.state.selected).toEqual([]);
    expect(instance.state.message).toContain("2 Aufgaben gelöscht");
    expect(instance.state.message).toContain("tv");
    expect(changed()).toBe(1);
  });

  it("deletes one row after the question, and cancel writes nothing", () => {
    const { instance } = manager();
    const { hass, messages } = fakeHass();
    instance.action("m-delete", element({ task: "t2" }), context(hass));
    expect(instance.state.confirmDelete).toEqual(["t2"]);
    instance.action("m-delete-cancel", element({}), context(hass));
    expect(instance.state.confirmDelete).toBeUndefined();
    expect(messages).toHaveLength(0);
  });

  it("adds the ticked tasks to a set and takes them out again", async () => {
    const { instance } = manager();
    const { hass, messages } = fakeHass();
    instance.input("select", field({ task: "t2" }, "", true), context(hass));
    instance.input("bulk-set", field({}, "mathe"), context(hass));
    instance.action("m-add", element({}), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    instance.action("m-remove", element({}), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[0]).toMatchObject({ type: CMD_SAVE_TASK_SET, set_id: "mathe", add_task_ids: ["t2"] });
    expect(messages[1]).toMatchObject({ type: CMD_SAVE_TASK_SET, set_id: "mathe", remove_task_ids: ["t2"] });
    expect(instance.state.message).toContain("aus „Mathe 3“ entfernt");
  });
});

describe("keeping the task sets", () => {
  it("creates a set with a name and its switches", async () => {
    const { instance, renders } = manager();
    const { hass, messages } = fakeHass((message) => ({ set_id: "englisch", name: message.name }));
    instance.action("m-set-new", element({}), context(hass));
    expect(renders).toContain("sets");
    instance.input("editor-name", field({}, "Englisch"), context(hass), "input");
    instance.input("editor-match", field({}, "", false), context(hass));
    const html = renderSetsBlock({ strings: DE, resolution: resolution(), manage: instance.state });
    expect(html).toContain('value="Englisch"');
    instance.action("m-set-save", element({}), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[0]).toEqual({
      type: CMD_SAVE_TASK_SET,
      name: "Englisch",
      enabled: true,
      match_grade: false,
      config_entry_id: "eid",
    });
    expect(instance.state.editor).toBeUndefined();
    expect(instance.state.message).toContain("„Englisch“ gespeichert");
  });

  it("switches a set off, exports it and deletes it after the question", async () => {
    const { instance, exported } = manager();
    const { hass, messages } = fakeHass();
    instance.input("set-enabled", field({ set: "mathe" }, "", false), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[0]).toMatchObject({ type: CMD_SAVE_TASK_SET, set_id: "mathe", enabled: false });
    instance.action("m-set-export", element({ set: "mathe" }), context(hass));
    expect(exported).toEqual(["mathe"]);
    instance.input("target", field({}, "mathe"), context(hass));
    expect(instance.target(resolution())).toBe("mathe");
    instance.action("m-set-delete", element({ set: "mathe" }), context(hass));
    const html = renderSetsBlock({ strings: DE, resolution: resolution(), manage: instance.state });
    expect(html).toContain("„Mathe 3“ löschen?");
    instance.action("m-set-delete-yes", element({ set: "mathe" }), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(messages[1]).toMatchObject({ type: CMD_DELETE_TASK_SET, set_id: "mathe" });
    expect(instance.state.target).toBe("");
  });

  it("shows a refusal in words", async () => {
    const { instance } = manager();
    const hass: PanelHass = {
      callWS: async () => {
        throw new Error("task set: unknown tasks ['x']");
      },
    };
    instance.input("set-enabled", field({ set: "mathe" }, "", true), context(hass));
    await new Promise((resolve) => setTimeout(resolve, 0));
    const html = renderSetsBlock({ strings: DE, resolution: resolution(), manage: instance.state });
    expect(html).toContain("unknown tasks");
  });
});
