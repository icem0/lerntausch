/**
 * The tests of the config panel element (AP21).
 *
 * The element is a custom element, so it needs a DOM. There is no DOM in this
 * environment (``jsdom`` is not a dependency), so the tests put the **small
 * stand-in** of ``card-test-dom.ts`` in front of the global ``HTMLElement``.
 *
 * What is checked here is what the frontend guarantees:
 *
 *  * the panel reads the document **once** -- a new ``hass`` on every change
 *    in the home must not turn into a read per render;
 *  * the panel shows the empty state to a viewer without the parent's rights;
 *  * the panel names the entry it belongs to in the command it sends.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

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

/** The document of a parent with one child. */
const parentDocument = {
  children: [{ child_id: "anna", name: "Anna", grade: 5, ha_user_id: "u-anna" }],
  tasks: [],
  rules: [],
};

describe("the config panel element (AP21)", () => {
  it("reads the document once", async () => {
    const { hass, reads } = hassWithDocument(parentDocument);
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
    const { hass } = hassWithDocument(parentDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    const markup = markupOf(panel);
    expect(markup).toContain("Anna");
    expect(markup).toContain("u-anna");
  });

  it("shows the empty state without the parent's rights", async () => {
    const { hass } = hassWithDocument({ viewer: "anna" } as unknown as PanelDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    const markup = markupOf(panel);
    expect(markup).toContain("Nothing to show");
    expect(markup).not.toContain("u-anna");
  });

  it("names the entry it belongs to in the command", async () => {
    const { hass, messages } = hassWithDocument(parentDocument);
    const panel = new LernTauschPanel();
    panel.panel = { config: { config_entry_id: "eid1" } };
    panel.hass = hass;
    await settle();
    expect(messages()[0].type).toBe("lerntausch/get_state");
    expect(messages()[0].config_entry_id).toBe("eid1");
  });

  it("reads the entry's document when the panel arrives after the hass", async () => {
    // The frontend sets the panel before the ``hass``; the other order has to
    // read the document of the entry the panel names.
    const { hass, messages } = hassWithDocument(parentDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    panel.panel = { config: { config_entry_id: "eid1" } };
    await settle();
    const last = messages()[messages().length - 1];
    expect(last.config_entry_id).toBe("eid1");
  });

  it("reads the document again when the reload is clicked", async () => {
    const { hass, reads } = hassWithDocument(parentDocument);
    const panel = new LernTauschPanel();
    panel.hass = hass;
    await settle();
    expect(reads()).toBe(1);
    clickAction(panel, "reload");
    await settle();
    expect(reads()).toBe(2);
  });

  it("shows the error of a refused command", async () => {
    const panel = new LernTauschPanel();
    panel.hass = {
      language: "en",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> => {
        throw new Error("unauthorized");
      },
    };
    await settle();
    const markup = markupOf(panel);
    expect(markup).toContain("Error");
    expect(markup).toContain("unauthorized");
  });

  it("shows the strings of Home Assistant once they have arrived", async () => {
    const { hass } = hassWithDocument(parentDocument);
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
