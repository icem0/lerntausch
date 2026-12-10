/**
 * The binding of the card to the child it speaks for (AP48/AP49).
 *
 * The binding is the state of that relation: **which** child the card shows,
 * the status sensor it reads and the status that is built from the two
 * sources -- the entity knows the rotation, the rights-filtered view knows the
 * person (AP35).
 *
 * It lives apart from the element (``lerntausch-cards.ts``) because it is a
 * relation of its own and not a part of the lifecycle: the element owns the
 * subscription, the render and the WebSocket calls, this owns the child.
 */

import { statusFromEntity, withEntityStatus, withPersonStatus } from "./card-entity";
import { resolveConfiguredChild, statusEntityOfChild } from "./card-child";
import type {
  CardConfig,
  ChildStatus,
  Hass,
  StatusView,
  WireState,
} from "./card-model";

/** The child the card is bound to, and the status it shows. */
export class ChildBinding {
  /** The id of the child the card speaks for. */
  childId?: string;
  /** The status sensor of that child. */
  statusEntity?: string;
  /** The status of the card: the rotation of the entity plus the person. */
  status?: StatusView;
  /** The data of the person behind the rotation (AP35). */
  person?: ChildStatus;

  /**
   * Find the child the card speaks for.
   *
   * The resolution runs from the configured sensor to the child id (AP48) and
   * never depends on the registries being loaded already: the view names the
   * children too, and if neither is known yet the card simply has no child
   * for the moment (AP49).
   *
   * The **child view** names its own child (AP47): the configuration may not
   * take that child away from the card -- the viewer is the authority.
   *
   * The resolved id is returned when it was determined rather than guessed:
   * only an exact one may be written back into the configuration.
   */
  resolve(
    config: CardConfig | undefined,
    state: WireState | undefined,
    hass: Hass | undefined,
  ): string | undefined {
    if (!hass) return undefined;
    const resolution = resolveConfiguredChild(config, state, hass);
    const viewer = state?.viewer;
    const target = viewer || resolution.childId;
    if (target && target !== this.childId) {
      this.adopt(target, viewer ? undefined : resolution.entityId, hass);
    } else if (!viewer && resolution.entityId) {
      this.statusEntity = resolution.entityId;
    }
    return resolution.childId && resolution.exact ? resolution.childId : undefined;
  }

  /**
   * Point the card at another child.
   *
   * The status entity and the cached status belong to the child they were
   * read for, so both are dropped when the child changes -- otherwise the
   * card would show the previous child's name next to the new child's task.
   */
  adopt(childId: string, entityId: string | undefined, hass: Hass | undefined): void {
    this.childId = childId;
    this.statusEntity = entityId || statusEntityOfChild(hass, childId);
    this.status = undefined;
    this.person = undefined;
  }

  /**
   * Merge the workflow facts of the entity into the status.
   *
   * The entity knows the rotation; the person data comes from the view and
   * stays where it is.
   */
  updateFromEntities(hass: Hass | undefined): void {
    const status = statusFromEntity(hass, this.statusEntity);
    if (!status) return;
    this.status = withEntityStatus(this.status, status);
  }

  /**
   * Merge the person data of the view into the status.
   *
   * The name, the class, the school type and the end of the lockout are facts
   * about a *person*, so they travel in the rights-filtered WebSocket view
   * (AP35) and not in the shared entity attribute. They are replaced as a
   * whole -- a card that changes its child must not keep the old name.
   */
  applyPersonStatus(person?: ChildStatus): void {
    this.person = person;
    this.status = withPersonStatus(this.status, person);
  }
}
