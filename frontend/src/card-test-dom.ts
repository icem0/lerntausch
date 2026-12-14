/**
 * The stand-ins the tests of the card element need.
 *
 * The element is a custom element, so it needs a DOM. There is no DOM in this
 * environment and no test framework that would bring one (``jsdom`` is not a
 * dependency), so the tests put a **small stand-in** in front of the global
 * ``HTMLElement``: the element needs nothing but a shadow root that remembers
 * its markup, a ``dispatchEvent`` and -- for the buttons of the parent's
 * approvals -- a way to fire a click.
 *
 * There is no browser here either, so the tests install a ``window`` with the
 * two things the card reads from it: the session storage of the PIN gate and
 * the timer of the refresh.
 *
 * The module is a test support module: nothing of the card imports it, so it
 * never reaches the built module.
 */

import type { Hass, HassDevice, HassRegistryEntity, WireState } from "./card-model";
import type { PanelDocument, PanelHass } from "./panel-model";

/** A shadow root that remembers its markup and its listeners. */
export class FakeShadowRoot {
  innerHTML = "";
  activeElement: unknown = null;
  private listeners: Record<string, Array<(event: Event) => void>> = {};

  addEventListener(type: string, listener: (event: Event) => void): void {
    (this.listeners[type] ||= []).push(listener);
  }

  querySelector(): null {
    return null;
  }

  /** Fire the input handlers with the given target. */
  input(target: unknown): void {
    const event = { type: "input", target } as unknown as Event;
    for (const listener of this.listeners.input || []) listener(event);
  }

  /** Fire the click handlers with the given target. */
  click(target: unknown): void {
    const event = { target, preventDefault: () => undefined } as unknown as Event;
    for (const listener of this.listeners.click || []) listener(event);
  }
}

/** The element base class of the card: a shadow root and the dispatched events. */
export class FakeElement {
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

/**
 * A stand-in for one of the buttons of the card.
 *
 * The element reads the data attributes through ``closest``, so the stand-in
 * answers for the selector the element asks for.
 */
export function buttonTarget(action: string, challengeId: string): HTMLElement {
  const element = {
    dataset: { action, challenge: challengeId },
    closest: (selector: string) => (selector === "[data-action]" ? element : null),
  };
  return element as unknown as HTMLElement;
}

/**
 * Run something with a ``window`` that has what the card needs from it.
 */
export async function withWindow(run: () => Promise<void>): Promise<void> {
  const scope = globalThis as unknown as { window?: unknown };
  const previous = scope.window;
  scope.window = {
    sessionStorage: {
      getItem: () => null,
      setItem: () => undefined,
    },
    setTimeout: (handler: () => void, timeout?: number) => setTimeout(handler, timeout),
    clearTimeout: (handle: number) => clearTimeout(handle),
  };
  try {
    await run();
  } finally {
    scope.window = previous;
  }
}

/** Let the promises of the card settle -- the first render is asynchronous. */
export async function settle(): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 0));
  await new Promise((resolve) => setTimeout(resolve, 0));
}

/** A `hass` object with one child, its sensor and an empty state. */
export function hassWithChild(): Hass {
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

/**
 * Fire a click on one of the buttons of the element.
 *
 * The element reads the data attributes through ``closest``, so the stand-in
 * answers for the selector the element asks for.
 */
export function clickAction(element: unknown, action: string): void {
  const root = (element as { shadowRoot?: { click?: (target: unknown) => void } })
    .shadowRoot;
  root?.click?.(buttonTarget(action, ""));
}

/** The events the card dispatched. */
export function eventsOf(card: unknown): Event[] {
  return (card as { events: Event[] }).events;
}

/**
 * A `hass` that answers the panel's read with the given document.
 *
 * The counter is what proves that the panel reads **once**: a new `hass`
 * object on every change in the home must not turn into a read per render.
 */
export function hassWithDocument(document: PanelDocument): {
  hass: PanelHass;
  reads: () => number;
  messages: () => Array<Record<string, unknown>>;
} {
  let reads = 0;
  const messages: Array<Record<string, unknown>> = [];
  const hass: PanelHass = {
    language: "en",
    callWS: async <T>(message: Record<string, unknown>): Promise<T> => {
      reads += 1;
      messages.push(message);
      return document as unknown as T;
    },
  };
  return { hass, reads: () => reads, messages: () => messages };
}

/** The markup the card rendered. */
export function markupOf(card: { shadowRoot?: { innerHTML: string } | null }): string {
  return card.shadowRoot?.innerHTML || "";
}
