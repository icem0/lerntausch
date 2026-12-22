/**
 * The tests of the config panel element (AP21, **AP80**, **AP93b**).
 *
 * Since **AP93b** the panel is a **Lit element**, so the tests need a real
 * DOM -- and since AP89 the environment brings one (``happy-dom``). The tests
 * therefore build the element with ``document.createElement``, attach it to
 * the document (a Lit element renders when it is connected) and read its
 * shadow root.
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

import { hassWithDocument } from "./card-test-dom";
import type { PanelDocument } from "./panel-model";
import { PANEL_TYPE, LernTauschPanel } from "./panel";

/** The configuration of an entry with one child. */
const configDocument = {
  children: [{ child_id: "anna", name: "Anna", grade: 5, ha_user_id: "u-anna" }],
  tasks: [],
  rules: [],
  rewards: [],
  choreops_links: [],
  choreops_rewards: [],
  parents: [],
};

if (!customElements.get(PANEL_TYPE)) {
  customElements.define(PANEL_TYPE, LernTauschPanel);
}

/** Build the panel, attach it and let it render. */
async function build(hass: unknown): Promise<LernTauschPanel> {
  const panel = document.createElement(PANEL_TYPE) as LernTauschPanel;
  document.body.appendChild(panel);
  (panel as unknown as { hass: unknown }).hass = hass;
  await settle(panel);
  return panel;
}

/**
 * Let the panel finish its render and its reads.
 *
 * The waits are **microtasks** and not timers: some tests run with false
 * timers, and a timer would never fire there.
 */
async function settle(panel?: LernTauschPanel): Promise<void> {
  for (let round = 0; round < 5; round += 1) {
    await Promise.resolve();
  }
  if (panel) await panel.updateComplete;
}

/** The markup the panel rendered. */
function markupOf(panel: LernTauschPanel): string {
  return (panel.shadowRoot?.innerHTML || "").replace(/<!--.*?-->/g, "");
}

/** Click the tab of one page. */
async function clickTab(panel: LernTauschPanel, tab: string): Promise<void> {
  const button = panel.shadowRoot?.querySelector<HTMLButtonElement>(
    `[data-action="tab"][data-tab="${tab}"]`,
  );
  button?.click();
  await settle(panel);
}

/** Click the button of one action. */
async function clickAction(panel: LernTauschPanel, action: string): Promise<void> {
  const button = panel.shadowRoot?.querySelector<HTMLButtonElement>(
    `[data-action="${action}"]`,
  );
  button?.click();
  await settle(panel);
}

/** Type into one filter of the task page. */
async function inputFilter(
  panel: LernTauschPanel,
  filter: string,
  value: string,
  caret?: number,
): Promise<void> {
  const field = panel.shadowRoot?.querySelector<HTMLInputElement>(
    `[data-filter="${filter}"]`,
  );
  if (!field) return;
  field.value = value;
  // Das Setzen des Wertes stellt den Cursor ans Ende -- der Test will ihn
  // an einer Stelle sehen.
  if (caret !== undefined) field.setSelectionRange(caret, caret);
  field.dispatchEvent(new Event("input", { bubbles: true }));
  await settle(panel);
}

afterEach(() => {
  vi.useRealTimers();
  document.body.innerHTML = "";
  // The page of the panel is remembered in the URL's hash -- and the hash is
  // shared by every test of the file (the tests run in one window).
  if (typeof location !== "undefined") location.hash = "";
});

