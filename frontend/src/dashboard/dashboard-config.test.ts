/**
 * The tests of the configuration surface of the two cards (AP89/AP92).
 *
 * The card of the child is addressed by the **status sensor** of the child:
 * the editor offers the integration's own sensors, so the user picks "Anna"
 * and never types a slug (Q12, AP48). The card of the parent needs **no**
 * selection -- it shows every child.
 */

import { describe, expect, it } from "vitest";

import type { HassRegistries } from "../card-model";
import {
  childCardForm,
  configLabel,
  germanBrowser,
  parentCardForm,
  pickerDescription,
  stubConfig,
} from "./dashboard-config";

/** A `hass` whose registries know two children. */
function hassWith(): HassRegistries {
  return {
    entities: {
      "sensor.anna_status": {
        entity_id: "sensor.anna_status",
        platform: "lerntausch",
        translation_key: "status",
      },
      "sensor.ben_status": {
        entity_id: "sensor.ben_status",
        platform: "lerntausch",
        translation_key: "status",
      },
    },
  };
}

describe("the configuration of the cards (AP89/AP92)", () => {
  it("offers the child as a dropdown of the own sensors", () => {
    const form = childCardForm();
    const schema = form.schema as Array<{ name: string; selector?: unknown }>;
    const child = schema.find((one) => one.name === "child_entity");
    expect(child).toBeTruthy();
    expect(JSON.stringify(child?.selector)).toContain("integration");
  });

  it("asks the parent card for nothing", () => {
    const form = parentCardForm();
    const schema = form.schema as Array<{ name: string }>;
    expect(schema.map((one) => one.name)).not.toContain("child_entity");
  });

  it("labels the fields in the language of the browser", () => {
    expect(configLabel("child_entity", true)).toBe("Kind");
    expect(configLabel("child_entity", false)).toBe("Child");
    expect(configLabel("unknown", false)).toBe("unknown");
    expect(typeof germanBrowser()).toBe("boolean");
  });

  it("fills the stub configuration only with one child", () => {
    expect(stubConfig(hassWith())).toEqual({});
    expect(
      stubConfig({
        entities: {
          "sensor.anna_status": {
            entity_id: "sensor.anna_status",
            platform: "lerntausch",
            translation_key: "status",
          },
        },
      }),
    ).toEqual({ child_entity: "sensor.anna_status" });
    expect(stubConfig(undefined)).toEqual({});
  });

  it("describes the card in the picker", () => {
    expect(pickerDescription("de")).toContain("Level");
    expect(pickerDescription("en")).toContain("Level");
  });
});
