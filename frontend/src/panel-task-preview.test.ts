/**
 * The preview of a task in the task table: the card as the child sees it (v0.27.0).
 *
 * The title is for the parent only and stays above the card; the preview
 * writes nothing and shows the tip button only when the task has a tip.
 */

import { describe, expect, it } from "vitest";

import { resolvePanel } from "./panel-model";
import { panelStringsFor } from "./panel-strings";
import { renderTaskPage } from "./panel-tasks-view";
import { renderTaskPreview } from "./panel-task-preview";
import type { PanelViewState } from "./panel-view";

const strings = panelStringsFor("de");

function task(extra: Record<string, unknown> = {}) {
  return resolvePanel({
    tasks: [{ task_id: "t-1", kind: "text", question: "Wie viel ist 3 mal 4?", ...extra }],
    rules: [],
  }).tasks[0];
}

describe("the task preview (v0.27.0)", () => {
  it("shows the question, the solution hint and the answer field", () => {
    const html = renderTaskPreview(task({ solution_hint: "Kopfrechnen" }), strings);
    expect(html).toContain("Wie viel ist 3 mal 4?");
    expect(html).toContain("Kopfrechnen");
    expect(html).toContain('<input disabled');
    expect(html).not.toContain("preview-tip");
  });

  it("shows the title only above the card, never inside it", () => {
    const html = renderTaskPreview(task({ title: "Malreihe" }), strings);
    const card = html.indexOf('class="preview-card"');
    expect(html.indexOf("Malreihe")).toBeLessThan(card);
  });

  it("shows the tip button when the task has a tip, disabled", () => {
    const html = renderTaskPreview(task({ tip: "Zehn plus zwei" }), strings);
    expect(html).toContain('class="preview-tip" disabled');
    expect(html).not.toContain("Zehn plus zwei");
  });

  it("takes the picture only for a safe address", () => {
    const safe = renderTaskPreview(task({ image: "/lerntausch/media/x.png" }), strings);
    const unsafe = renderTaskPreview(task({ image: "javascript:alert(1)" }), strings);
    expect(safe).toContain('src="/lerntausch/media/x.png"');
    expect(unsafe).not.toContain("javascript:");
  });

  it("escapes the question", () => {
    const html = renderTaskPreview(task({ question: "<img src=x onerror=1>" }), strings);
    expect(html).not.toContain("<img src=x");
  });

  it("shows the options of a choice task instead of the answer field (v1.2.0)", () => {
    const html = renderTaskPreview(task({ kind: "mc", options: ["Rhein", "<b>Elbe</b>"] }), strings);
    expect(html).toContain('<span class="key">B</span><span>&lt;b&gt;Elbe&lt;/b&gt;</span>');
    expect(html).not.toContain("<input");
  });

  it("uses the words of the child card in its language", () => {
    expect(renderTaskPreview(task(), strings, "de")).toContain("Antwort senden");
  });

  it("renders the preview below its row when a task is picked", () => {
    const resolution = resolvePanel({
      tasks: [{ task_id: "t-1", kind: "text", question: "Frage eins" }],
      rules: [],
    });
    const base = {
      strings,
      resolution,
      loading: false,
      taskQuery: { search: "", subject: "", grade: "", kind: "", topic: "", lang: "", set: "", child: "", group: "none", pageSize: 25, page: 1 },
    } as unknown as PanelViewState;
    expect(renderTaskPage(base)).not.toContain('class="task-preview"');
    expect(renderTaskPage({ ...base, preview: "t-1" } as PanelViewState)).toContain('class="task-preview"');
    const open = renderTaskPage({ ...base, preview: "t-1" } as PanelViewState);
    expect(open.indexOf('class="task-title"')).toBeLessThan(open.indexOf('class="preview-row"'));
    expect(open).toContain('aria-expanded="true"');
  });
});