describe("the config panel element (AP21, AP80, AP93b)", () => {
  it("reads the document once", async () => {
    const { hass, reads } = hassWithDocument(configDocument);
    const panel = await build(hass);
    expect(reads()).toBe(1);
    // A new ``hass`` object -- core hands one out on every change in the home.
    (panel as unknown as { hass: unknown }).hass = { ...hass };
    await settle(panel);
    expect(reads()).toBe(1);
  });

  it("shows the configuration of the entry", async () => {
    const { hass } = hassWithDocument(configDocument);
    const panel = await build(hass);
    await clickTab(panel, "children");
    const markup = markupOf(panel);
    expect(markup).toContain("Anna");
    expect(markup).toContain("u-anna");
  });

  it("switches between its pages", async () => {
    const { hass } = hassWithDocument(configDocument);
    const panel = await build(hass);
    expect(markupOf(panel)).not.toContain("u-anna");
    await clickTab(panel, "children");
    expect(markupOf(panel)).toContain("u-anna");
    await clickTab(panel, "tasks");
    expect(markupOf(panel)).not.toContain("u-anna");
    expect(markupOf(panel)).toContain("No tasks configured.");
  });

  it("connects each tab to its panel and walks the tabs with the arrow keys", async () => {
    const { hass } = hassWithDocument(configDocument);
    const panel = await build(hass);
    await clickTab(panel, "children");
    const tab = panel.shadowRoot?.querySelector<HTMLButtonElement>('[role="tab"][data-tab="children"]');
    expect(tab?.getAttribute("aria-controls")).toBe("panel-page");
    expect(tab?.getAttribute("tabindex")).toBe("0");
    expect(panel.shadowRoot?.querySelector('[role="tabpanel"]#panel-page')).toBeTruthy();
    tab?.focus();
    tab?.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true }));
    await settle(panel);
    expect(location.hash).toContain("tasks");
    const focused = panel.shadowRoot?.querySelector<HTMLButtonElement>('[role="tab"][data-tab="tasks"]');
    expect(focused?.getAttribute("aria-selected")).toBe("true");
    expect(focused?.getAttribute("tabindex")).toBe("0");
  });

  it("folds the task tools away so the table stays the first thing on the page", async () => {
    const { hass } = hassWithDocument(configDocument);
    const panel = await build(hass);
    await clickTab(panel, "tasks");
    const details = panel.shadowRoot?.querySelectorAll("details.block") || [];
    expect(details.length).toBe(4);
    expect(Array.from(details).every((one) => !(one as HTMLDetailsElement).open)).toBe(true);
    expect(panel.shadowRoot?.querySelector(".task-exchange textarea")).toBeTruthy();
  });

  it("opens and closes the preview of a task and names the columns (v1.2.0)", async () => {
    const { hass } = hassWithDocument({
      ...configDocument,
      tasks: [{ task_id: "t-1", kind: "mc", question: "Welcher Fluss?", options: ["Rhein", "Elbe"] }],
    });
    const panel = await build(hass);
    await clickTab(panel, "tasks");
    const root = panel.shadowRoot as ShadowRoot;
    expect(root.querySelector("table.tasks td[data-label]")).toBeTruthy();
    await clickAction(panel, "task-preview");
    expect(root.querySelectorAll(".preview-option").length).toBe(2);
    await clickAction(panel, "task-preview");
    expect(root.querySelector(".task-preview")).toBeNull();
  });

  it("keeps a block open that the parent opened (v1.2.0)", async () => {
    const { hass } = hassWithDocument(configDocument);
    const panel = await build(hass);
    await clickTab(panel, "tasks");
    const fold = panel.shadowRoot?.querySelector<HTMLDetailsElement>('[data-fold="sets"]');
    if (!fold) throw new Error("the block of the sets is there");
    fold.open = true;
    fold.dispatchEvent(new Event("toggle"));
    await clickTab(panel, "children");
    await clickTab(panel, "tasks");
    expect(panel.shadowRoot?.querySelector<HTMLDetailsElement>('[data-fold="sets"]')?.open).toBe(true);
  });

  it("offers the task exchange on the task page and imports through it (AP81)", async () => {
    const { hass, messages } = hassWithDocument(configDocument);
    const panel = await build(hass);
    await clickTab(panel, "tasks");
    expect(markupOf(panel)).toContain("Exchange tasks");
    const field = panel.shadowRoot?.querySelector<HTMLTextAreaElement>(
      "[data-exchange='text']",
    );
    expect(field).toBeTruthy();
    if (field) {
      field.value = '{"format": "lerntausch.tasks"}';
      field.dispatchEvent(new Event("input", { bubbles: true }));
    }
    await settle(panel);
    await clickAction(panel, "import-tasks");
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
    const panel = await build(hass);
    await clickTab(panel, "tasks");
    expect(markupOf(panel)).toContain("Längster Fluss?");
    expect(markupOf(panel)).toContain("7 · 8 = ?");
    await inputFilter(panel, "search", "fluss");
    expect(markupOf(panel)).toContain("Längster Fluss?");
    expect(markupOf(panel)).not.toContain("7 · 8 = ?");
  });

  it("reads the document again when it is attached again", async () => {
    const { hass, reads } = hassWithDocument(configDocument);
    const panel = await build(hass);
    expect(reads()).toBe(1);
    panel.connectedCallback();
    await settle(panel);
    expect(reads()).toBe(2);
  });

  it("reads the configuration, not the runtime document", async () => {
    const { hass, messages } = hassWithDocument(configDocument);
    await build(hass);
    expect(messages()[0].type).toBe("lerntausch/get_config");
  });

  it("tells a viewer without the parent's rights what the page is for", async () => {
    const panel = await build({
      language: "en",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        const error = new Error("Unauthorized") as Error & { code: string };
        error.code = "unauthorized";
        throw error;
      },
    });
    const markup = markupOf(panel);
    expect(markup).toContain("parent account");
    expect(markup).not.toContain("u-anna");
  });

  it("names the entry it belongs to in the command", async () => {
    const { hass, messages } = hassWithDocument(configDocument);
    const panel = document.createElement(PANEL_TYPE) as LernTauschPanel;
    document.body.appendChild(panel);
    (panel as unknown as { panel: unknown }).panel = {
      config: { config_entry_id: "eid1" },
    };
    (panel as unknown as { hass: unknown }).hass = hass;
    await settle(panel);
    expect(messages()[0].type).toBe("lerntausch/get_config");
    expect(messages()[0].config_entry_id).toBe("eid1");
  });

  it("reads the entry's document when the panel arrives after the hass", async () => {
    // The frontend sets the panel before the ``hass``; the other order has to
    // read the document of the entry the panel names.
    const { hass, messages } = hassWithDocument(configDocument);
    const panel = await build(hass);
    (panel as unknown as { panel: unknown }).panel = {
      config: { config_entry_id: "eid1" },
    };
    await settle(panel);
    const last = messages()[messages().length - 1];
    expect(last.config_entry_id).toBe("eid1");
  });

  it("reads the document again when the reload is clicked", async () => {
    const { hass, reads } = hassWithDocument(configDocument);
    const panel = await build(hass);
    expect(reads()).toBe(1);
    await clickAction(panel, "reload");
    expect(reads()).toBe(2);
  });

  it("waits for the connection before it reads", async () => {
    // A read that starts before the websocket is up is never answered -- so
    // the panel waits for the connection instead of asking into the void.
    const { hass, reads } = hassWithDocument(configDocument);
    const panel = await build({ ...hass, connected: false });
    expect(reads()).toBe(0);
    // The frontend hands out a new ``hass`` when the connection changes.
    (panel as unknown as { hass: unknown }).hass = { ...hass, connected: true };
    await settle(panel);
    expect(reads()).toBe(1);
  });

  it("reads again when the connection comes up after a failure", async () => {
    let calls = 0;
    const hass = {
      language: "en",
      connected: false,
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        calls += 1;
        throw new Error("unknown_command");
      },
    };
    const panel = await build(hass);
    expect(calls).toBe(0);
    (panel as unknown as { hass: unknown }).hass = { ...hass, connected: true };
    await settle(panel);
    expect(calls).toBe(1);
  });

  it("gives up a read that is never answered", async () => {
    vi.useFakeTimers();
    const panel = await build({
      language: "en",
      connected: true,
      callWS: () => new Promise(() => undefined),
    });
    await vi.advanceTimersByTimeAsync(11000);
    // Mit falschen Uhren wartet \`settle\` nie -- der Render von Lit kommt
    // ueber die Microtask-Warteschlange.
    await panel.updateComplete;
    const markup = markupOf(panel);
    expect(markup).toContain("The answer took too long.");
    expect(markup).not.toContain("Loading");
  });

  it("reads again while a read is pending", async () => {
    // The button used to be disabled while a read was pending, so a read that
    // was never answered could not be repeated.
    let calls = 0;
    const panel = await build({
      language: "en",
      connected: true,
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        calls += 1;
        return configDocument as unknown as T;
      },
    });
    expect(calls).toBe(1);
    await clickAction(panel, "reload");
    expect(calls).toBe(2);
  });

  it("shows the error of a refused command", async () => {
    const panel = await build({
      language: "en",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        throw new Error("unknown_command");
      },
    });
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
    const panel = await build(hass);
    expect(calls).toBe(1);
    (panel as unknown as { hass: unknown }).hass = { ...hass };
    await settle(panel);
    expect(calls).toBe(1);
    // The reload button reads it again.
    await clickAction(panel, "reload");
    expect(calls).toBe(2);
  });

  it("shows the strings of Home Assistant once they have arrived", async () => {
    const { hass } = hassWithDocument(configDocument);
    const panel = await build({
      ...hass,
      loadBackendTranslation: async () => (key: string) =>
        key.endsWith(".options.children") ? "Kinder (HA)." : "",
    });
    expect(markupOf(panel)).toContain("Kinder (HA).");
  });

  it("answers the button that leads to the children's form (v0.18.8)", async () => {
    // The button of the note ("Jetzt verbinden") sits in the shadow root of the
    // panel and so does its target: the click must reach the handler and the
    // block must answer, even where the page cannot scroll.
    const { hass } = hassWithDocument({
      ...configDocument,
      reward_defs: ["Tablet"],
      exercises: [{ exercise_id: "uebung-1", name: "Mathe-Woche" }],
      assignments: [{ assignment_id: "zuteilung-anna-uebung-1", exercise_id: "uebung-1", child_id: "anna", reward: "Tablet" }],
      choreops_rewards: [{ privilege: "Tablet", choreops_entry_id: "co", reward_name: "30 Min Tablet" }],
      choreops: {
        installed: true,
        entries: [{ entry_id: "co", title: "ChoreOps", users: ["Anna"], rewards: ["30 Min Tablet"] }],
      },
    });
    const panel = await build(hass);
    await clickTab(panel, "rewards");
    const button = panel.shadowRoot?.querySelector<HTMLButtonElement>('[data-action="r-goto-children"]');
    const section = panel.shadowRoot?.querySelector<HTMLElement>("#rw-children");
    expect(button).toBeTruthy();
    expect(section).toBeTruthy();
    const jumps: unknown[] = [];
    if (section)
      section.scrollIntoView = (options?: boolean | ScrollIntoViewOptions): void => {
        jumps.push(options);
      };
    button?.click();
    await settle(panel);
    expect(jumps).toEqual([{ behavior: "smooth", block: "start" }]);
    expect(section?.classList.contains("mark")).toBe(true);
  });

  it("keeps the caret of the search field while the parent types (AP93b)", async () => {
    // The partial render of the results writes **after** the render of Lit, so
    // the toolbar -- and with it the field -- is never rebuilt.
    const { hass } = hassWithDocument({
      ...configDocument,
      tasks: [
        { task_id: "fluss-1", kind: "mc", question: "Längster Fluss?", subject: "geography", grade: 5 },
        { task_id: "rechnen-1", kind: "math", question: "7 · 8 = ?", subject: "math", grade: 3 },
      ],
    });
    const panel = await build(hass);
    await clickTab(panel, "tasks");
    const field = panel.shadowRoot?.querySelector<HTMLInputElement>(
      "[data-filter='search']",
    );
    expect(field).toBeTruthy();
    field?.focus();
    await inputFilter(panel, "search", "fluss", 2);
    const after = panel.shadowRoot?.querySelector<HTMLInputElement>(
      "[data-filter='search']",
    );
    expect(after).toBe(field);
    expect(after?.selectionStart).toBe(2);
  });
});
