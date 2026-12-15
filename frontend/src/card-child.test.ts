/**
 * The tests of the resolution of the child a card speaks for (AP48/AP90).
 *
 * The card of the child is addressed by the **status sensor** of the child --
 * the entity dropdown of the editor offers the integration's own sensors, so
 * the user picks "Anna" and never types a slug (Q12, AP48).
 *
 * The child id comes out of the **entity registry**: the child device carries
 * the identifier ``(lerntausch, child_id)`` (``devices.py``), so the id is
 * exact -- no guessing. The registries are ``null`` until Home Assistant has
 * loaded them, so the resolution may not depend on them (AP49): a card whose
 * child is not known yet is a valid card that waits for the first document.
 */

import { describe, expect, it } from "vitest";

import type { HassDevice, HassRegistries, HassRegistryEntity } from "./card-model";
import {
  childIdOfEntity,
  looksLikeEntityId,
  slugify,
  statusEntities,
  statusEntityOfChild,
} from "./card-child";

/** A child with its sensor, as the integration registers them. */
interface ChildFixture {
  entityId: string;
  childId: string;
  name: string;
}

/**
 * A `hass` object whose registries are loaded.
 *
 * The child device carries the identifier `(lerntausch, child_id)`
 * (`devices.py`), and the status sensor hangs below that device.
 */
function hassWith(children: ChildFixture[]): HassRegistries {
  const entities: Record<string, HassRegistryEntity> = {};
  const devices: Record<string, HassDevice> = {};
  children.forEach((child, index) => {
    const deviceId = `device${index}`;
    devices[deviceId] = {
      id: deviceId,
      identifiers: [["lerntausch", child.childId]],
    };
    entities[child.entityId] = {
      entity_id: child.entityId,
      device_id: deviceId,
      platform: "lerntausch",
      translation_key: "status",
    };
  });
  return { entities, devices };
}

const ANNA: ChildFixture = {
  entityId: "sensor.anna_status",
  childId: "anna",
  name: "Anna",
};
const BOB: ChildFixture = {
  entityId: "sensor.bob_mustermann_status",
  childId: "bob-mustermann",
  name: "Bob Mustermann",
};

describe("the resolution of the child (AP48/AP90)", () => {
  it("resolves the child of the picked sensor through the entity registry", () => {
    expect(childIdOfEntity(hassWith([ANNA, BOB]), "sensor.anna_status")).toBe("anna");
    expect(childIdOfEntity(hassWith([ANNA, BOB]), "sensor.bob_mustermann_status")).toBe(
      "bob-mustermann",
    );
  });

  it("resolves nothing when the registries are not loaded", () => {
    expect(childIdOfEntity(undefined, "sensor.anna_status")).toBeUndefined();
    expect(childIdOfEntity({}, "sensor.anna_status")).toBeUndefined();
  });

  it("resolves nothing for an entity of another integration", () => {
    const registries = hassWith([ANNA]);
    const entities = registries.entities || {};
    entities["light.kitchen"] = { entity_id: "light.kitchen", platform: "hue" };
    registries.entities = entities;
    expect(childIdOfEntity(registries, "light.kitchen")).toBeUndefined();
  });

  it("finds the sensor of a child", () => {
    const registries = hassWith([ANNA, BOB]);
    expect(statusEntityOfChild(registries, "anna")).toBe("sensor.anna_status");
    expect(statusEntityOfChild(registries, "bob-mustermann")).toBe(
      "sensor.bob_mustermann_status",
    );
    expect(statusEntityOfChild(registries, "nobody")).toBeUndefined();
  });

  it("offers the sensors of the children in the dropdown", () => {
    const entities = statusEntities(hassWith([ANNA, BOB]));
    expect(entities).toContain("sensor.anna_status");
    expect(entities).toContain("sensor.bob_mustermann_status");
    expect(statusEntities(undefined)).toEqual([]);
  });

  it("tells an entity from a child id", () => {
    expect(looksLikeEntityId("sensor.anna_status")).toBe(true);
    expect(looksLikeEntityId("anna-mustermann")).toBe(false);
  });

  it("slugifies a name the way Home Assistant does", () => {
    expect(slugify("Bob Mustermann")).toBe("bob_mustermann");
    expect(slugify("Änna")).toBe("anna");
  });
});
