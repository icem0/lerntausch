/**
 * The tests of the card element (AP49).
 *
 * The element is a custom element, so it needs a DOM. There is no DOM in this
 * environment and no test framework that would bring one (``jsdom`` is not a
 * dependency), so the tests put a **small stand-in** in front of the global
 * ``HTMLElement`` before the module is imported: the element needs nothing
 * but a shadow root that remembers its markup and a ``dispatchEvent``.
 *
 * What is checked here is the behaviour the audit complained about: a
 * ``setConfig`` that throws while the registries are still loading shows an
 * **error card** instead of a usable card.
 *
 * Run them with ``npm test`` (vitest).
 */

import { describe, expect, it } from "vitest";

import type { Hass, HassDevice, HassRegistryEntity, WireState } from "./card-model";

/** A shadow root that only remembers the markup it was given. */
class FakeShadowRoot {
  innerHTML = "";
  activeElement: unknown = null;
  addEventListener(): void {
    // The card registers its handlers here; the tests do not fire events.
  }
  querySelector(): null {
    return null;
  }
}

/** The element base class of the card: a shadow root and the dispatched events. */
class FakeElement {
  shadowRoot: FakeShadowRoot | null = null;
  events: Event[] = [];

  attachShadow(): FakeShadowRoot {
    this.shadowRoot = new FakeShadowRoot();
    return this.shadowRoot;
  }

  addEventListener(): void {
    // The card registers its handlers on the shadow root.
  }

  dispatchEvent(event: Event): boolean {
    this.events.push(event);
    return true;
  }
}

// The element has to exist before the module that extends it is imported.
(globalThis as unknown as { HTMLElement: unknown }).HTMLElement = FakeElement;

const { LernTauschCardsCard } = await import("./lerntausch-cards");

/** A `hass` object with one child, its sensor and an empty state. */
function hassWithChild(): Hass {
  const entities: Record<string, HassRegistryEntity> = {
    "sensor.anna_status": {
      entity_id: "sensor.anna_status",
      device_id: "device0",
      platform: "lerntausch",
      translation_key: "status",
    },
  };
  const devices: Record<string, HassDevice> = {
    device0: { id: "device0", identifiers: [["lerntausch", "anna"]] },
  };
  const document: WireState = {
    children: [{ child_id: "anna", name: "Anna" }],
    challenges: [],
    results: [],
  };
  return {
    states: {},
    entities,
    devices,
    language: "en",
    callWS: async <T>(_message: Record<string, unknown>): Promise<T> =>
      document as unknown as T,
    connection: {
      subscribeMessage: async () => () => undefined,
    },
  };
}

/** Let the promises of the card settle -- the first render is asynchronous. */
async function settle(): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 0));
  await new Promise((resolve) => setTimeout(resolve, 0));
}

/** The events the card dispatched. */
function eventsOf(card: InstanceType<typeof LernTauschCardsCard>): Event[] {
  return (card as unknown as { events: Event[] }).events;
}

describe("the card element (AP49)", () => {
  it("does not throw when the child is not known", () => {
    // The registries are `null` until Home Assistant loaded them; a card that
    // throws in that moment is an error card instead of a card.
    const card = new LernTauschCardsCard();
    expect(() => card.setConfig({})).not.toThrow();
    expect(() => card.setConfig({ child_entity: "sensor.unknown_status" })).not.toThrow();
  });

  it("shows an empty but valid state without a child", async () => {
    const card = new LernTauschCardsCard();
    card.setConfig({});
    card.hass = hassWithChild();
    await settle();
    const markup = card.shadowRoot?.innerHTML || "";
    expect(markup).toContain("No LernTausch child found");
  });

  it("does not throw when the registries are not loaded yet", async () => {
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status" });
    // No registries, no view: the card simply has no child for the moment.
    card.hass = {
      states: {},
      language: "en",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> =>
        ({}) as unknown as T,
    };
    await settle();
    expect(card.shadowRoot?.innerHTML).toContain("ha-card");
  });

  it("reads the phase of the picked sensor without the device registry", async () => {
    // The resolution may not depend on `hass.devices`/`hass.entities`: they
    // are `null` until Home Assistant loaded them, and the card has to work
    // in that moment (AP49).
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status" });
    card.hass = {
      states: {
        "sensor.anna_status": { state: "idle", attributes: { locked: false } },
      },
      language: "en",
      callWS: async <T>(_message: Record<string, unknown>): Promise<T> =>
        ({}) as unknown as T,
    };
    await settle();
    expect(card.shadowRoot?.innerHTML).toContain("Ready");
  });

  it("resolves the child of the picked sensor and writes it into the configuration", async () => {
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status" });
    card.hass = hassWithChild();
    await settle();
    const changed = eventsOf(card).filter((event) => event.type === "config-changed");
    expect(changed.length).toBe(1);
    const detail = (changed[0] as CustomEvent).detail as { config: { child_id?: string } };
    expect(detail.config.child_id).toBe("anna");
  });

  it("lets the child view win over the configured child (AP47)", async () => {
    // The child view names its own child; the configuration may not take that
    // child away from the card.
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status" });
    const hass = hassWithChild();
    hass.callWS = async <T>(_message: Record<string, unknown>): Promise<T> =>
      ({
        viewer: "bob",
        status: { child_name: "Bob" },
        open_challenges: [],
      }) as unknown as T;
    card.hass = hass;
    await settle();
    const markup = card.shadowRoot?.innerHTML || "";
    expect(markup).toContain("Bob");
    expect(markup).not.toContain("Anna");
  });
});

