/**
 * The task sets (Aufgabensätze) as the panel reads them.
 *
 * A task set is a named group of tasks with a switch and a list of children
 * (``custom_components/lerntausch/logic/task_sets.py``). Since v0.16.0 a child
 * gets exactly the tasks of the **enabled** sets ticked for it ("all children"
 * ticks every child, also later ones), minus its exceptions; a task in no set
 * reaches nobody. "Match the class" keeps a set's tasks to the child's class +-1.
 */

/** One task set, as the configuration document holds it. */
export interface PanelTaskSet {
  set_id?: string;
  name?: string;
  enabled?: boolean;
  all_children?: boolean;
  match_grade?: boolean;
  child_ids?: string[];
  task_ids?: string[];
}

/** One task set, ready to be shown. */
export interface PanelTaskSetRow {
  id: string;
  name: string;
  enabled: boolean;
  /** Every child, also the ones added later. */
  allChildren: boolean;
  /** Only the tasks that fit the child's class (+-1). */
  matchGrade: boolean;
  /** The children ticked for the set. */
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
  const childIds = ids(set.child_ids);
  return {
    id,
    name: name || id,
    enabled: set.enabled !== false,
    allChildren: typeof set.all_children === "boolean" ? set.all_children : !childIds.length,
    matchGrade: set.match_grade !== false,
    childIds,
    taskIds: ids(set.task_ids),
  };
}

/** Does the set reach this child (enabled, and ticked or for all)? */
export function setReaches(set: PanelTaskSetRow, childId: string): boolean {
  return set.enabled && (set.allChildren || set.childIds.includes(childId));
}

/** The tasks of the document that are in no set: nobody gets them. */
export function orphanIds(taskIds: string[], sets: PanelTaskSetRow[]): string[] {
  const members = new Set(sets.reduce((all, set) => all.concat(set.taskIds), [] as string[]));
  return taskIds.filter((id) => !members.has(id));
}
