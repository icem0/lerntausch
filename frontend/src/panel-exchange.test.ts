/**
 * The tests of the task exchange of the task page (AP81).
 *
 * The messages, the files and the summaries are pure; the controller is driven
 * with a fake ``hass`` that answers the two commands.
 */

import { describe, expect, it } from "vitest";

import {
  CMD_EXPORT_TASKS,
  CMD_IMPORT_TASKS,
  TaskExchange,
  download,
  emptyExchange,
  exportFile,
  exportMessage,
  importMessage,
  renderExchange,
  summaryText,
} from "./panel-exchange";
import type { PanelHass } from "./panel-model";
import { panelStringsFor } from "./panel-strings";

const DE = panelStringsFor("de");
const DOCUMENT = { format: "lerntausch.tasks", version: 1, notes: [] };

function fakeHass(answer: (message: Record<string, unknown>) => unknown): {
  hass: PanelHass;
  messages: Array<Record<string, unknown>>;
} {
  const messages: Array<Record<string, unknown>> = [];
  const hass: PanelHass = {
    language: "de",
    callWS: async <T>(message: Record<string, unknown>): Promise<T> => {
      messages.push(message);
      return answer(message) as T;
    },
  };
  return { hass, messages };
}

describe("the messages of the task exchange", () => {
  it("name the entry and the form", () => {
    expect(exportMessage("e1", "csv")).toEqual({
      type: CMD_EXPORT_TASKS,
      format: "csv",
      config_entry_id: "e1",
    });
    expect(importMessage(undefined, "{}", true)).toEqual({
      type: CMD_IMPORT_TASKS,
      document: "{}",
      dry_run: true,
    });
  });

  it("save JSON pretty and CSV as it came", () => {
    const json = exportFile({ document: DOCUMENT }, "json");
    expect(json.name).toBe("lerntausch-aufgaben.json");
    expect(JSON.parse(json.content)).toEqual(DOCUMENT);
    const csv = exportFile({ document: DOCUMENT, csv: "#separator:Semicolon\n" }, "csv");
    expect(csv.content).toBe("#separator:Semicolon\n");
    expect(csv.mime).toBe("text/csv");
  });

  it("say what a check found and what an import wrote", () => {
    const summary = { tasks: 3, created: ["a", "b"], updated: ["c"], dry_run: true };
    expect(summaryText(summary, DE)).toContain("3 Aufgaben, davon 2 neu und 1");
    expect(summaryText({ ...summary, dry_run: false }, DE)).toMatch(/^Importiert: 3/);
  });

  it("render the buttons and escape the pasted text", () => {
    const markup = renderExchange({ ...emptyExchange(), text: "<b>" }, DE);
    expect(markup).toContain('data-action="export-tasks" data-format="json"');
    expect(markup).toContain('data-action="import-tasks" data-dry-run="true"');
    expect(markup).toContain("&lt;b&gt;");
    expect(markup).not.toContain("<b>");
  });
});

describe("the file download", () => {
  it("keeps the link in the document for the click and releases the URL afterwards", async () => {
    const created: string[] = [];
    const revoked: string[] = [];
    const inDocument: boolean[] = [];
    const create = URL.createObjectURL;
    const revoke = URL.revokeObjectURL;
    const click = HTMLAnchorElement.prototype.click;
    URL.createObjectURL = () => {
      const url = `blob:lerntausch-${created.length}`;
      created.push(url);
      return url;
    };
    URL.revokeObjectURL = (url: string) => {
      revoked.push(url);
    };
    HTMLAnchorElement.prototype.click = function clicked(
      this: HTMLAnchorElement,
    ): void {
      inDocument.push(document.body.contains(this));
    };
    try {
      download("lerntausch-aufgaben.json", "{}", "application/json");
      // The link was in the document while it was clicked ...
      expect(inDocument).toEqual([true]);
      // ... and the URL was not released in the same tick: the download runs
      // asynchronously and would be cancelled.
      expect(revoked).toEqual([]);
      await new Promise((resolve) => setTimeout(resolve, 0));
      expect(revoked).toEqual(created);
    } finally {
      URL.createObjectURL = create;
      URL.revokeObjectURL = revoke;
      HTMLAnchorElement.prototype.click = click;
    }
  });
});

describe("the exchange controller", () => {
  it("exports into a file and lists the skipped tasks", async () => {
    const saved: string[] = [];
    const { hass, messages } = fakeHass(() => ({
      document: DOCUMENT,
      skipped: [{ task_id: "t9", reason: "two answers" }],
    }));
    const exchange = new TaskExchange(() => undefined, () => undefined, (name) => saved.push(name));
    await exchange.exportTasks(hass, "e1", "json", DE);
    expect(messages[0].type).toBe(CMD_EXPORT_TASKS);
    expect(saved).toEqual(["lerntausch-aufgaben.json"]);
    expect(exchange.state.skipped).toEqual(["t9: two answers"]);
    expect(exchange.state.busy).toBe(false);
  });

  it("checks without reading again, imports and reads again", async () => {
    let reloads = 0;
    const { hass, messages } = fakeHass((message) => ({
      tasks: 1,
      created: ["x"],
      updated: [],
      dry_run: message.dry_run,
    }));
    const exchange = new TaskExchange(() => undefined, () => (reloads += 1));
    exchange.setText('{"format": "lerntausch.tasks"}');
    await exchange.importTasks(hass, "e1", true, DE);
    expect(messages[0].dry_run).toBe(true);
    expect(reloads).toBe(0);
    expect(exchange.state.message).toMatch(/^Prüfung bestanden/);
    await exchange.importTasks(hass, "e1", false, DE);
    expect(reloads).toBe(1);
  });

  it("shows the refusal of a broken document and writes nothing", async () => {
    let reloads = 0;
    const { hass } = fakeHass(() => {
      throw { code: "home_assistant_error", message: "notes[0]: two answers" };
    });
    const exchange = new TaskExchange(() => undefined, () => (reloads += 1));
    exchange.setText("{}");
    await exchange.importTasks(hass, undefined, false, DE);
    expect(exchange.state.error).toBe("notes[0]: two answers");
    expect(reloads).toBe(0);
  });

  it("sends nothing for an empty document", async () => {
    const { hass, messages } = fakeHass(() => ({}));
    const exchange = new TaskExchange(() => undefined, () => undefined);
    await exchange.importTasks(hass, undefined, true, DE);
    expect(messages).toEqual([]);
  });
});
