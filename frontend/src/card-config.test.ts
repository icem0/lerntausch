/**
 * The tests of the configuration surface of the card (AP48/AP49/AP50).
 *
 * The editor form, the stub configuration and the PIN key are the three
 * places where the audit found something that a user runs into: a free-text
 * id, a card that throws and a PIN that is asked again after every reload.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import type { HassDevice, HassRegistries, HassRegistryEntity } from "./card-model";
import { configForm, normalizeCardConfig, pinKey, stubConfig } from "./card-config";

/** A `hass` object with the given number of LernTausch status sensors. */
function hassWithSensors(entityIds: string[]): HassRegistries {
  const entities: Record<string, HassRegistryEntity> = {};
  const devices: Record<string, HassDevice> = {};
  entityIds.forEach((entityId, index) => {
    const deviceId = `device${index}`;
    devices[deviceId] = { id: deviceId, identifiers: [["lerntausch", `child${index}`]] };
    entities[entityId] = {
      entity_id: entityId,
      device_id: deviceId,
      platform: "lerntausch",
      translation_key: "status",
    };
  });
  return { entities, devices };
}

/** The schema of the editor form, as the tests want to read it. */
function schemaOf(form: Record<string, unknown>): Array<Record<string, unknown>> {
  return form.schema as Array<Record<string, unknown>>;
}

describe("the editor form (AP48)", () => {
  it("offers a dropdown of the integration's own sensors", () => {
    const schema = schemaOf(configForm(false));
    const field = schema[0];
    expect(field.name).toBe("child_entity");
    expect(field.required).toBe(true);
    expect(field.selector).toEqual({
      entity: { filter: { integration: "lerntausch", domain: "sensor" } },
    });
  });

  it("asks for no typed id any more", () => {
    // The slug of a child is not something a user can know (Q12).
    const names = schemaOf(configForm(false)).map((field) => field.name);
    expect(names).not.toContain("child_id");
    expect(names).toEqual(["child_entity", "pin", "title"]);
  });

  it("labels the field in both languages", () => {
    const german = configForm(true).computeLabel as (schema: { name: string }) => string;
    const english = configForm(false).computeLabel as (schema: { name: string }) => string;
    expect(german({ name: "child_entity" })).toBe("Kind");
    expect(english({ name: "child_entity" })).toBe("Child");
  });
});

describe("the stub configuration (AP48)", () => {
  it("fills the sensor of the only child", () => {
    expect(stubConfig(hassWithSensors(["sensor.anna_status"]))).toEqual({
      child_entity: "sensor.anna_status",
    });
  });

  it("asks the user when there is more than one child", () => {
    // A guess would show the wrong child -- the dropdown asks instead.
    expect(stubConfig(hassWithSensors(["sensor.anna_status", "sensor.bob_status"]))).toEqual({});
  });

  it("asks the user when there is no child at all", () => {
    expect(stubConfig(hassWithSensors([]))).toEqual({});
    expect(stubConfig(undefined)).toEqual({});
  });
});

describe("the normalisation of a configuration (AP49)", () => {
  it("accepts a configuration without a child", () => {
    // A card whose child is not known *yet* is a valid card: the registries
    // are loaded asynchronously, and a card that throws until they are there
    // is the race the audit found.
    expect(normalizeCardConfig({})).toEqual({
      child_entity: undefined,
      child_id: undefined,
      pin: undefined,
      title: undefined,
    });
  });

  it("accepts a configuration with an unknown sensor", () => {
    expect(normalizeCardConfig({ child_entity: "sensor.gone_status" }).child_entity).toBe(
      "sensor.gone_status",
    );
  });

  it("trims the values", () => {
    expect(normalizeCardConfig({ child_entity: "  sensor.anna_status  " }).child_entity).toBe(
      "sensor.anna_status",
    );
  });

  it("refuses a broken configuration", () => {
    expect(() => normalizeCardConfig(null)).toThrow();
    expect(() => normalizeCardConfig({ child_entity: 42 })).toThrow();
  });

  it("takes the configuration out of a wrapper", () => {
    // Should Home Assistant ever hand the detail of the `config-changed`
    // event to the card instead of the configuration itself, the card keeps
    // its child.
    expect(
      normalizeCardConfig({ config: { child_entity: "sensor.anna_status" } }).child_entity,
    ).toBe("sensor.anna_status");
  });
});

describe("the PIN key (AP50)", () => {
  it("is built from the configured child, never from a guessed one", () => {
    // The unlock is written under this key and read under it again: a key
    // that changes with the registries would ask for the PIN after every
    // reload.
    expect(pinKey({ child_entity: "sensor.anna_status" })).toBe(
      "lerntausch-pin-sensor.anna_status",
    );
    expect(pinKey({ child_id: "anna" })).toBe("lerntausch-pin-anna");
  });

  it("falls back to a fixed scope when nothing is configured", () => {
    expect(pinKey({})).toBe("lerntausch-pin-unknown");
    expect(pinKey(undefined)).toBe("lerntausch-pin-unknown");
  });
});
