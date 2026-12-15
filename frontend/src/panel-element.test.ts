/**
 * The tests of the config panel element (AP21, **AP80**).
 *
 * The element is a custom element, so it needs a DOM. There is no DOM in this
 * environment (``jsdom`` is not a dependency), so the tests put the **small
 * stand-in** of ``card-test-dom.ts`` in front of the global ``HTMLElement``.
 *
 * What is checked here is what the frontend guarantees:
 *
 *  * the panel reads the document **once** -- a new ``hass`` on every change
 *    in the home must not turn into a read per render;
 *  * the panel shows the configuration of the entry and names the entry it
 *    belongs to in the command it sends;
 *  * a viewer without the parent's rights is told so in words;
 *  * **a read that is never answered does not block the page** (**AP80**):
 *    the panel waits for the connection, gives the read a deadline and lets
 *    the read be repeated.
 *
 * Run them with ``npm test`` (vitest).
 */

import { afterEach, describe, expect, it, vi } from "vitest";

import type { PanelDocument } from "./panel-model";
import {
  FakeElement,
  clickAction,
  hassWithDocument,
  markupOf,
  settle,
} from "./card-test-dom";

// The element has to exist before the module that extends it is imported.
(globalThis as unknown as { HTMLElement: unknown }).HTMLElement = FakeElement;

const { LernTauschPanel } = await import("./panel");

/** The configuration of an entry with one child. */
const configDocument = {
  children: [{ child_id: "anna", name: "Anna", grade: 5, ha_user_id: "u-anna" }],
  tasks: [],
  rules: [],
  rewards: [],
  choreops_links: [],
  choreops_rewards: [],
  parents: [],
  approvers: [],
};

/** Click the tab of one page. */
function clickTab(panel: unknown, tab: string): void {
  const element = {
    dataset: { action: "tab", tab },
    closest: () => element,
  };
  (panel as { shadowRoot: { click: (target: unknown) => void } }).shadowRoot.click(element);
}

/** Type into one filter of the task page. */
function inputFilter(panel: unknown, filter: string, value: string): void {
  const root = panel as { shadowRoot: { input: (target: unknown) => void } };
  root.shadowRoot.input({ dataset: { filter }, value });
}

afterEach(() => {
  vi.useRealTimers();
  // The page of the panel is remembered in the URL's hash -- and the hash is
  // shared by every test of the file (the tests run in one window).
  if (typeof location !== "undefined") location.hash = "";
});

