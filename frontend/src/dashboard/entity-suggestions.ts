/**
 * The **card suggestions** of the entity picker (Home Assistant 2026.6+).
 *
 * When a user adds a card "by entity" and picks a LernTausch sensor, Home
 * Assistant asks every entry of ``window.customCards`` for a suggestion
 * (``getEntitySuggestion``) and lists the answers under "Community". Without
 * an answer of our own only other cards showed up there -- for instance
 * Bubble Card, which offers a generic button for *every* sensor. That button
 * ("LernTausch … Bubble Card") is not a LernTausch card and knows nothing of
 * children, tasks or approvals, so its editor has nothing LernTausch could
 * configure. These suggestions put the real cards next to it:
 *
 * * the **card of the child**, already set to the child the picked sensor
 *   belongs to (status or exercise sensor -- both hang below the child's
 *   device);
 * * the **card of the parent** for any LernTausch entity.
 */

import { DOMAIN, type HassRegistries } from "../card-model";
import { statusEntities } from "../card-child";

/** One suggestion as Home Assistant reads it. */
export interface CardSuggestion {
  label?: string;
  config: Record<string, unknown>;
}

/** Whether the entity belongs to LernTausch (by the entity registry). */
function isOurs(hass: HassRegistries | undefined, entityId: string): boolean {
  return hass?.entities?.[entityId]?.platform === DOMAIN;
}

/** The status sensor of the child the entity belongs to, if any. */
export function statusEntityOf(
  hass: HassRegistries | undefined,
  entityId: string,
): string | undefined {
  if (!isOurs(hass, entityId)) return undefined;
  const status = statusEntities(hass);
  if (status.includes(entityId)) return entityId;
  const deviceId = hass?.entities?.[entityId]?.device_id;
  if (!deviceId) return undefined;
  return status.find((candidate) => hass?.entities?.[candidate]?.device_id === deviceId);
}

/** The suggestion of the **child card** for a picked entity. */
export function childCardSuggestion(
  hass: HassRegistries | undefined,
  entityId: string,
  cardType: string,
): CardSuggestion[] | null {
  const status = statusEntityOf(hass, entityId);
  if (!status) return null;
  const deviceId = hass?.entities?.[status]?.device_id;
  const device = deviceId ? hass?.devices?.[deviceId] : undefined;
  const name = device?.name_by_user || device?.name || undefined;
  // The picker shows "<card name> - <label>": "LernTausch – Kind - Anna".
  const label = name || undefined;
  const config = { type: `custom:${cardType}`, child_entity: status };
  return [label ? { label, config } : { config }];
}

/** The suggestion of the **parent card** for a picked entity. */
export function parentCardSuggestion(
  hass: HassRegistries | undefined,
  entityId: string,
  cardType: string,
): CardSuggestion[] | null {
  if (!isOurs(hass, entityId)) return null;
  return [{ config: { type: `custom:${cardType}` } }];
}
