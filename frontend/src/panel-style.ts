import { PANEL_STYLE_MOBILE } from "./panel-style-mobile";

/**
 * The style of the config panel: the settings page look, in the panel's own
 * shadow root. Since December 2026 the panel has pages (a tab bar) and a task
 * page with a toolbar, groups and paging.
 *
 * Since **AP93** the panel shares the **design tokens** of the two cards of
 * the dashboard (``src/ui/theme.ts``): the same radius, the same touch
 * targets and the same colours -- so the page under *Settings* looks like the
 * dashboard and not like a table of a different program.
 *
 * **AP102** reworked the look for a parent who reads and changes the entry:
 *
 *  - a **checkbox is a box, not a field**. The toolbar gave every ``input`` a
 *    width of 220px, so a tick became a band across the page. The tick is a
 *    20px box, filled when it is on, with its label beside it;
 *  - a **table can be scanned**: even rows are tinted, the row under the eye
 *    is highlighted, the columns of ticks and numbers are narrow and centred;
 *  - a **toolbar is a row of fields of the same height**, so the fields line
 *    up and a number does not take the width of a sentence;
 *  - the **form you are filling in** is a card with an accent border, and the
 *    question before a deletion is a card with an error border -- the state of
 *    the page is visible, not guessed.
 */
export const PANEL_STYLE = `
  :host {
    /* The colours of the Home Assistant theme -- the same tokens the cards use. */
    --lt-primary: var(--primary-color, #03a9f4);
    --lt-on-primary: var(--text-primary-color, #ffffff);
    --lt-text: var(--primary-text-color, #212121);
    --lt-text-muted: var(--secondary-text-color, #727272);
    --lt-surface: var(--card-background-color, #ffffff);
    --lt-surface-alt: var(--secondary-background-color, #f1f1f1);
    --lt-border: var(--divider-color, #e0e0e0);
    --lt-error: var(--error-color, #db4437);
    --lt-success: var(--success-color, #43a047);
    --lt-warning: var(--warning-color, #ffa726);
    --lt-accent: var(--accent-color, var(--lt-primary));

    /* The shape: one radius, one rhythm, one size of a tick. */
    --lt-radius: 16px;
    --lt-radius-small: 10px;
    --lt-gap: 14px;
    --lt-gap-small: 8px;
    --lt-touch: 44px;
    --lt-field: 36px;
    --lt-box: 20px;
    --lt-shadow: 0 1px 2px rgba(0, 0, 0, 0.08);
    --lt-tint: rgba(127, 127, 127, 0.07);
  }

  * { box-sizing: border-box; }

  .panel { max-width: 1120px; margin: 0 auto; padding: 16px; display: flex; flex-direction: column; gap: var(--lt-gap); }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
  /* Reload repeats a read that failed; it is a quiet secondary action, not the page's main button. */
  .head button[data-action="reload"] { min-height: 36px; padding: 6px 12px; background: transparent; border-color: var(--lt-border); color: var(--lt-text); font-weight: 500; }
  .head button[data-action="reload"]:hover:not(:disabled) { border-color: var(--lt-primary); color: var(--lt-primary); box-shadow: none; }

  /* The type: a heading per area, one readable size in the tables. */
  h1 { font-size: 1.4rem; font-weight: 700; margin: 0; }
  h2 { font-size: 1.15rem; font-weight: 600; margin: 0 0 6px; }
  /* A title with the button of its page; the button wraps below it on a phone. */
  .block-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 12px; margin-bottom: 8px; }
  .block-head h2 { margin: 0; }
  h3 { font-size: 1.02rem; font-weight: 600; margin: 0 0 6px; }
  .hint { color: var(--lt-text-muted); font-size: 0.92rem; margin: 0; }
  /* The way to the destructive reset page is kept quiet, but visible as a warning. */
  .head-links { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; }
  .head-links button[data-tab="reset"] { color: var(--lt-error); }
  .small { font-size: 0.8rem; }
  .muted { color: var(--lt-text-muted); }
  .count { color: var(--lt-text-muted); font-weight: 500; margin-left: 8px; font-variant-numeric: tabular-nums; }
  .list { margin: 0; padding-left: 20px; color: var(--lt-text-muted); font-size: 0.92rem; }
  .list li { margin-bottom: 6px; }
  ol.list li { margin-bottom: 6px; }
  .notes { margin: 8px 0 0; padding-left: 20px; color: var(--lt-text-muted); font-size: 0.9rem; }
  details.small { font-size: 0.85rem; }

  /* The blocks: a card per area, so the page has a shape of its own. */
  .block { background: var(--lt-surface); border: 1px solid var(--lt-border); border-radius: var(--lt-radius); padding: 14px 16px; box-shadow: var(--lt-shadow); }
  details.block summary { cursor: pointer; font-weight: 600; min-height: 32px; display: flex; align-items: center; }
  details.block { padding: 12px 16px; }
  details.block[open] summary { margin-bottom: 10px; }
  .scroll { overflow-x: auto; overscroll-behavior-x: contain; }

  /* The tables: even rows are tinted and the row under the pointer is
     highlighted -- a parent follows one line with the eye and does not need
     to hold the row above and below it. */
  table { width: 100%; border-collapse: collapse; font-size: 0.92rem; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--lt-border); vertical-align: middle; }
  th { color: var(--lt-text); font-weight: 600; }
  thead th { background: var(--lt-surface-alt); }
  tr:last-child td { border-bottom: none; }
  tbody tr:nth-of-type(even) td { background: var(--lt-tint); }
  tbody tr:hover td { background: var(--lt-surface-alt); }
  tbody tr.group td { background: var(--lt-surface-alt); color: var(--lt-text); font-weight: 700; padding: 10px 12px; }
  tr.inactive td { color: var(--lt-text-muted); }
  td.center, th.center { text-align: center; }
  /* The column of ticks and of the numbers: narrow, so the text keeps the page. */
  td.pick, th.pick { width: 40px; min-width: 40px; text-align: center; }
  td.number, th.number { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  td.actions { white-space: nowrap; }
  td.actions button + button { margin-left: 6px; }
  .thumb { display: block; max-width: 64px; max-height: 48px; border-radius: 4px; }

  /* The buttons: one shape, a quiet secondary, a loud destructive. */
  button { min-height: var(--lt-touch); min-width: var(--lt-touch); padding: 9px 15px; border-radius: var(--lt-radius-small); border: 1px solid var(--lt-primary); background: var(--lt-primary); color: var(--lt-on-primary); font: inherit; font-size: 0.92rem; font-weight: 600; cursor: pointer; transition: transform 120ms ease, box-shadow 120ms ease, background 120ms ease, color 120ms ease; }
  button:hover:not(:disabled) { box-shadow: 0 4px 14px rgba(0, 0, 0, 0.16); }
  button:active:not(:disabled) { transform: scale(0.97); }
  button:focus-visible { outline: 2px solid var(--lt-accent); outline-offset: 2px; }
  button.plain { background: transparent; border-color: transparent; color: var(--lt-primary); }
  /* A small plain button keeps an outline: without one a row of them reads as running text. */
  button.plain.small { border-color: var(--lt-border); background: var(--lt-surface); }
  button.plain.small[data-action$="delete"] { color: var(--lt-error); }
  button.plain:hover:not(:disabled) { background: var(--lt-tint); color: var(--lt-text); }
  button.danger { background: var(--lt-error); border-color: var(--lt-error); color: var(--lt-on-primary); }
  button.danger:hover:not(:disabled) { box-shadow: 0 4px 14px rgba(0, 0, 0, 0.26); }
  button:disabled { opacity: 0.5; cursor: default; }
  /* In a table a button is a label, not a block: the row stays one line. */
  td button { min-height: 30px; padding: 4px 10px; font-size: 0.85rem; }
  button.small { min-height: 30px; padding: 4px 10px; font-size: 0.85rem; }
  a.settings { color: var(--lt-primary); text-decoration: underline; padding: 3px 8px; border-radius: 8px; }
  a.settings:hover { background: var(--lt-tint); }

  /* The tick box: 20px, an outline when off, filled in the theme's colour
     when on. It is a box and never a field, so the wide input of the
     toolbar never reaches it again. */
  label.check { display: inline-flex; align-items: center; gap: 8px; min-height: 30px; }
  label.check.small { min-height: 26px; }
  input[type="checkbox"] { width: var(--lt-box); min-width: var(--lt-box); height: var(--lt-box); min-height: var(--lt-box); appearance: none; -webkit-appearance: none; display: inline-block; vertical-align: middle; margin: 2px 0; padding: 0; border: 1.5px solid var(--lt-text-muted); border-radius: 5px; background: var(--lt-surface); color: var(--lt-text); transition: background 120ms ease, border-color 120ms ease; }
  input[type="checkbox"]:hover { border-color: var(--lt-primary); }
  input[type="checkbox"]:checked { background: var(--lt-primary); border-color: var(--lt-primary); }
  input[type="checkbox"]:disabled { opacity: 0.5; cursor: default; }
  input[type="checkbox"]:focus-visible { outline: 2px solid var(--lt-accent); outline-offset: 2px; }

  /* The fields: text, dates, numbers, selects. A checkbox is not one of
     them -- the rules below name it out on purpose. */
  input:not([type="checkbox"]), select, textarea { min-height: var(--lt-field); padding: 6px 10px; border-radius: var(--lt-radius-small); border: 1px solid var(--lt-border); background: var(--lt-surface); color: var(--lt-text); font: inherit; font-size: 0.92rem; }
  input:not([type="checkbox"]):focus-visible, select:focus-visible, textarea:focus-visible { outline: 2px solid var(--lt-accent); outline-offset: 1px; }
  input[type="file"] { min-height: 30px; min-width: 150px; }
  details summary { cursor: pointer; font-weight: 600; display: flex; align-items: center; gap: 10px; list-style: none; }
  details summary::-webkit-details-marker { display: none; }
  /* A fold shows that it opens: an arrow that turns. */
  details summary::before { content: ""; flex: none; width: 7px; height: 7px; margin: 0 3px; border: solid var(--lt-text-muted); border-width: 0 2px 2px 0; transform: rotate(-45deg); transition: transform 120ms ease; }
  details[open] > summary::before { transform: rotate(45deg); }

  /* The toolbar: the label above its field, every field of the same height,
     a number as narrow as it is -- so the fields line up and the row can be
     read left to right. */
  .toolbar { display: flex; flex-wrap: wrap; gap: 10px 12px; align-items: flex-end; }
  .toolbar label { display: flex; flex-direction: column; flex: 1 1 170px; min-width: 150px; gap: 4px; font-size: 0.82rem; color: var(--lt-text-muted); }
  .toolbar label strong { color: var(--lt-text); font-weight: 600; }
  .toolbar label.check { flex: 0 0 auto; min-width: 0; flex-direction: row; align-items: center; min-height: 30px; }
  .toolbar input:not([type="checkbox"]), .toolbar select { width: 100%; min-width: 0; }
  .toolbar input[type="date"] { width: 130px; }
  .toolbar input[type="number"], .toolbar input[inputmode="numeric"] { width: 90px; }

  /* The rows of buttons and fields that belong together. */
  .exchange-row { display: flex; flex-wrap: wrap; gap: var(--lt-gap-small); align-items: center; }
  .exchange-text, .file { display: flex; flex-direction: column; gap: 4px; font-size: 0.82rem; color: var(--lt-text-muted); }
  .exchange-text textarea { width: 100%; font-family: var(--code-font-family, monospace); font-size: 0.85rem; }
  .bulk { gap: var(--lt-gap-small); padding: 8px 12px; margin-bottom: 10px; border-radius: var(--lt-radius); background: var(--lt-surface-alt); }
  .bulk select { min-width: 150px; }

  /* The task page: the sets above the table, the picker, the pager. */
  .set-editor h4 { margin: 6px 0 0; font-size: 0.98rem; }
  /* The two ways to take tasks: one of them is pressed. */
  .ways { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: var(--lt-gap-small); }
  .ways button { display: flex; flex-direction: column; align-items: flex-start; gap: 2px; padding: 10px 14px; text-align: left; font-weight: 400; background: var(--lt-surface); color: var(--lt-text); border: 1.5px solid var(--lt-border); }
  .ways button[aria-pressed="true"] { border-color: var(--lt-primary); box-shadow: inset 0 -3px 0 var(--lt-primary); }
  /* The tasks to choose from: one line each, what they are on the right. */
  .pick { border: 1px solid var(--lt-border); border-radius: var(--lt-radius-small); background: var(--lt-surface); overflow: hidden; }
  .pick-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; padding: 8px 14px; border-bottom: 1px solid var(--lt-border); }
  .pick-list { max-height: 380px; overflow-y: auto; }
  .pick-row { display: flex; align-items: center; gap: 4px 12px; margin: 0; padding: 7px 14px; border-top: 1px solid var(--lt-border); }
  .pick-row:first-child { border-top: none; }
  label.pick-row { cursor: pointer; }
  label.pick-row:hover { background: var(--lt-tint); }
  .pick-row input { flex: none; }
  .pick-text { flex: 1 1 auto; min-width: 0; overflow-wrap: anywhere; }
  .pick-row .muted { flex: 0 1 auto; text-align: right; }
  .pick-ok { margin: 0; padding: 8px 12px; border-radius: var(--lt-radius-small); background: rgba(67, 160, 71, 0.14); }
  .set-editor p.notice { margin: 0; }
  .pager { display: flex; align-items: center; gap: var(--lt-gap); flex-wrap: wrap; margin-top: 12px; }
  .pager .buttons { display: flex; gap: var(--lt-gap-small); align-items: center; }
  .pager button { min-height: 36px; }
  .task-exchange { display: flex; flex-direction: column; gap: var(--lt-gap-small); }
  /* The sets of the task page and the list of the rewards page share the
     layout -- but not the class: the panel renders the sets block on its own
     and finds it by its class, so a second block with the same name would
     take the place of the wrong one. */
  .people { display: flex; flex-direction: column; align-items: stretch; gap: var(--lt-gap-small); }
  .people .block-head { margin-bottom: 0; }
  .people .ok { align-self: flex-start; }
  .people-foot { margin-top: 10px; }
  .task-sets, .reward-list { display: flex; flex-direction: column; gap: var(--lt-gap-small); }

  /* The preview of a task: the card as the child sees it, with the title above it. */
  .task-preview { display: flex; flex-direction: column; gap: var(--lt-gap-small); margin-bottom: var(--lt-gap-small); }
  .preview-head { display: flex; justify-content: space-between; align-items: center; }
  .preview-parent-title { font-weight: 600; }
  .preview-card { max-width: 420px; padding: 16px; border-radius: 12px; border: 1px solid var(--divider-color, #ddd); display: flex; flex-direction: column; gap: 10px; }
  .preview-image { max-width: 100%; border-radius: 8px; }
  .preview-question { font-size: 1.2em; font-weight: 600; }
  .preview-solution { color: var(--secondary-text-color, #666); font-style: italic; }
  .preview-answer { display: flex; flex-wrap: wrap; gap: 8px; }
  .preview-answer input { flex: 1 1 140px; min-width: 0; }
  .preview-options { display: flex; flex-direction: column; gap: 8px; }
  .preview-option { display: flex; align-items: center; gap: 12px; min-height: var(--lt-touch); padding: 6px 12px; border: 1px solid var(--lt-border); border-radius: var(--lt-radius-small); background: var(--lt-surface); overflow-wrap: anywhere; }
  .preview-option .key { display: grid; place-items: center; flex: none; width: 28px; height: 28px; border-radius: 50%; background: var(--lt-primary); color: var(--lt-on-primary); font-weight: 700; font-size: 0.85rem; }
  .preview-body { display: flex; flex-wrap: wrap; gap: var(--lt-gap); align-items: flex-start; }
  .preview-body .preview-card { flex: 1 1 280px; background: var(--lt-surface-alt); }
  .preview-parent { flex: 1 1 240px; min-width: 0; display: flex; flex-direction: column; gap: 8px; }
  .preview-parent dl { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 4px 12px; margin: 0; overflow-wrap: anywhere; }
  .preview-parent dt { color: var(--lt-text-muted); }
  .preview-parent dd { margin: 0; }
  tbody tr.preview-row td, tbody tr.preview-row:hover td { background: var(--lt-surface); border-left: 3px solid var(--lt-primary); padding: 12px 14px; }

  /* The list of the tasks: what the task is, in one readable cell. */
  .task-title { font-weight: 600; overflow-wrap: anywhere; }
  .task-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 2px 8px; margin-top: 2px; color: var(--lt-text-muted); font-size: 0.82rem; }
  .task-line { display: flex; gap: 10px; align-items: flex-start; }
  .task-line .thumb { flex: none; }
  .task-preview p { margin: 0; }
  .hint + .scroll, .scroll + .exchange-row { margin-top: 10px; }
  a.settings { margin-left: -8px; }
  .notice { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; margin: 10px 0 0; padding: 8px 12px; border-radius: var(--lt-radius-small); background: rgba(255, 167, 38, 0.14); }
  .tag-actions { display: flex; flex-wrap: wrap; gap: 8px; }
  details.filters { margin: 10px 0; }
  details.filters .toolbar { margin-top: 10px; }
  .preview-tip { align-self: flex-start; }

  /* The form that is being filled in: the card says "you are editing this". */
  .set-editor { display: flex; flex-direction: column; gap: 10px; padding: 14px 16px; border: 1.5px solid var(--lt-primary); border-radius: var(--lt-radius); background: var(--lt-surface-alt); }
  .set-editor h3 { color: var(--lt-text); }

  /* The question before something is deleted -- the only red card. */
  .confirm { display: flex; flex-wrap: wrap; gap: var(--lt-gap-small); align-items: center; padding: 10px 14px; margin: 8px 0; border-radius: var(--lt-radius); border: 1.5px solid var(--lt-error); background: var(--lt-surface-alt); }
  .confirm .buttons { display: flex; gap: var(--lt-gap-small); align-items: center; }

  /* What the last write did, in words. */
  .error { color: var(--lt-error); }
  pre.error { display: block; white-space: pre-wrap; margin: 0; padding: 8px 12px; border-radius: var(--lt-radius-small); background: rgba(219, 68, 55, 0.12); color: var(--lt-error); font-size: 0.85rem; }
  .ok { display: inline-block; margin: 0; padding: 4px 10px; border-radius: 8px; color: var(--lt-success); background: rgba(67, 160, 71, 0.14); font-weight: 600; }

  /* The state of a switch, so "On" and "Off" can be seen in a column. */
  .flag { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 0.78rem; font-weight: 600; }
  .flag.yes { color: var(--lt-success); background: rgba(67, 160, 71, 0.14); }
  .flag.no { color: var(--lt-text-muted); background: var(--lt-tint); }

  /* The tags of a task and the name of a set. */
  .chip { display: inline-block; padding: 2px 8px; margin: 2px 4px 2px 0; border-radius: 999px; background: var(--lt-surface-alt); color: var(--lt-text); font-size: 0.78rem; }
  .chip.off { opacity: 0.55; text-decoration: line-through; }

  /* The pages: the tab bar is the address of the page the parent is on. */
  .tabs { display: flex; flex-wrap: nowrap; gap: 2px 4px; align-items: center; border-bottom: 1px solid var(--lt-border); overflow-x: auto; scrollbar-width: thin; }
  .tabpanel:focus-visible { outline: 2px solid var(--lt-accent); outline-offset: 4px; border-radius: var(--lt-radius-small); }
  /* A tab never shrinks: the bar scrolls. A shrunk tab let its name run into the next one. */
  .tabs button { flex: 0 0 auto; white-space: nowrap; min-height: 40px; padding: 6px 14px; background: transparent; border: none; border-bottom: 3px solid transparent; border-radius: var(--lt-radius-small) var(--lt-radius-small) 0 0; color: var(--lt-text-muted); font-weight: 500; }
  .tabs button:hover { color: var(--lt-text); background: var(--lt-tint); }
  .tabs button[aria-selected="true"] { color: var(--lt-primary); border-bottom-color: var(--lt-primary); font-weight: 700; }
  .tabs button .count { font-size: 0.8rem; }

  /* The overview: one tile per area, the number of its entries on it. */
  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px; }
  .tiles button { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; padding: 14px 16px; background: var(--lt-surface); color: var(--lt-text); border: 1px solid var(--lt-border); border-radius: var(--lt-radius); box-shadow: var(--lt-shadow); text-align: left; cursor: pointer; }
  .tiles button:hover { border-color: var(--lt-primary); box-shadow: 0 4px 14px rgba(0, 0, 0, 0.16); }
  .tiles button span { display: block; font-size: 0.85rem; color: var(--lt-text-muted); }
  .tiles button .number { font-size: 1.5rem; font-weight: 700; color: var(--lt-primary); font-variant-numeric: tabular-nums; }

  /* The score of a child (AP87): the level and the points next to its name. */
  .score { display: inline-flex; align-items: center; gap: 6px; margin-left: 8px; }
  .score .level { padding: 2px 8px; border-radius: 999px; background: var(--lt-primary); color: var(--lt-on-primary); font-size: 0.75rem; font-weight: 700; }
  .score .points { color: var(--lt-text-muted); font-size: 0.8rem; font-variant-numeric: tabular-nums; }

  /* The form of the children: the "Jetzt verbinden" button leads here (v0.18.8).
     The block is the target of the jump, so it is focusable, and a jump that
     cannot scroll marks it instead -- a click with no answer looked broken. */
  #rw-children { scroll-margin-top: 12px; }
  #rw-children:focus { outline: none; }
  #rw-children.mark { animation: rw-jump 1.6s ease-out 1; border-color: var(--lt-accent); }
  @keyframes rw-jump {
    0%, 45% { box-shadow: 0 0 0 3px var(--lt-accent); }
    100% { box-shadow: var(--lt-shadow); }
  }

  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.001ms !important; transition-duration: 0.001ms !important; }
    #rw-children.mark { animation: none; }
  }

  ${PANEL_STYLE_MOBILE}
`;
