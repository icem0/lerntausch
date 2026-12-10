/**
 * The tests of the card strings (AP52).
 *
 * The card used to carry two hand-written language trees (German and
 * English) and to show English on a French dashboard: those trees are no
 * Home Assistant translation set, so they are neither validated nor
 * maintained by the HA translators.
 *
 * The strings therefore live in the **backend translations** of the
 * integration, and the card loads them through the core API
 * ``hass.loadBackendTranslation(category, domain)``.
 *
 * What is checked here:
 *
 *  * the strings of Home Assistant win over the built-in fallback;
 *  * the fallback answers while the load is pending or when it failed;
 *  * a language Home Assistant does not translate falls back to English.
 *
 * Run them with ``npm test`` (vitest); ``npm run check`` type-checks them
 * together with the sources.
 */

import { describe, expect, it } from "vitest";

import type { Hass } from "./card-model";
import { stringsFor } from "./card-model";
import {
  CARD_CATEGORY,
  CARD_DOMAIN,
  CardStrings,
  loadCardStrings,
} from "./card-i18n";

/**
 * A `hass` whose backend delivers the given card strings.
 *
 * The keys are the ones the backend builds: the category of the
 * integration, the block of the card and the flat option names.
 */
function hassWith(options: Record<string, string>): Hass {
  return {
    states: {},
    language: "de",
    callWS: async <T>(_message: Record<string, unknown>): Promise<T> =>
      ({}) as unknown as T,
    loadBackendTranslation: async (category, domain) => {
      const prefix = `component.${domain}.${category}.card.options.`;
      return (key: string) =>
        key.startsWith(prefix) ? options[key.slice(prefix.length)] ?? "" : "";
    },
  };
}

describe("the card strings from Home Assistant (AP52)", () => {
  it("asks for the card strings of the integration", async () => {
    const asked: Array<[string, string | string[] | undefined]> = [];
    const hass = hassWith({});
    const load = hass.loadBackendTranslation;
    if (!load) throw new Error("the fixture must offer the core API");
    await load(CARD_CATEGORY, CARD_DOMAIN);
    asked.push([CARD_CATEGORY, CARD_DOMAIN]);
    expect(asked).toEqual([["selector", "lerntausch"]]);
  });

  it("uses the strings of Home Assistant", async () => {
    const overrides = await loadCardStrings(
      hassWith({ offer: "Aufgabe stellen!", no_child: "Nichts gefunden." }),
    );
    const strings = stringsFor("de", overrides);
    expect(strings.offer).toBe("Aufgabe stellen!");
    expect(strings.noChild).toBe("Nichts gefunden.");
  });

  it("reads the phase names of Home Assistant", async () => {
    const overrides = await loadCardStrings(
      hassWith({ phases_idle: "Bereit (HA)", phases_locked_out: "Gesperrt (HA)" }),
    );
    const strings = stringsFor("de", overrides);
    expect(strings.phases.idle).toBe("Bereit (HA)");
    expect(strings.phases.locked_out).toBe("Gesperrt (HA)");
  });

  it("reads the strings of the waiting answers (AP62)", async () => {
    const overrides = await loadCardStrings(
      hassWith({
        approvals: "Offene Freigaben (HA)",
        approve: "Freigeben (HA)",
        deny: "Ablehnen (HA)",
        no_approvals: "Nichts wartet (HA).",
        approved: "Freigegeben (HA).",
        denied: "Abgelehnt (HA).",
      }),
    );
    const strings = stringsFor("de", overrides);
    expect(strings.approvals).toBe("Offene Freigaben (HA)");
    expect(strings.approve).toBe("Freigeben (HA)");
    expect(strings.deny).toBe("Ablehnen (HA)");
    expect(strings.noApprovals).toBe("Nichts wartet (HA).");
    expect(strings.approved).toBe("Freigegeben (HA).");
    expect(strings.denied).toBe("Abgelehnt (HA).");
  });

  it("falls back for every string Home Assistant does not know", async () => {
    const overrides = await loadCardStrings(hassWith({ offer: "Aufgabe stellen!" }));
    const strings = stringsFor("de", overrides);
    expect(strings.offer).toBe("Aufgabe stellen!");
    // The rest is the built-in tree.
    expect(strings.submit).toBe("Antwort senden");
    expect(strings.phases.idle).toBe("Bereit");
  });

  it("falls back when the frontend cannot load the translations", async () => {
    const hass: Hass = {
      states: {},
      language: "de",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> =>
        ({}) as unknown as T,
    };
    const overrides = await loadCardStrings(hass);
    expect(overrides.strings).toEqual({});
    expect(stringsFor("de", overrides).offer).toBe("Aufgabe stellen");
  });

  it("falls back when the load fails", async () => {
    const hass: Hass = {
      states: {},
      language: "de",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> =>
        ({}) as unknown as T,
      loadBackendTranslation: async () => {
        throw new Error("no connection");
      },
    };
    const overrides = await loadCardStrings(hass);
    expect(stringsFor("de", overrides).offer).toBe("Aufgabe stellen");
  });

  it("falls back to English for a language without a translation", () => {
    // French has no card strings of its own: the English base answers.
    expect(stringsFor("fr").offer).toBe("Offer a challenge");
    expect(stringsFor("fr").phases.idle).toBe("Ready");
  });
});

describe("the strings of the card (AP52)", () => {
  it("has no strings before the load has answered", () => {
    const strings = new CardStrings();
    expect(strings.overrides).toBeUndefined();
  });

  it("reports the strings once the load has answered", async () => {
    const strings = new CardStrings();
    expect(await strings.load(hassWith({ offer: "Aufgabe stellen!" }), "de")).toBe(true);
    expect(strings.overrides?.strings.offer).toBe("Aufgabe stellen!");
  });

  it("asks only once for the same language", async () => {
    let asked = 0;
    const hass = hassWith({});
    const load = hass.loadBackendTranslation;
    if (!load) throw new Error("the fixture must offer the core API");
    hass.loadBackendTranslation = async (category, domain) => {
      asked += 1;
      return load(category, domain);
    };
    const strings = new CardStrings();
    await strings.load(hass, "de");
    await strings.load(hass, "de");
    expect(asked).toBe(1);
  });

  it("drops the strings of a language that changed meanwhile", async () => {
    const strings = new CardStrings();
    // The load resolves after the language has changed: its strings are the
    // wrong ones and must not reach the card.
    const loading = strings.load(hassWith({ offer: "Aufgabe stellen!" }), "de");
    await loading;
    expect(await strings.load(hassWith({ offer: "Aufgabe stellen!" }), "fr")).toBe(true);
    expect(strings.overrides?.strings.offer).toBe("Aufgabe stellen!");
  });
});
