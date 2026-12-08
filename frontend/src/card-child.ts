/**
 * The resolution of the child a card speaks for (AP48/AP49).
 *
 * Two findings of the audit are settled here, and they are one problem:
 *
 * * **AP48 -- the child selection was a free-text field.** The card asked for
 *   the ``child_id`` -- a slug (``anna-mustermann``) that nobody knows. The
 *   selection is now an **entity dropdown** on the integration's own status
 *   sensors, exactly as the action menu does (``services.yaml``: the
 *   ``child_id`` field is an entity selector with the filter
 *   ``integration: lerntausch, domain: sensor``). The user picks "Anna".
 * * **AP49 -- the card did not find its child reliably.** The old resolution
 *   walked the **device registry** to find the child and then looked for its
 *   entity -- and ``hass.devices``/``hass.entities`` are ``null`` until the
 *   registries are loaded. The card then had no child at all.
 *
 * The resolution therefore runs the other way round and in layers:
 *
 * 1. **The entity the user picked.** The dropdown hands the card an entity id;
 *    that is the one thing the card knows for sure, so it starts there.
 * 2. **The entity registry** (``hass.entities`` -> ``hass.devices``): the
 *    child device carries the identifier ``(lerntausch, child_id)``
 *    (``devices.py``), so the child id is exact -- no guessing.
 * 3. **The rights-filtered WebSocket view** (``lerntausch/get_state``): the
 *    parent view names every child. If the backend ever delivers the entity
 *    of a child there, it is used; otherwise the name of the child is matched
 *    against the object id of the entity (``sensor.<name>_status``).
 * 4. **Nothing.** Then the card has no child -- and that is a valid state,
 *    not an error: the card shows what it has and waits for the first
 *    WebSocket document (AP49).
 *
 * The functions are pure and take the ``hass`` object as an argument, so they
 * are testable without a browser (see ``card-child.test.ts``).
 */

import type { CardConfig, HassRegistries, WireState } from "./card-model";

/** The platform the integration's own entities belong to. */
const DOMAIN = "lerntausch";

/** The translation key of the status sensor (AP17). */
const STATUS_KEY = "status";

/** The object id of a status sensor ends with this (``sensor.anna_status``). */
const STATUS_SUFFIX = `_${STATUS_KEY}`;

/** What the resolution found. */
export interface ChildResolution {
  /** The child id the card speaks for, if it could be determined. */
  childId?: string;
  /** The status sensor of that child, if it is known. */
  entityId?: string;
  /**
   * Whether the child id was **determined** rather than guessed.
   *
   * Only an exact resolution may be written back into the configuration: a
   * name that only looks like the child's must not become the child's id.
   */
  exact: boolean;
}

/**
 * Report whether a configured value names an entity.
 *
 * An entity id is ``<domain>.<object id>`` (``sensor.anna_status``); a child
 * id is a slug without a dot (``anna-mustermann``). The distinction decides
 * whether a configured value is looked up in the registry or in the state.
 */
export function looksLikeEntityId(value: string): boolean {
  return /^[a-z][a-z0-9_]*\.[a-z0-9_]+$/.test(value);
}

/**
 * Return the entity ids of the integration's own status sensors.
 *
 * The dropdown of the card offers exactly these -- one per child -- and the
 * stub configuration fills in the sensor when there is only one child (AP48).
 */
export function statusEntities(hass: HassRegistries | undefined): string[] {
  if (!hass) return [];
  return Object.values(hass.entities || {})
    .filter(
      (entity) =>
        entity.platform === DOMAIN && entity.translation_key === STATUS_KEY,
    )
    .map((entity) => entity.entity_id)
    .filter((entityId): entityId is string => typeof entityId === "string");
}

/**
 * Return the child id the given entity belongs to.
 *
 * The child **device** carries the identifier ``(lerntausch, child_id)``
 * (``devices.py``), and the entity hangs below that device -- so the child id
 * is read out of the device registry, not guessed. An entity of another
 * integration (or one whose device is not registered yet) yields nothing.
 */
export function childIdOfEntity(
  hass: HassRegistries | undefined,
  entityId: string,
): string | undefined {
  if (!hass) return undefined;
  const entity = (hass.entities || {})[entityId];
  const deviceId = entity?.device_id;
  if (!deviceId) return undefined;
  const device = (hass.devices || {})[deviceId];
  for (const [domain, identifier] of device?.identifiers || []) {
    if (domain === DOMAIN && identifier) return identifier;
  }
  return undefined;
}

/**
 * Return the status sensor of a child, if it is registered.
 *
 * The reverse of {@link childIdOfEntity}: the card knows the child and needs
 * the entity that carries the child's workflow facts.
 */
