/**
 * The tests of the child resolution (AP48/AP49).
 *
 * They run the **real** resolution (`card-child.ts`), not a copy of it: the
 * question of these tests is where the mapping comes from -- the entity
 * registry, the rights-filtered view or nowhere at all -- and that question
 * only has one answer if the code under test is the code that ships.
 *
 * Run them with ``npm test`` (vitest); ``npm run check`` type-checks them
 * together with the sources.
 */

import { describe, expect, it } from "vitest";

import type { HassDevice, HassRegistries, HassRegistryEntity, WireState } from "./card-model";
import {
  childIdFromView,
  childIdOfEntity,
  looksLikeEntityId,
  resolveConfiguredChild,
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

/** The parent view: every child of the entry, with its name. */
function parentView(children: ChildFixture[]): WireState {
  return {
    children: children.map((child) => ({
      child_id: child.childId,
      name: child.name,
    })),
  };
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

describe("resolveConfiguredChild -- the entity the user picked (AP48)", () => {
  it("resolves the child of the picked sensor through the entity registry", () => {
    const resolution = resolveConfiguredChild(
      { child_entity: "sensor.anna_status" },
      undefined,
      hassWith([ANNA, BOB]),
    );
    expect(resolution.childId).toBe("anna");
    expect(resolution.entityId).toBe("sensor.anna_status");
    expect(resolution.exact).toBe(true);
  });

  it("resolves the child through the view when the registries are not loaded", () => {
    // The registries are `null` until Home Assistant has loaded them (AP49) --
    // the resolution may not depend on them.
    const resolution = resolveConfiguredChild(
      { child_entity: "sensor.bob_mustermann_status" },
      parentView([ANNA, BOB]),
      {},
    );
    expect(resolution.childId).toBe("bob-mustermann");
    expect(resolution.entityId).toBe("sensor.bob_mustermann_status");
  });

  it("takes the entity of the child when the backend names it", () => {
    // The backend may deliver the entity of a child in the view (AP48); when
    // it does, it is the authority -- no name matching needed.
    const state: WireState = {
      children: [
        { child_id: "ada", name: "Ada", entity_id: "sensor.ada_status" },
        { child_id: "bob", name: "Bob", entity_id: "sensor.bob_status" },
      ],
    };
    const resolution = resolveConfiguredChild(
      { child_entity: "sensor.bob_status" },
      state,
      {},
    );
    expect(resolution.childId).toBe("bob");
    expect(resolution.exact).toBe(true);
  });

  it("keeps the configured child id when the sensor is unknown", () => {
    // Nothing is known about the sensor yet: the child id of the
    // configuration stays the fallback -- and the card does not throw.
    const resolution = resolveConfiguredChild(
      { child_entity: "sensor.unknown_status", child_id: "anna" },
      undefined,
      {},
    );
    expect(resolution.childId).toBe("anna");
    expect(resolution.exact).toBe(false);
  });

  it("knows nothing without a sensor and without a view", () => {
    const resolution = resolveConfiguredChild({}, undefined, {});
    expect(resolution.childId).toBeUndefined();
    expect(resolution.entityId).toBeUndefined();
    expect(resolution.exact).toBe(false);
  });

  it("resolves a child id of a hand-written configuration", () => {
    // A card that was written by hand names the child directly (the old
    // configuration shape); the sensor is looked up.
    const resolution = resolveConfiguredChild(
      { child_id: "anna" },
      undefined,
      hassWith([ANNA, BOB]),
    );
    expect(resolution.childId).toBe("anna");
    expect(resolution.entityId).toBe("sensor.anna_status");
  });

  it("takes an entity id in the child id field as a sensor", () => {
    // A forgiving migration: a hand-written card that already names the
    // sensor in the child field still works.
    const resolution = resolveConfiguredChild(
      { child_id: "sensor.anna_status" },
      undefined,
      hassWith([ANNA, BOB]),
    );
    expect(resolution.childId).toBe("anna");
  });
});

describe("the entity registry mapping", () => {
  it("names the child of a sensor", () => {
    expect(childIdOfEntity(hassWith([ANNA, BOB]), "sensor.bob_mustermann_status")).toBe(
      "bob-mustermann",
    );
  });

  it("names no child of a foreign sensor", () => {
    expect(childIdOfEntity(hassWith([ANNA]), "sensor.kitchen_light")).toBeUndefined();
  });

  it("finds the sensor of a child", () => {
    expect(statusEntityOfChild(hassWith([ANNA, BOB]), "anna")).toBe("sensor.anna_status");
    expect(statusEntityOfChild(hassWith([ANNA, BOB]), "nobody")).toBeUndefined();
  });

  it("lists the sensors of the integration", () => {
    expect(statusEntities(hassWith([ANNA, BOB]))).toEqual([
      "sensor.anna_status",
      "sensor.bob_mustermann_status",
    ]);
  });

  it("lists nothing while the registries are not loaded", () => {
    expect(statusEntities({})).toEqual([]);
    expect(statusEntities(undefined)).toEqual([]);
  });
});

describe("the view mapping", () => {
  it("matches the name of the child against the sensor", () => {
    const resolved = childIdFromView(parentView([ANNA, BOB]), "sensor.anna_status");
    expect(resolved.childId).toBe("anna");
  });

  it("matches the slug of the name with dashes as well", () => {
    // The default child id is the slug of the name -- with dashes, while the
    // entity id uses underscores.
    const resolved = childIdFromView(parentView([BOB]), "sensor.bob_mustermann_status");
    expect(resolved.childId).toBe("bob-mustermann");
  });

  it("marks a name match as a guess", () => {
    // Only an exact resolution may be written into the configuration.
    expect(childIdFromView(parentView([ANNA]), "sensor.anna_status").exact).toBe(false);
  });

  it("names no child of an unknown sensor", () => {
    expect(childIdFromView(parentView([ANNA]), "sensor.somebody_else_status").childId).toBeUndefined();
  });
});

describe("the helpers", () => {
  it("tells an entity id from a child id", () => {
    expect(looksLikeEntityId("sensor.anna_status")).toBe(true);
    expect(looksLikeEntityId("anna-mustermann")).toBe(false);
  });

  it("slugifies a name the way Home Assistant does", () => {
    expect(slugify("Anna Mustermann")).toBe("anna_mustermann");
    expect(slugify("Anna Özdemir")).toBe("anna_ozdemir");
  });
});
