/**
 * Small helpers on the rendered DOM of the config panel (v1.2.0).
 *
 * The markup of the pages is built by pure functions; what depends on the
 * finished DOM -- the column names of the phone layout and the position of the
 * tab bar -- is set here after a render.
 */

/** Give every cell the name of its column, for the card layout of a phone. */
export function labelCells(root: ParentNode): void {
  root.querySelectorAll("table").forEach((table) => {
    const names = Array.from(table.querySelectorAll<HTMLElement>("thead th")).map((head) =>
      (head.dataset.label ?? head.textContent ?? "").replace(/\s+/g, " ").trim(),
    );
    table.querySelectorAll("tbody tr").forEach((row) => {
      const cells = Array.from(row.children);
      if (cells.some((cell) => cell.hasAttribute("colspan"))) return;
      cells.forEach((cell, index) => {
        if (names[index]) cell.setAttribute("data-label", names[index]);
      });
    });
  });
}

/** Scroll the tab bar (and only the bar) so that the current page's tab is in view. */
export function revealTab(root: ParentNode): void {
  const bar = root.querySelector<HTMLElement>(".tabs");
  const tab = bar?.querySelector<HTMLElement>('[aria-selected="true"]');
  if (!bar || !tab) return;
  bar.scrollLeft = tab.offsetLeft - bar.offsetLeft - (bar.clientWidth - tab.offsetWidth) / 2;
}