export function statusEntityOfChild(
  hass: HassRegistries | undefined,
  childId: string,
): string | undefined {
  if (!hass) return undefined;
  for (const entity of Object.values(hass.entities || {})) {
    if (entity.platform !== DOMAIN || entity.translation_key !== STATUS_KEY) continue;
    const deviceId = entity.device_id;
    if (!deviceId) continue;
    const device = (hass.devices || {})[deviceId];
    const owns = (device?.identifiers || []).some(
      ([domain, identifier]) => domain === DOMAIN && identifier === childId,
    );
    if (owns) return entity.entity_id;
  }
  return undefined;
}

/**
 * Return the child id the view names for an entity.
 *
 * The parent view names every child (``child_id`` and ``name``). If the
 * backend delivers the entity of a child there, it is the authority; otherwise
 * the name of the child is matched against the object id of the entity, which
 * core builds from the device name (``sensor.anna_mustermann_status``).
 *
 * The name match is a **guess** -- a child whose id was set by hand does not
 * match its name -- so it is reported as not exact.
 */
export function childIdFromView(
  state: WireState | undefined,
  entityId: string,
): { childId?: string; exact: boolean } {
  const children = state?.children || [];
  for (const child of children) {
    const named = child.entity_id || child.status_entity;
    if (named && named === entityId) {
      return { childId: child.child_id, exact: true };
    }
  }
  const slug = nameSlugOfEntity(entityId);
  if (!slug) return { exact: false };
  for (const child of children) {
    const id = child.child_id;
    if (!id) continue;
    // The default child id is the slug of the name -- with dashes, while the
    // entity id uses underscores.
    if (id === slug || id.replace(/-/g, "_") === slug) {
      return { childId: id, exact: false };
    }
    if (child.name && slugify(child.name) === slug) {
      return { childId: id, exact: false };
    }
  }
  return { exact: false };
}

/**
 * Resolve the child the **configuration** names.
 *
 * The configuration holds the status sensor the user picked (AP48) and, for
 * the cards that were written by hand, the child id. The child id is derived
 * from the sensor -- through the entity registry first (exact), through the
 * rights-filtered view second.
 */
export function resolveConfiguredChild(
  config: CardConfig | undefined,
  state: WireState | undefined,
  hass: HassRegistries | undefined,
): ChildResolution {
  const configuredEntity = entityOf(config?.child_entity) || entityOf(config?.child_id);
  const configuredChild = childOf(config?.child_id);
  if (configuredEntity) {
    const exact = childIdOfEntity(hass, configuredEntity);
    if (exact) return { childId: exact, entityId: configuredEntity, exact: true };
    const fromView = childIdFromView(state, configuredEntity);
    if (fromView.childId) {
      return {
        childId: fromView.childId,
        entityId: configuredEntity,
        exact: fromView.exact,
      };
    }
    // Nothing is known about the sensor yet -- the registries may still be
    // loading. The child id of the configuration stays the fallback.
    return { childId: configuredChild, entityId: configuredEntity, exact: false };
  }
  if (configuredChild) {
    return {
      childId: configuredChild,
      entityId: statusEntityOfChild(hass, configuredChild),
      exact: true,
    };
  }
  return { exact: false };
}

/** Return the configured value when it names an entity, else nothing. */
function entityOf(value: string | undefined): string | undefined {
  const trimmed = value?.trim();
  if (!trimmed || !looksLikeEntityId(trimmed)) return undefined;
  return trimmed;
}

/** Return the configured value when it names a child, else nothing. */
function childOf(value: string | undefined): string | undefined {
  const trimmed = value?.trim();
  if (!trimmed || looksLikeEntityId(trimmed)) return undefined;
  return trimmed;
}

/**
 * Return the slug of the child's name an entity id carries.
 *
 * ``sensor.anna_mustermann_status`` -> ``anna_mustermann``. The status
 * sensor is named after the child device, whose name is the child's name.
 */
function nameSlugOfEntity(entityId: string): string | undefined {
  const objectId = entityId.split(".")[1];
  if (!objectId || !objectId.endsWith(STATUS_SUFFIX)) return undefined;
  const slug = objectId.slice(0, -STATUS_SUFFIX.length);
  return slug || undefined;
}

/**
 * Slugify a name the way Home Assistant does for an entity id.
 *
 * Core normalises the text to ASCII, drops everything that is not a letter or
 * a digit and joins the rest with the separator (``homeassistant.util.slugify``).
 * The frontend needs the same shape to compare a name with an entity id.
 */
export function slugify(text: string): string {
  return text
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-zA-Z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .toLowerCase();
}
