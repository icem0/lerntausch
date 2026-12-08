/**
 * The render of the card into its shadow root (AP50).
 *
 * A render replaces the **whole** shadow root, and that is what the audit
 * complained about: the child who types an answer loses the cursor position
 * and the focus of the answer field -- very noticeable on a tablet.
 *
 * Two things prevent it:
 *
 * 1. The **render key** does not contain the draft (`card-view.ts`), so a
 *    render only happens when something else changed.
 * 2. When a render happens anyway, the answer field is handed its value and
 *    its focus (and the cursor position) back.
 */

import { type CardViewState, renderCard } from "./card-view";

/**
 * Write the card into the shadow root.
 *
 * The field that had the focus keeps it -- with the cursor where it was --
 * and the draft is written into the fresh field, so the field and the card
 * never disagree.
 */
export function renderInto(root: ShadowRoot, view: CardViewState): void {
  const focused = root.activeElement as HTMLInputElement | null | undefined;
  const keepFocus = focused?.dataset?.input === "answer";
  const selection = keepFocus
    ? [focused?.selectionStart ?? null, focused?.selectionEnd ?? null]
    : undefined;
  root.innerHTML = renderCard(view);
  const input = root.querySelector?.('[data-input="answer"]') as HTMLInputElement | null;
  if (!input) return;
  if (input.value !== view.draft) input.value = view.draft;
  if (keepFocus) {
    input.focus();
    if (selection && selection[0] !== null && selection[1] !== null) {
      input.setSelectionRange(selection[0], selection[1]);
    }
  }
}
