/**
 * The PIN gate of the card (AP41/AP50).
 *
 * The PIN is a **card-level** gate (WORKINGPLAN Q7): it compares what the user
 * types with the card's own ``pin`` option and never touches the WebSocket
 * identity. The helpers live here because the gate is a relation of its own --
 * the card and the session storage -- and not a part of the lifecycle.
 */

import type { CardConfig } from "./card-model";

/**
 * The key the gate is stored under.
 *
 * It is built from the **configured** child (AP50), so the unlock is read back
 * under the key it was written under.
 */
export function pinKey(config: CardConfig | undefined): string {
  const scope = config?.child_entity || config?.child_id || "unknown";
  return `lerntausch-pin-${scope}`;
}

/**
 * Whether the gate is open for this configuration.
 *
 * A card without a PIN is open. Without a session storage the unlock cannot
 * be remembered, so the gate stays closed -- that is the safe direction.
 */
export function pinUnlocked(config: CardConfig | undefined): boolean {
  if (!config?.pin) return true;
  try {
    return window.sessionStorage.getItem(pinKey(config)) === "1";
  } catch {
    return false;
  }
}

/**
 * Remember that the gate was opened for this configuration.
 *
 * The key is built from the **configured** child (AP50), so the unlock is read
 * back under the key it was written under.
 */
export function rememberUnlock(config: CardConfig | undefined): void {
  try {
    window.sessionStorage.setItem(pinKey(config), "1");
  } catch {
    // Private mode: the gate still unlocks for this element's lifetime.
  }
}
