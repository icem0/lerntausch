// @vitest-environment happy-dom
/**
 * The tests of the **editor of the card of the child**.
 *
 * The editor lists the children by name and starts with "automatic"; a
 * configuration that names an entity that does not exist says so.
 */

import { describe, expect, it } from "vitest";

import type { Hass } from "../card-model";
import { CHILD_CARD_EDITOR, LernTauschChildCardEditor } from "./child-card-editor";

if (!customElements.get(CHILD_CARD_EDITOR)) {
  customElements.define(CHILD_CARD_EDITOR, LernTauschChildCardEditor);
}

const hass = {
  states: {},
  language: "de",
  callWS: async () => undefined,
  entities: {
    "sensor.familie_anna_status": {
      entity_id: "sensor.familie_anna_status",
      platform: "lerntausch",
      translation_key: "status",
      device_id: "d-anna",
    },
  },
  devices: { "d-anna": { name: "Anna" } },
} as unknown as Hass;

async function editor(config: Record<string, unknown>): Promise<LernTauschChildCardEditor> {
  const element = document.createElement(CHILD_CARD_EDITOR) as LernTauschChildCardEditor;
  element.hass = hass;
  element.setConfig(config);
  document.body.append(element);
  await element.updateComplete;
  return element;
}

describe("the editor of the child card", () => {
  it("lists automatic and the children by name", async () => {
    const element = await editor({ type: "custom:lerntausch-child-card" });
    const options = [...element.shadowRoot!.querySelectorAll("option")].map((one) =>
      one.textContent?.trim(),
    );
    expect(options).toEqual(["Automatisch (das angemeldete Kind)", "Anna"]);
    element.remove();
  });

  it("writes the status sensor of the chosen child", async () => {
    const element = await editor({ type: "custom:lerntausch-child-card" });
    const seen: unknown[] = [];
    element.addEventListener("config-changed", (event) =>
      seen.push((event as CustomEvent).detail.config),
    );
    const select = element.shadowRoot!.querySelector("select")!;
    select.value = "sensor.familie_anna_status";
    select.dispatchEvent(new Event("change"));
    expect(seen).toEqual([
      { type: "custom:lerntausch-child-card", child_entity: "sensor.familie_anna_status" },
    ]);
    element.remove();
  });

  it("says when the configured entity does not exist", async () => {
    const element = await editor({ child_entity: "sensor.anna_status" });
    expect(element.shadowRoot!.textContent).toContain("Diese Entität gibt es nicht");
    element.remove();
  });
});
