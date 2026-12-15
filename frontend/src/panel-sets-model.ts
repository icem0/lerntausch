/**
 * The task sets (Aufgabensätze) as the panel reads them.
 *
 * A task set is a named group of tasks with a switch and a list of children
 * (``custom_components/lerntausch/logic/task_sets.py``). A task in **no** set
 * reaches every child whose class it fits; a task in sets reaches only the
 * children of one of its **enabled** sets -- a set without children is for
 * every child.
 */

/** One task set, as the configuration document holds it. */
export interface PanelTaskSet {
  set_id?: string;
  name?: string;
  enabled?: boolean;
  child_ids?: string[];
  task_ids?: string[];
}

/** One task set, ready to be shown. */
export interface PanelTaskSetRow {
  id: string;
  name: string;
  enabled: boolean;
  /** The children the set is assigned to; empty means every child. */
  childIds: string[];
  taskIds: string[];
}

/** A list of ids: the trimmed, non-empty strings of a value. */
export function ids(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value
    .map((item) => (typeof item === "string" ? item.trim() : ""))
    .filter((item) => item !== "");
}

/** One task set of the document, ready to be shown. */
export function taskSetRow(set: PanelTaskSet): PanelTaskSetRow {
  const id = typeof set.set_id === "string" ? set.set_id.trim() : "";
  const name = typeof set.name === "string" ? set.name.trim() : "";
  return {
    id,
    name: name || id,
    enabled: set.enabled !== false,
    childIds: ids(set.child_ids),
    taskIds: ids(set.task_ids),
  };
}
