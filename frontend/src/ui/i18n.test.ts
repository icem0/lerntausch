/**
 * The tests of the texts of the dashboard (AP89).
 *
 * The texts of the cards live in the **backend translations** of the
 * integration and are loaded through the core API
 * ``hass.loadBackendTranslation(category, domain)``. What is checked here:
 *
 *  * the strings of Home Assistant win over the built-in fallback;
 *  * the fallback answers while the load is pending or when it failed;
 *  * a language Home Assistant does not translate falls back to English;
 *  * every phase of the rotation has a text -- including the two the old
 *    card forgot (``awaiting_approval`` and ``denied``, B3).
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import type { Hass } from "../card-model";
import {
  CARD_CATEGORY,
  CARD_DOMAIN,
  PHASE_NAMES,
  STRING_NAMES,
  cardKey,
  loadDashboardText,
  textFor,
} from "./i18n";

/**
 * A `hass` whose backend delivers the given card strings.
 *
 * The keys are the ones the backend builds: the category of the
 * integration, the block of the card and the flat option names.
 */
function hassWith(options: Record<string, string>): Hass {
  return {
    states: {},
    language: "en",
    callWS: async <T>(_message: Record<string, unknown>): Promise<T> =>
      ({}) as unknown as T,
    loadBackendTranslation: async (category: string, domain?: string | string[]) => {
      expect(category).toBe(CARD_CATEGORY);
      expect(domain).toBe(CARD_DOMAIN);
      return (key: string) => {
        const name = key.split(".").pop() || "";
        return options[name] || "";
      };
    },
  };
}

describe("the texts of the dashboard (AP89)", () => {
  it("falls back to the built-in trees", () => {
    expect(textFor("de").strings.manageExercises).toBe("Übungen verwalten");
    expect(textFor("en").strings.manageExercises).toBe("Manage exercises");
    // A language the fallback does not know answers in English.
    expect(textFor("fr").strings.manageExercises).toBe("Manage exercises");
  });

  it("lets the strings of Home Assistant win", () => {
    const text = textFor("de", { strings: { manageExercises: "Aufgabe!" } });
    expect(text.strings.manageExercises).toBe("Aufgabe!");
    // The rest keeps the fallback.
    expect(text.strings.submit).toBe("Antwort senden");
  });

  it("names every phase of the rotation", () => {
    const phases = textFor("de").phases;
    for (const phase of Object.keys(PHASE_NAMES)) {
      expect(phases[phase as keyof typeof phases]).toBeTruthy();
    }
    expect(phases.awaiting_approval).toBe("Wartet auf Freigabe");
    expect(phases.denied).toBe("Abgelehnt");
  });

  it("loads the texts from the backend translations", async () => {
    const overrides = await loadDashboardText(
      hassWith({ manage_exercises: "Aufgabe!", phases_idle: "Bereit!" }),
    );
    expect(overrides.strings?.manageExercises).toBe("Aufgabe!");
    expect(overrides.phases?.idle).toBe("Bereit!");
  });

  it("keeps the fallback when the backend fails", async () => {
    const hass: Hass = {
      states: {},
      language: "en",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> =>
        ({}) as unknown as T,
      loadBackendTranslation: async () => {
        throw new Error("no translations");
      },
    };
    const overrides = await loadDashboardText(hass);
    expect(overrides.strings?.manageExercises).toBeUndefined();
    expect(textFor("en", overrides).strings.manageExercises).toBe("Manage exercises");
  });

  it("keeps the fallback without the API of Home Assistant", async () => {
    const overrides = await loadDashboardText({
      states: {},
      language: "en",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> =>
        ({}) as unknown as T,
    });
    expect(overrides.strings?.manageExercises).toBeUndefined();
  });

  it("asks for every string of the card", () => {
    const names = Object.values(STRING_NAMES);
    expect(names.length).toBeGreaterThan(40);
    expect(new Set(names).size).toBe(names.length);
    expect(cardKey("offer")).toBe(
      "component.lerntausch.selector.card.options.offer",
    );
  });
});
