/**
 * The tests of the reset page (v0.23.0): the link, the markup, the question
 * before a reset and the command it sends.
 */

import { describe, expect, it } from "vitest";

import { type PanelHass, resolvePanel } from "./panel-model";
import { CMD_RESET_VALUES, ResetEditor, emptyReset, namesChild, subjectsOf } from "./panel-reset";
import { renderResetPage } from "./panel-reset-view";
import { panelStringsFor } from "./panel-strings";
import { defaultTaskQuery } from "./panel-tasks";
import { renderPanel, type PanelViewState } from "./panel-view";
import { isPanelTab } from "./panel-view";

const DE = panelStringsFor("de");

function resolution() {
  return resolvePanel({
    children: [
      {
        child_id: "anna",
        name: "Anna",
        runs: [
          { run_id: "r1", exercise_id: "u1", name: "Mathe", status: "passed", count: 10, right: 9, wrong: 1, grade: 1, subject: "math" },
          { run_id: "r2", exercise_id: "u1", name: "Mathe", status: "open", current: true, count: 10, right: 1, wrong: 0, subject: "math" },
          { run_id: "r3", exercise_id: "u2", name: "Deutsch", status: "failed", count: 10, right: 2, wrong: 8, grade: 5, subject: "german" },
        ],
      },
      { child_id: "ben", name: "Ben", runs: [] },
    ],
  });
}

function view(reset = emptyReset()): PanelViewState {
  return { strings: DE, resolution: resolution(), loading: false, tab: "reset", taskQuery: defaultTaskQuery(), reset };
}

function fakeHass(answer: unknown = { removed: 2 }) {
  const messages: Array<Record<string, unknown>> = [];
  const hass: PanelHass = {
    callWS: async <T>(message: Record<string, unknown>) => {
      messages.push(message);
      return answer as T;
    },
  };
  return { hass, messages };
}

function field(value: string): HTMLInputElement {
  return { dataset: {}, value } as unknown as HTMLInputElement;
}

const tick = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("the reset page", () => {
  it("is not a tab but is reached by a link next to the settings", () => {
    expect(isPanelTab("reset")).toBe(true);
    const html = renderPanel({ ...view(), tab: "overview" });
    expect(html).toContain('data-tab="reset"');
    expect(html).toContain("Werte zurücksetzen …");
    const bar = /<nav class="tabs"[\s\S]*?<\/nav>/.exec(html)?.[0] ?? "";
    expect(bar).not.toContain('data-tab="reset"');
  });

  it("offers the subjects of the child and asks before it resets one", async () => {
    const { hass, messages } = fakeHass();
    let reloaded = 0;
    const editor = new ResetEditor(() => undefined, () => (reloaded += 1));
    const ctx = { hass, strings: DE, resolution: resolution() };
    expect(subjectsOf(ctx.resolution, "anna")).toEqual(["german", "math"]);
    editor.input("child", field("anna"), false);
    expect(renderResetPage(view(editor.state))).toContain("Note eines Fachs zurücksetzen");
    editor.input("subject", field("math"), false);
    editor.action("v-subject", ctx);
    expect(renderResetPage(view(editor.state))).toContain("2 Runden werden gelöscht");
    expect(messages).toHaveLength(0);
    editor.action("v-yes", ctx);
    await tick();
    expect(messages).toEqual([{ type: CMD_RESET_VALUES, scope: "subject", child_id: "anna", subject: "math" }]);
    expect(editor.state.ask).toBeUndefined();
    expect(editor.state.message).toContain("Anna");
    expect(reloaded).toBe(1);
  });

  it("needs the name of the child before it resets everything", async () => {
    const { hass, messages } = fakeHass();
    const editor = new ResetEditor(() => undefined, () => undefined);
    const ctx = { hass, strings: DE, resolution: resolution() };
    editor.input("child", field("anna"), false);
    editor.action("v-child", ctx);
    expect(renderResetPage(view(editor.state))).toContain("Wirklich ALLE Werte von Anna zurücksetzen?");
    editor.input("typed", field("Ben"), true);
    editor.action("v-yes", ctx);
    await tick();
    expect(messages).toHaveLength(0);
    expect(editor.state.error).toContain("Der Name stimmt nicht");
    editor.input("typed", field(" anna "), true);
    editor.action("v-yes", ctx);
    await tick();
    expect(messages).toEqual([{ type: CMD_RESET_VALUES, scope: "child", child_id: "anna" }]);
    expect(editor.state.message).toContain("Alle Werte von Anna zurückgesetzt");
  });

  it("drops the question when it is cancelled or the child changes", () => {
    const editor = new ResetEditor(() => undefined, () => undefined);
    const ctx = { strings: DE, resolution: resolution() };
    editor.input("child", field("anna"), false);
    editor.action("v-child", ctx);
    editor.action("v-cancel", ctx);
    expect(editor.state.ask).toBeUndefined();
    editor.action("v-child", ctx);
    editor.input("child", field("ben"), false);
    expect(editor.state.ask).toBeUndefined();
    expect(renderResetPage(view(editor.state))).toContain("keine Übungsrunden");
  });

  it("matches a name without regard to case and outer spaces", () => {
    expect(namesChild("  ANNA", "Anna")).toBe(true);
    expect(namesChild("", "")).toBe(false);
    expect(namesChild("An", "Anna")).toBe(false);
  });

  it("matches a name despite invisible zero-width format characters", () => {
    // Zero-width characters survive String.trim() but must not break name matching.
    expect(namesChild("Maurice", "Maurice\u200B")).toBe(true); // Zero Width Space
    expect(namesChild("Maurice", "Maurice\u200C")).toBe(true); // Zero Width Non-Joiner
    expect(namesChild("Maurice", "Maurice\u200D")).toBe(true); // Zero Width Joiner
    expect(namesChild("Maurice", "Maurice\u200E")).toBe(true); // Left-to-Right Mark
    expect(namesChild("Maurice", "Maurice\u200F")).toBe(true); // Right-to-Left Mark
    // Invisible characters on the typed side are ignored as well
    expect(namesChild("Mau\u200Brice", "Maurice")).toBe(true);
  });
});
