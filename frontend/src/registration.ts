/**
 * The **registration** of the module: the custom elements, the card picker
 * and the feature picker.
 *
 * The module can be in the browser **twice**, and it can be there in **two
 * versions**:
 *
 * * Home Assistant loads every registered module URL, and a dashboard resource
 *   may point at the same file a second time.
 * * A module of an **older release** stays in the browser when the integration
 *   is updated without a restart: the assets are copied into a snapshot once
 *   per process (``custom_components/lerntausch/frontend_resources.py``), so
 *   the old build keeps being served.
 *
 * Both end in the same mess in the card picker: the cards of LernTausch
 * appear twice, or an **old** card appears next to the current ones -- and the
 * user does not know which of the many entries to use.
 *
 * The helpers here make the registration **idempotent**:
 *
 * * an element is defined once (a second ``define`` throws ``NotSupportedError``
 *   and would kill the whole module, so the cards would be missing),
 * * a picker entry of the same type is **replaced** instead of added,
 * * the entries of LernTausch that this build does not offer are **removed**:
 *   the picker shows only the cards of this version. The card itself stays
 *   registered -- only the *picker entry* goes away, so a dashboard that was
 *   written by hand keeps working (AP92).
 */

/**
 * Put an entry into a picker list -- **replacing** the entry of the same type.
 *
 * Two entries of the same type would show the same card twice, and the user
 * would not know which of the two is the current one.
 */
export function upsertEntry<T extends { type: string }>(list: T[], entry: T): void {
  const index = list.findIndex((one) => one.type === entry.type);
  if (index >= 0) {
    list[index] = entry;
    return;
  }
  list.push(entry);
}

/**
 * Remove the entries of a prefix that the current build does not offer.
 *
 * This is what keeps the picker clean: a module of an older release offers
 * the card of the past (``custom:lerntausch-cards``), and that entry would
 * sit next to the two current cards without saying which one is current.
 *
 * The entries of other plugins are never touched -- the picker belongs to
 * every plugin of the installation.
 *
 * Returns the types that were removed (the tests read them).
 */
export function pruneEntries<T extends { type: string }>(
  list: T[],
  keep: readonly string[],
  prefix: string,
): string[] {
  const removed: string[] = [];
  for (let index = list.length - 1; index >= 0; index -= 1) {
    const type = list[index]?.type || "";
    if (!type.startsWith(prefix)) continue;
    if (keep.includes(type)) continue;
    removed.unshift(type);
    list.splice(index, 1);
  }
  return removed;
}

/**
 * Define a custom element **once**.
 *
 * A second ``customElements.define`` with the same name throws, and the
 * throw would kill the module: the picker entries would never be pushed. So
 * the element is only defined when the browser does not know it yet.
 *
 * Returns whether the element was defined by this call.
 */
export function defineOnce(
  registry: { get(name: string): unknown },
  tag: string,
  define: () => void,
): boolean {
  if (registry.get(tag)) return false;
  define();
  return true;
}
