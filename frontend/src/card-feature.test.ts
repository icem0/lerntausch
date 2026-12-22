/**
 * The tests of the card feature (the open half of AP21).
 *
 * A card feature is a custom element, so it needs a DOM. There is no DOM in
 * this environment and no test framework that would bring one (``jsdom`` is
 * not a dependency), so the tests put the **small stand-in** of
 * ``card-test-dom.ts`` in front of the global ``HTMLElement`` before the
 * module is imported.
 *
 * What is checked here:
 *
 * - the feature is offered for a card that is about a LernTausch status
 *   sensor and for no other card,
 * - it shows the progress of the child -- the phase, the attempts and the due
 *   window -- and nothing for an entity that is not a status sensor,
 * - it renders **once** for a change that does not show anything new (the
 *   render discipline of rule 7).
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import type { Hass } from "./card-model";
import { FakeElement, markupOf, settle } from "./card-test-dom";

// The element has to exist before the module that extends it is imported.
(globalThis as unknown as { HTMLElement: unknown }).HTMLElement = FakeElement;

const { FEATURE_TYPE, LernTauschProgressFeature, isProgressSupported } = await import(
  "./card-feature"
);

const STATUS_ATTRIBUTES = {
  phase: "offered",
  locked: false,
  challenge_issued_at: "2026-12-14T15:00:00+01:00",
  challenge_due_at: "2026-12-14T15:30:00+01:00",
  challenge_expiry_minutes: 30,
  attempts_used: 1,
  max_attempts: 2,
  expired: false,
};

function hassWithStates(): Hass {
  return {
    states: {
      "sensor.anna_status": { state: "offered", attributes: STATUS_ATTRIBUTES },
      "light.kitchen": { state: "on", attributes: { brightness: 120 } },
    },
    language: "en",
    callWS: async <T>(_message: Record<string, unknown>): Promise<T> =>
      ({}) as unknown as T,
  };
}

describe("the card feature (AP21)", () => {
  it("has the tag the card expects", () => {
    expect(FEATURE_TYPE).toBe("lerntausch-progress");
  });

  it("is offered for a status sensor and for no other entity", () => {
    const hass = hassWithStates();
    expect(
      isProgressSupported(hass, { entity_id: "sensor.anna_status" }),
    ).toBe(true);
    expect(isProgressSupported(hass, { entity_id: "light.kitchen" })).toBe(false);
    expect(isProgressSupported(hass, {})).toBe(false);
    expect(isProgressSupported(undefined, { entity_id: "sensor.anna_status" })).toBe(
      false,
    );
  });

  it("shows the progress of the child", async () => {
    const feature = new LernTauschProgressFeature();
    feature.setConfig({ type: `custom:${FEATURE_TYPE}` });
    feature.hass = hassWithStates();
    feature.context = { entity_id: "sensor.anna_status" };
    await settle();
    const markup = markupOf(feature);
    expect(markup).toContain("Challenge open");
    // One attempt used: the child is on the second of the two.
    expect(markup).toContain("2/2");
    expect(markup).toContain("Due");
  });

  it("counts the attempt the child is on", async () => {
    const feature = new LernTauschProgressFeature();
    feature.setConfig({ type: `custom:${FEATURE_TYPE}` });
    const hass = hassWithStates();
    hass.states["sensor.anna_status"] = {
      state: "offered",
      attributes: { ...STATUS_ATTRIBUTES, attempts_used: 0 },
    };
    feature.hass = hass;
    feature.context = { entity_id: "sensor.anna_status" };
    await settle();
    // A fresh task: the first attempt of the two is open.
    expect(markupOf(feature)).toContain("1/2");
  });

  it("shows nothing for an entity that is not a status sensor", async () => {
    const feature = new LernTauschProgressFeature();
    feature.setConfig({ type: `custom:${FEATURE_TYPE}` });
    feature.hass = hassWithStates();
    feature.context = { entity_id: "light.kitchen" };
    await settle();
    expect(markupOf(feature)).toBe("");
  });

  it("shows nothing without a context", async () => {
    const feature = new LernTauschProgressFeature();
    feature.setConfig({ type: `custom:${FEATURE_TYPE}` });
    feature.hass = hassWithStates();
    await settle();
    expect(markupOf(feature)).toBe("");
  });

  it("refuses a broken configuration", () => {
    const feature = new LernTauschProgressFeature();
    expect(() => feature.setConfig(undefined as unknown as { type: string })).toThrow();
  });

  it("renders once for a change that shows nothing new", async () => {
    const feature = new LernTauschProgressFeature();
    feature.setConfig({ type: `custom:${FEATURE_TYPE}` });
    const hass = hassWithStates();
    feature.hass = hass;
    feature.context = { entity_id: "sensor.anna_status" };
    await settle();
    const first = markupOf(feature);
    expect(first).not.toBe("");
    // A new `hass` object with the same facts must not render again.
    feature.hass = { ...hass };
    await settle();
    expect(markupOf(feature)).toBe(first);
  });
});