describe("the config panel element (AP21, AP80)", () => {
  it("reads the document once", async () => {
    const { hass, reads } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    expect(reads()).toBe(1);
    // A new ``hass`` object -- core hands one out on every change in the home.
    panel.hass = { ...hass };
    await settle();
    expect(reads()).toBe(1);
  });

  it("shows the configuration of the entry", async () => {
    const { hass } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    clickTab(panel, "children");
    const markup = markupOf(panel);
    expect(markup).toContain("Anna");
    expect(markup).toContain("u-anna");
  });

  it("switches between its pages", async () => {
    const { hass } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    expect(markupOf(panel)).not.toContain("u-anna");
    clickTab(panel, "children");
    expect(markupOf(panel)).toContain("u-anna");
    clickTab(panel, "tasks");
    expect(markupOf(panel)).not.toContain("u-anna");
    expect(markupOf(panel)).toContain("No tasks configured.");
  });

  it("offers the task exchange on the task page and imports through it (AP81)", async () => {
    const { hass, messages } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    clickTab(panel, "tasks");
    expect(markupOf(panel)).toContain("Exchange tasks");
    const root = (panel as unknown as {
      shadowRoot: { input: (target: unknown) => void; click: (target: unknown) => void };
    }).shadowRoot;
    root.input({ dataset: { exchange: "text" }, value: '{"format": "lerntausch.tasks"}' });
    const check = {
      dataset: { action: "import-tasks", dryRun: "true" },
      closest: () => check,
    };
    root.click(check);
    await settle();
    const sent = messages()[messages().length - 1];
    expect(sent?.type).toBe("lerntausch/import_tasks");
    expect(sent?.dry_run).toBe(true);
    expect(sent?.document).toBe('{"format": "lerntausch.tasks"}');
  });

  it("filters the tasks while the parent types", async () => {
    const { hass } = hassWithDocument({
      ...configDocument,
      tasks: [
        { task_id: "fluss-1", kind: "mc", question: "Längster Fluss?", subject: "geography", grade: 5 },
        { task_id: "rechnen-1", kind: "math", question: "7 · 8 = ?", subject: "math", grade: 3 },
      ],
    });
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    clickTab(panel, "tasks");
    expect(markupOf(panel)).toContain("Längster Fluss?");
    expect(markupOf(panel)).toContain("7 · 8 = ?");
    inputFilter(panel, "search", "fluss");
    expect(markupOf(panel)).toContain("Längster Fluss?");
    expect(markupOf(panel)).not.toContain("7 · 8 = ?");
  });

  it("reads the document again when it is attached again", async () => {
    const { hass, reads } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    expect(reads()).toBe(1);
    panel.connectedCallback();
    await settle();
    expect(reads()).toBe(2);
  });

  it("reads the configuration, not the runtime document", async () => {
    const { hass, messages } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    expect(messages()[0].type).toBe("lerntausch/get_config");
  });

  it("tells a viewer without the parent's rights what the page is for", async () => {
    const panel = new LernTauschPanel();
    panel.hass = {
      language: "en",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        const error = new Error("Unauthorized") as Error & { code: string };
        error.code = "unauthorized";
        throw error;
      },
    };
    await settle();
    const markup = markupOf(panel);
    expect(markup).toContain("parent account");
    expect(markup).not.toContain("u-anna");
  });

  it("names the entry it belongs to in the command", async () => {
    const { hass, messages } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.panel = { config: { config_entry_id: "eid1" } };
    panel.hass = hass;
    await settle();
    expect(messages()[0].type).toBe("lerntausch/get_config");
    expect(messages()[0].config_entry_id).toBe("eid1");
  });

  it("reads the entry's document when the panel arrives after the hass", async () => {
    // The frontend sets the panel before the ``hass``; the other order has to
    // read the document of the entry the panel names.
    const { hass, messages } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    panel.panel = { config: { config_entry_id: "eid1" } };
    await settle();
    const last = messages()[messages().length - 1];
    expect(last.config_entry_id).toBe("eid1");
  });

  it("reads the document again when the reload is clicked", async () => {
    const { hass, reads } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    expect(reads()).toBe(1);
    clickAction(panel, "reload");
    await settle();
    expect(reads()).toBe(2);
  });

  it("waits for the connection before it reads", async () => {
    // A read that starts before the websocket is up is never answered -- so
    // the panel waits for the connection instead of asking into the void.
    const { hass, reads } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.hass = { ...hass, connected: false };
    await settle();
    expect(reads()).toBe(0);
    // The frontend hands out a new ``hass`` when the connection changes.
    panel.hass = { ...hass, connected: true };
    await settle();
    expect(reads()).toBe(1);
  });

  it("reads again when the connection comes up after a failure", async () => {
    let calls = 0;
    const panel = new LernTauschPanel();
    const hass = {
      language: "en",
      connected: false,
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        calls += 1;
        throw new Error("unknown_command");
      },
    };
    panel.hass = hass;
    await settle();
    expect(calls).toBe(0);
    panel.hass = { ...hass, connected: true };
    await settle();
    expect(calls).toBe(1);
  });

  it("gives up a read that is never answered", async () => {
    vi.useFakeTimers();
    const panel = new LernTauschPanel();
    panel.hass = {
      language: "en",
      connected: true,
      callWS: () => new Promise(() => undefined),
    };
    await vi.advanceTimersByTimeAsync(11000);
    const markup = markupOf(panel);
    expect(markup).toContain("The answer took too long.");
    expect(markup).not.toContain("Loading");
  });

  it("reads again while a read is pending", async () => {
    // The button used to be disabled while a read was pending, so a read that
    // was never answered could not be repeated.
    let calls = 0;
    const panel = new LernTauschPanel();
    panel.hass = {
      language: "en",
      connected: true,
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        calls += 1;
        return configDocument as unknown as T;
      },
    };
    await settle();
    expect(calls).toBe(1);
    clickAction(panel, "reload");
    await settle();
    expect(calls).toBe(2);
  });

  it("shows the error of a refused command", async () => {
    const panel = new LernTauschPanel();
    panel.hass = {
      language: "en",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        throw new Error("unknown_command");
      },
    };
    await settle();
    const markup = markupOf(panel);
    expect(markup).toContain("Error");
    expect(markup).toContain("unknown_command");
  });

  it("does not repeat a failed read on every change in the home", async () => {
    // The frontend hands out a new ``hass`` with every change in the home --
    // a failed read must not turn into a read per heartbeat.
    let calls = 0;
    const hass = {
      language: "en",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        calls += 1;
        throw new Error("unknown_command");
      },
    };
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    expect(calls).toBe(1);
    panel.hass = { ...hass };
    await settle();
    expect(calls).toBe(1);
    // The reload button reads it again.
    clickAction(panel, "reload");
    await settle();
    expect(calls).toBe(2);
  });

  it("shows the strings of Home Assistant once they have arrived", async () => {
    const { hass } = hassWithDocument(configDocument);
    const panel = new LernTauschPanel();
    panel.hass = {
      ...hass,
      loadBackendTranslation: async () => (key: string) =>
        key.endsWith(".options.children") ? "Kinder (HA)." : "",
    };
    await settle();
    expect(markupOf(panel)).toContain("Kinder (HA).");
  });
});
