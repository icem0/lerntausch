/**
 * The tests of the task page of the config panel (December 2026).
 *
 * An entry may hold hundreds of tasks. The page filters (search, Fach, class,
 * kind, topic), groups and pages them -- a pure function, tested here.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import { resolvePanel } from "./panel-model";
import { panelStringsFor } from "./panel-strings";
import { NONE, type TaskPage, defaultTaskQuery, queryTasks } from "./panel-tasks";

/** The rows of a page, in order (``flatMap`` is not in the es2017 lib). */
function rowsOf(page: TaskPage) {
  return page.groups.reduce((rows, group) => rows.concat(group.rows), [] as TaskPage["groups"][number]["rows"]);
}
import { renderTaskPage } from "./panel-tasks-view";

const SUBJECTS = ["math", "geography", "history"];

/** 300 tasks: three Fächer, classes 1..10, every tenth without a Fach. */
function manyTasks() {
  return resolvePanel({
    tasks: Array.from({ length: 300 }, (_, index) => ({
      task_id: `t-${index}`,
      kind: index % 2 ? "mc" : "math",
      question: `Frage ${index}`,
      grade: (index % 10) + 1,
      subject: index % 10 === 0 ? null : SUBJECTS[index % 3],
      tags: index % 7 === 0 ? ["fluss"] : [],
    })),
    rules: [{ rule_id: "r", privilege: "tv", task_ids: ["t-1"] }],
  }).tasks;
}

describe("the task page (December 2026)", () => {
  it("pages a long list", () => {
    const page = queryTasks(manyTasks(), defaultTaskQuery());
    expect(page.total).toBe(300);
    expect(page.matched).toBe(300);
    expect(page.pages).toBe(12);
    expect(page.from).toBe(1);
    expect(page.to).toBe(25);
    const rows = rowsOf(page);
    expect(rows).toHaveLength(25);
  });

  it("clamps a page beyond the last one", () => {
    const page = queryTasks(manyTasks(), { ...defaultTaskQuery(), page: 99, pageSize: 100 });
    expect(page.page).toBe(3);
    expect(page.from).toBe(201);
    expect(page.to).toBe(300);
  });

  it("groups by Fach, the tasks without a Fach last", () => {
    const page = queryTasks(manyTasks(), { ...defaultTaskQuery(), pageSize: 100, page: 3 });
    const keys = page.groups.map((group) => group.key);
    expect(keys[keys.length - 1]).toBe(NONE);
    const first = queryTasks(manyTasks(), defaultTaskQuery()).groups[0];
    expect(first.key).toBe("geography");
    expect(first.total).toBe(90);
  });

  it("filters by Fach, class, kind and topic together", () => {
    const page = queryTasks(manyTasks(), {
      ...defaultTaskQuery(),
      subject: "math",
      grade: "4",
      kind: "mc",
    });
    const rows = rowsOf(page);
    expect(rows.length).toBeGreaterThan(0);
    for (const row of rows) {
      expect(row.subject).toBe("math");
      expect(row.grade).toBe(4);
      expect(row.kind).toBe("mc");
    }
    expect(page.filtered).toBe(true);
    const topic = queryTasks(manyTasks(), { ...defaultTaskQuery(), topic: "fluss", pageSize: 100 });
    expect(topic.matched).toBe(43);
  });

  it("finds the tasks without a Fach", () => {
    const page = queryTasks(manyTasks(), { ...defaultTaskQuery(), subject: NONE });
    expect(page.matched).toBe(30);
  });

  it("searches the question and the id, word by word", () => {
    const page = queryTasks(manyTasks(), { ...defaultTaskQuery(), search: "frage 12" });
    const ids = rowsOf(page).map((row) => row.id);
    expect(ids).toContain("t-12");
    expect(ids).toContain("t-120");
    expect(ids).not.toContain("t-13");
  });

  it("offers only the values the tasks carry", () => {
    const { options } = queryTasks(manyTasks(), defaultTaskQuery());
    expect(options.subjects).toEqual(["geography", "history", "math"]);
    expect(options.grades).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
    expect(options.withoutSubject).toBe(true);
    expect(options.topics).toEqual(["fluss"]);
  });

  it("shows where a task is used", () => {
    const tasks = manyTasks();
    expect(tasks.find((task) => task.id === "t-1")?.privileges).toEqual(["tv"]);
  });

  it("renders the toolbar, the groups and the pager", () => {
    const html = renderTaskPage({
      strings: panelStringsFor("de"),
      resolution: resolvePanel({ tasks: [] }),
      loading: false,
      language: "de",
      taskQuery: defaultTaskQuery(),
    });
    expect(html).toContain("Keine Aufgaben eingerichtet.");
    const full = renderTaskPage({
      strings: panelStringsFor("de"),
      resolution: { ...resolvePanel({}), tasks: manyTasks() },
      loading: false,
      language: "de",
      taskQuery: defaultTaskQuery(),
    });
    expect(full).toContain('data-filter="search"');
    expect(full).toContain("Erdkunde");
    expect(full).toContain("Seite 1 von 12");
    expect(full).toContain("1–25 von 300");
    expect(full).toContain("Klasse 10");
  });

  it("finds the tasks without a language", () => {
    const tasks = resolvePanel({
      tasks: [
        { task_id: "t-1", kind: "vocab", question: "Apfel", lang: "de" },
        { task_id: "t-2", kind: "math", question: "Wie viel ist 1 + 1?" },
      ],
    }).tasks;
    const page = queryTasks(tasks, { ...defaultTaskQuery(), lang: NONE });
    expect(page.matched).toBe(1);
    expect(page.options.withoutLang).toBe(true);
    expect(page.options.langs).toEqual(["de"]);
  });

  it("offers the tasks without a language in the toolbar", () => {
    // The language filter stands only when the tasks carry a language -- and
    // then it also names the ones that carry none.
    const html = renderTaskPage({
      strings: panelStringsFor("de"),
      resolution: {
        ...resolvePanel({}),
        tasks: resolvePanel({
          tasks: [
            { task_id: "t-1", kind: "vocab", question: "Apfel", lang: "de" },
            { task_id: "t-2", kind: "math", question: "Wie viel ist 1 + 1?" },
          ],
        }).tasks,
      },
      loading: false,
      language: "de",
      taskQuery: defaultTaskQuery(),
    });
    expect(html).toContain("Ohne Sprache");
  });
});
