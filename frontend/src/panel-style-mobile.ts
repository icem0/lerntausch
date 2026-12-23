/**
 * The config panel on a phone (v1.2.0).
 *
 * Below 720px a table is a list of cards: every row is a card, every cell a
 * line with the name of its column above it (``data-label``, set by
 * ``panel-dom.ts``), and the buttons of a row share its width. Before, the
 * buttons stood outside the screen and had to be found by scrolling sideways.
 */
export const PANEL_STYLE_MOBILE = `
  /* The top bar where Home Assistant shows no sidebar (v1.4.0): the menu, the
     way back and the name of the page stay in view while the page scrolls. */
  .bar { position: sticky; top: 0; z-index: 5; display: flex; align-items: center; gap: 4px; margin: -16px -16px 0; padding: 4px 8px; background: var(--app-header-background-color, var(--lt-primary)); color: var(--app-header-text-color, var(--lt-on-primary)); }
  .bar h1 { flex: 1 1 auto; min-width: 0; padding: 0 4px; font-size: 1.15rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .bar h1 .muted { color: inherit; opacity: 0.8; font-weight: 400; }
  .bar button { flex: none; display: grid; place-items: center; width: 48px; height: 48px; padding: 0; background: transparent; border-color: transparent; border-radius: 50%; color: inherit; }
  .bar button:focus-visible { outline-color: currentColor; }
  .bar svg { width: 24px; height: 24px; fill: currentColor; }
  /* The last visible tab fades: the row goes on. */
  .with-bar .tabs { scrollbar-width: none; padding-right: 32px; -webkit-mask-image: linear-gradient(to right, #000 calc(100% - 32px), transparent); mask-image: linear-gradient(to right, #000 calc(100% - 32px), transparent); }
  .with-bar .set-editor { scroll-margin-top: 64px; }

  @media (max-width: 720px) {
    .panel { padding: 10px; gap: var(--lt-gap-small); }
    .bar { margin: -10px -10px 0; }
    h1 { font-size: 1.2rem; }
    .block { padding: 12px; }
    .tabpanel { display: flex; flex-direction: column; gap: var(--lt-gap-small); min-width: 0; }
    .tabs { margin: 0 -10px; padding: 0 32px 0 10px; scrollbar-width: none; }
    .tabs::-webkit-scrollbar { display: none; }

    /* Two fields side by side, a tick on a line of its own. */
    .toolbar { gap: 10px; }
    .toolbar label { flex: 1 1 calc(50% - 10px); min-width: 130px; }
    .toolbar label.check { flex: 1 1 100%; }
    .toolbar input[type="date"], .toolbar input[type="number"], .toolbar input[inputmode="numeric"] { width: 100%; }
    .tiles { grid-template-columns: repeat(auto-fill, minmax(130px, 1fr)); }
    input[type="file"] { width: 100%; min-width: 0; }

    /* The buttons share the row and wrap; a long name wraps inside its button. */
    button { max-width: 100%; overflow-wrap: anywhere; }
    .exchange-row > button, .confirm button, .bulk > button { flex: 1 1 auto; }
    .exchange-row > button.plain { border-color: var(--lt-border); }
    .confirm .buttons { flex: 1 1 100%; flex-wrap: wrap; }
    .bulk > select { flex: 1 1 100%; }
    .bulk > .muted { flex: 1 1 100%; }
    .pager .buttons { flex: 1 1 100%; justify-content: space-between; }

    .pick-row { flex-wrap: wrap; }
    .pick-row .pick-text { flex: 1 1 60%; }
    .pick-row .muted { flex: 1 1 100%; text-align: left; }

    /* A row is a card. */
    table, tbody, tr, td { display: block; width: auto; }
    table { font-size: 0.92rem; }
    thead { display: none; }
    tbody { display: flex; flex-direction: column; gap: 10px; }
    tbody tr { border: 1px solid var(--lt-border); border-radius: var(--lt-radius-small); padding: 8px 12px; overflow: hidden; }
    tbody tr td, tbody tr:nth-of-type(even) td, tbody tr:hover td { background: transparent; }
    td, tr:last-child td { border-bottom: none; padding: 5px 0; overflow-wrap: anywhere; }
    td:first-child { font-size: 1rem; }
    td:empty { display: none; }
    td[data-label]:not(:first-child)::before { content: attr(data-label); display: block; color: var(--lt-text-muted); font-size: 0.78rem; }
    td.pick, td.number, td.center { display: flex; align-items: center; justify-content: space-between; gap: 12px; width: auto; text-align: left; }
    td.pick[data-label]:not(:first-child)::before, td.number[data-label]:not(:first-child)::before, td.center[data-label]:not(:first-child)::before { font-size: 0.88rem; }
    td.actions { display: flex; flex-wrap: wrap; gap: 8px; white-space: normal; }
    .tag-actions button, td.actions button { flex: 1 1 auto; }
    td.actions button + button { margin-left: 0; }
    td.actions::before { display: none !important; }

    /* The list of the tasks: the tick beside the question. */
    table.tasks tbody tr { display: grid; grid-template-columns: 38px minmax(0, 1fr); }
    table.tasks tbody td { grid-column: 2; }
    table.tasks tbody td[data-label]::before { display: none; }
    table.tasks tbody td.pick { grid-column: 1; grid-row: 1; align-items: flex-start; }
    table.tasks tbody td.actions, table.tasks tbody td[colspan] { grid-column: 1 / -1; }
    table.tasks tbody tr.group { display: block; border: none; padding: 6px 0 0; }
    table.tasks tbody tr.group td { background: transparent; padding: 0; }
    tbody tr.preview-row { border-color: var(--lt-primary); }
    tbody tr.preview-row td, tbody tr.preview-row:hover td { border-left: none; padding: 4px 0; }
  }

  /* A screen that is touched: the tick and the buttons get their full size
     back, so a finger does not aim at a 20px box. 16px in a field keeps the
     iPhone from zooming into the page when the field is tapped. */
  @media (pointer: coarse) {
    input[type="checkbox"] { width: 26px; min-width: 26px; height: 26px; min-height: 26px; }
    label.check, label.check.small { min-height: var(--lt-touch); }
    td button, button.small, .pager button, .tabs button, .head button[data-action="reload"] { min-height: var(--lt-touch); }
    input:not([type="checkbox"]), select, textarea { min-height: var(--lt-touch); font-size: 16px; }
    .toolbar input:not([type="checkbox"]), .toolbar select { font-size: 16px; }
    details summary { min-height: var(--lt-touch); }
  }
`;
