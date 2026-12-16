/**
 * The tests of the **card suggestions** of the entity picker: a LernTausch
 * sensor offers the real cards, set to the right child; a foreign entity
 * gets nothing.
 */

import { describe, expect, it } from "vitest";

import type { HassRegistries } from "../card-model";
import { childCardSuggestion, parentCardSuggestion, statusEntityOf } from "./entity-suggestions";

const hass = {
  language: "de",
  entities: {
    "sensor.familie_anna_status": {
      entity_id: "sensor.familie_anna_status",
      platform: "lerntausch",
      translation_key: "status",
      device_id: "d-anna",
    },
    "sensor.familie_anna_mathe_woche": {
      entity_id: "sensor.familie_anna_mathe_woche",
      platform: "lerntausch",
      translation_key: "exercise",
      device_id: "d-anna",
    },
    "sensor.familie_offene_freigaben": {
      entity_id: "sensor.familie_offene_freigaben",
      platform: "lerntausch",
      device_id: "d-entry",
    },
    "light.kueche": { entity_id: "light.kueche", platform: "hue", device_id: "d-anna" },
  },
  devices: { "d-anna": { name: "Anna" }, "d-entry": { name: "Familie" } },
} as unknown as HassRegistries & { language: string };

describe("entity suggestions", () => {
  it("offers the child card of the child the status sensor belongs to", () => {
    expect(childCardSuggestion(hass, "sensor.familie_anna_status", "lerntausch-child-card")).toEqual([
      {
        label: "Anna",
        config: { type: "custom:lerntausch-child-card", child_entity: "sensor.familie_anna_status" },
      },
    ]);
  });

  it("finds the child of an exercise sensor by its device", () => {
    expect(statusEntityOf(hass, "sensor.familie_anna_mathe_woche")).toBe("sensor.familie_anna_status");
  });

  it("offers no child card for an entity without child", () => {
    expect(childCardSuggestion(hass, "sensor.familie_offene_freigaben", "x")).toBeNull();
  });

  it("offers the parent card for any LernTausch entity", () => {
    expect(parentCardSuggestion(hass, "sensor.familie_offene_freigaben", "lerntausch-parent-card")).toEqual([
      { config: { type: "custom:lerntausch-parent-card" } },
    ]);
  });

  it("stays silent for foreign entities", () => {
    expect(childCardSuggestion(hass, "light.kueche", "x")).toBeNull();
    expect(parentCardSuggestion(hass, "light.kueche", "x")).toBeNull();
    expect(parentCardSuggestion(undefined, "light.kueche", "x")).toBeNull();
  });
});