describe("the language of the card (AP52)", () => {
  it("shows the strings of Home Assistant once they have arrived", async () => {
    const card = new LernTauschCardsCard();
    card.setConfig({});
    const hass = hassWithChild();
    hass.loadBackendTranslation = async () => (key: string) =>
      key.endsWith(".options.no_child") ? "Nichts gefunden (HA)." : "";
    card.hass = hass;
    await settle();
    const markup = card.shadowRoot?.innerHTML || "";
    expect(markup).toContain("Nichts gefunden (HA).");
  });

  it("shows the fallback while the translations are still loading", async () => {
    const card = new LernTauschCardsCard();
    card.setConfig({});
    const hass = hassWithChild();
    // The load never resolves: the card must still show its fallback.
    hass.loadBackendTranslation = () => new Promise(() => undefined);
    card.hass = hass;
    await settle();
    const markup = card.shadowRoot?.innerHTML || "";
    expect(markup).toContain("No LernTausch child found");
  });
});

describe("the PIN gate (AP41)", () => {
  /** A `hass` that counts how often the state was read. */
  function hassWithCounter(): { hass: Hass; reads: () => number } {
    let reads = 0;
    const base = hassWithChild();
    const hass: Hass = {
      ...base,
      callWS: async <T>(message: Record<string, unknown>): Promise<T> => {
        reads += 1;
        return base.callWS<T>(message);
      },
    };
    return { hass, reads: () => reads };
  }

  it("reads nothing while the card is locked", async () => {
    const { hass, reads } = hassWithCounter();
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status", pin: "1234" });
    card.hass = hass;
    await settle();
    expect(reads()).toBe(0);
  });

  it("reads the state after the PIN was entered", async () => {
    // The browser remembers the unlock in the session storage; without it the
    // gate stays closed, so the test brings one.
    const store = new Map<string, string>();
    const scope = globalThis as unknown as { window?: unknown };
    const previous = scope.window;
    scope.window = {
      sessionStorage: {
        getItem: (key: string) => store.get(key) ?? null,
        setItem: (key: string, value: string) => {
          store.set(key, value);
        },
      },
    };
    try {
      const { hass, reads } = hassWithCounter();
      const card = new LernTauschCardsCard();
      card.setConfig({ child_entity: "sensor.anna_status", pin: "1234" });
      card.hass = hass;
      await settle();
      expect(reads()).toBe(0);
      const unlocked = (card as unknown as {
        _unlock: (pin: string) => void;
      })._unlock.bind(card);
      unlocked("1234");
      await settle();
      expect(reads()).toBeGreaterThan(0);
    } finally {
      scope.window = previous;
    }
  });

  it("keeps the gate closed without a session storage", async () => {
    // Without a session storage the unlock cannot be remembered -- the card
    // stays locked, and that is the safe direction.
    const { hass, reads } = hassWithCounter();
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status", pin: "1234" });
    card.hass = hass;
    await settle();
    expect(reads()).toBe(0);
  });

  it("says what the PIN is", async () => {
    const { hass } = hassWithCounter();
    const card = new LernTauschCardsCard();
    card.setConfig({ child_entity: "sensor.anna_status", pin: "1234" });
    card.hass = hass;
    await settle();
    const html = (card as unknown as { shadowRoot: { innerHTML: string } }).shadowRoot
      .innerHTML;
    expect(html).toContain("display guard only");
  });
});
