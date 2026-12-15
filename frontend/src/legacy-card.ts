/**
 * The **old card** -- ``custom:lerntausch-cards`` -- as an alias (AP92).
 *
 * Until v0.18.0 there was **one** card that served three roles: the card of
 * the child, the list of the waiting answers of a parent and the statistics
 * of a parent. The two switches ``show_approvals`` and ``show_statistics``
 * turned the second and the third on.
 *
 * The dashboard now has **two** cards (Q21): ``lerntausch-child-card`` and
 * ``lerntausch-parent-card``. The old type stays registered so that a
 * dashboard that was written by hand keeps working -- the card is the card of
 * the child now. The two switches are read and **ignored**, and the card says
 * so in a line above its head: the parent card is the one that lists the
 * waiting answers.
 *
 * The old type is not in the picker any more: a card that is added today is
 * one of the two new ones.
 */

import { CARD_TYPE } from "./card-model";
import { LernTauschChildCard } from "./child-card/child-card";

/** The type of the old card -- the one the dashboards of v0.17 name. */
export const LEGACY_CARD_TYPE = CARD_TYPE;

/**
 * The old card: the card of the child, with a note when the old switches are
 * still in the configuration.
 */
export class LernTauschLegacyCard extends LernTauschChildCard {
  protected override _onConfig(config: unknown): void {
    super._onConfig(config);
    const raw = (config || {}) as Record<string, unknown>;
    const legacy = raw.show_approvals === true || raw.show_statistics === true;
    this._note = legacy
      ? "Diese Karte ist jetzt die Kinderkarte. Für die Freigaben bitte die Elternkarte " +
        "(LernTausch – Eltern) benutzen."
      : undefined;
  }
}
