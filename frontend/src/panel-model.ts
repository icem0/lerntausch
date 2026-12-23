/**
 * Types and resolution of the LernTausch config panel (AP21, reworked in **AP80**).
 *
 * The panel is the integration's own page under **Settings > Devices &
 * services**: it shows what the entry is configured to do, because the config
 * subentries -- one little form per object -- make a parent open every single
 * one to see what is configured here.
 *
 * The subentry flows stay the way most of the configuration is changed; the
 * task page also deletes tasks and keeps the task sets (``panel-manage.ts``).
 *
 * The document is the one the WebSocket command ``lerntausch/get_config``
 * returns (``custom_components.lerntausch.ws_config_view``): the **config** of
 * the entry -- the children, the tasks, the rules, the rewards, the ChoreOps
 * mappings, the ChoreOps rewards and the parents. It is not the runtime
 * document of ``lerntausch/get_state`` the panel read until **AP80**: that one
 * knows nothing about the rewards and the ChoreOps half.
 *
 * The resolution below is a **pure function**, so the panel cannot show more
 * than the document carries and the resolution can be tested without a browser
 * (``panel-model.test.ts``).
 */

import {
  type AssignmentPage,
  type PanelAssignment,
  resolveAssignmentPage,
} from "./panel-assignments-model";
import { type PanelTaskSet, type PanelTaskSetRow, ids, taskSetRow } from "./panel-sets-model";
import { type PanelChoreOps, type RewardPage, resolveRewardPage } from "./panel-rewards";
import { type ExercisePage, resolveExercisePage } from "./panel-exercises-model";
import { type PanelPeople, type PeopleChoices, resolvePeople } from "./panel-people-model";

/**
 * The tag name of the panel's web component.
 *
 * It is the name core's frontend creates for the panel
 * (``webcomponent_name`` of ``panel_custom.async_register_panel``), so the
 * backend and the frontend have to name it the same way.
 */
export const PANEL_TYPE = "lerntausch-panel";

/** One child of the entry, as the configuration document holds them. */
export interface PanelChild {
  child_id?: string;
  name?: string;
  /** The class (Jahrgangsstufe) the child is in. */
  grade?: number;
  birth_year?: number | null;
  school_type?: string | null;
  /** The Home Assistant account of the child, if one is linked. */
  ha_user_id?: string | null;
  /** The configured tasks the rotation may offer the child (class, sets, filters). */
  task_ids?: string[];
  /** The tasks of its sets, any class; its exceptions; its calculation switch. */
  set_task_ids?: string[];
  exceptions?: string[];
  generate_math?: boolean;
  /** The child's exercise runs (v0.17.0), newest first. */
  runs?: PanelRun[];
  /** The subject grades of the child (v0.20.0): the average of its runs. */
  subject_grades?: Record<string, number>;
  /** The score of the child (AP87): the points, the level and the day streak. */
  points?: number;
  level?: number;
  day_streak?: number;
}

/** One exercise run of a child (v0.17.0). */
export interface PanelRun {
  run_id?: string;
  exercise_id?: string;
  name?: string;
  status?: string;
  current?: boolean;
  count?: number;
  right?: number;
  wrong?: number;
  /** The grade 1..6 of the finished run (v0.20.0). */
  grade?: number | null;
  /** The grade the run had to reach to pass (v0.20.0). */
  pass_grade?: number | null;
  /** The subject the run counts for (v0.20.0). */
  subject?: string;
  started_at?: string;
  finished_at?: string | null;
  reward?: string;
}

/** One exercise of the entry (v0.17.0), with the tasks it can draw per child. */
export interface PanelExercise {
  exercise_id?: string;
  name?: string;
  enabled?: boolean;
  source?: string;
  task_ids?: string[];
  filter_subject?: string;
  filter_grade?: number | null;
  filter_school_type?: string;
  filter_tags?: string[];
  filter_set_ids?: string[];
  filter_lang?: string;
  count?: number;
  repeat?: string;
  retry_minutes?: number;
  require_approval?: boolean;
  period_weekday?: number;
  period_day?: number;
  period_time?: string;
  legacy_sets?: boolean;
  available?: Record<string, number>;
}

/** One task of the entry, as the configuration document holds them. */
export interface PanelTask {
  task_id?: string;
  kind?: string;
  /** The question of the task -- the payload itself never travels. */
  question?: string;
  /** The title of the task, when it has one. */
  title?: string | null;
  /** The school type the task is written for (``gymnasium`` …). */
  school_type?: string | null;
  /** The class the task is meant for. */
  grade?: number | null;
  /** The Fach of a catalog task (``math``, ``geography`` …), ``null`` otherwise. */
  subject?: string | null;
  /** The tags of the task: its own and the ones the catalog gives it. */
  tags?: string[];
  /** Only the tags stored with the task (the ones the parent can change). */
  own_tags?: string[];
  /** The language the task is written in (``de``, ``en`` …), when it names one. */
  lang?: string | null;
  /** The picture of the task (a path or an https URL). */
  image?: string | null;
  /** How the result is to be entered (``12,4 g``). */
  solution_hint?: string | null;
  /** The tip the child can ask for. */
  tip?: string | null;
  /** The options of a choice task, without which one is right. */
  options?: string[];
  /** The task sets the task belongs to. */
  sets?: string[];
}

/** One rule of the entry, as the configuration document holds them. */
export interface PanelRule {
  rule_id?: string;
  privilege?: string;
  task_ids?: string[];
  max_attempts?: number;
  expiry_minutes?: number;
  lockout_minutes?: number;
  require_approval?: boolean;
}

/** One reward of the entry: the entity action behind a privilege (AP60). */
export interface PanelReward {
  privilege?: string;
  entity_id?: string;
  action?: string;
  value?: string | null;
  revert_action?: string | null;
}

/** One ChoreOps mapping of the entry (AP75). */
export interface PanelLink {
  child_id?: string;
  choreops_entry_id?: string;
  privilege?: string;
  user_name?: string;
  reward_name?: string;
  cost_override?: number | null;
  bonus_name?: string | null;
}

/** One ChoreOps reward of the entry (AP79). */
export interface PanelChoreOpsReward {
  privilege?: string;
  choreops_entry_id?: string;
  reward_name?: string;
  cost_override?: number | null;
}

/** One parent of the entry (AP55). */
export interface PanelParent {
  parent_id?: string;
  ha_user_id?: string;
  notify_service?: string | null;
  notify_enabled?: boolean;
  /** Whether a note reaches this parent at all (a switch on a targetless parent does not). */
  notify_active?: boolean;
  own_view?: boolean;
}

/**
 * The document the panel reads.
 *
 * It is the configuration of the entry -- and only the configuration: no open
 * challenge, no recorded answer, no unlocked privilege.
 */
export interface PanelDocument {
  children?: PanelChild[];
  tasks?: PanelTask[];
  rules?: PanelRule[];
  rewards?: PanelReward[];
  choreops_links?: PanelLink[];
  choreops_rewards?: PanelChoreOpsReward[];
  parents?: PanelParent[];
  repair_issues?: string[];
  task_sets?: PanelTaskSet[];
  /** The ChoreOps instances and the names they offer (the rewards page). */
  choreops?: PanelChoreOps;
  /** The rewards (v0.17.0): names only, an exercise gives them. */
  reward_defs?: string[];
  /** What the children and parents forms offer; admins only (v1.4.0). */
  people?: PanelPeople;
  exercises?: PanelExercise[];
  /** The assignments of the entry (v0.20.0). */
  assignments?: PanelAssignment[];
}

/** The part of `hass` the panel reads. */
export interface PanelHass {
  language?: string;
  /**
   * Whether the frontend is connected to the backend.
   *
   * The panel reads the document over the websocket, and a read that starts
   * before the connection is up never gets an answer -- so the panel waits
   * for the connection instead of asking into the void (**AP80**).
   */
  connected?: boolean;
  /** How Home Assistant shows its sidebar: "docked", "auto" or "always_hidden". */
  dockedSidebar?: string;
  callWS<T = unknown>(message: Record<string, unknown>): Promise<T>;
  loadBackendTranslation?(
    category: string,
    domain?: string | string[],
  ): Promise<(key: string) => string>;
}

/** The panel the frontend hands to the element. */
export interface PanelInfo {
  url_path?: string;
  title?: string;
  /**
   * The config the backend registered the panel with.
   *
   * It carries the id of the entry the panel belongs to, so the panel reads
   * that entry's document and not the one of another family.
   */
  config?: { config_entry_id?: string };
}

/** One child, ready to be shown. */
export interface PanelChildRow {
  id: string;
  name: string;
  /** The linked Home Assistant account -- empty when none is linked. */
  account: string;
  grade?: number;
  birthYear?: number;
  schoolType?: string;
  /** The configured tasks the rotation may offer the child. */
  taskIds: string[];
  /** The tasks of the child's sets, whatever their class (v0.16.0). */
  setTaskIds: string[];
  /** The tasks hidden for this child alone. */
  exceptions: string[];
  /** Generated arithmetic when no task of its sets fits. */
  generateMath: boolean;
  /** The score of the child (AP87): the points, the level and the day streak. */
  points?: number;
  level?: number;
  dayStreak?: number;
}

/** One task, ready to be shown. */
export interface PanelTaskRow {
  id: string;
  question: string;
  /** The title of the task -- empty when it has none. */
  title: string;
  /** The school type key -- empty when the task names none. */
  schoolType: string;
  kind: string;
  /** The class the task is meant for, when it names one. */
  grade?: number;
  /** The Fach of the task -- empty when it has none. */
  subject: string;
  tags: string[];
  /** The tags stored with the task: the ones that can be renamed or deleted. */
  ownTags: string[];
  /** The language of the task -- empty when it names none. */
  lang: string;
  /** The picture of the task -- empty when it has none. */
  image: string;
  /** How the result is to be entered -- empty when the task has no hint. */
  solutionHint: string;
  /** The tip the child can ask for -- empty when the task has none. */
  tip: string;
  /** What the child chooses from -- empty when the task is answered with text. */
  options: string[];
  /** The privileges of the rules that name this task. */
  privileges: string[];
  /** The ids of the task sets the task belongs to. */
  sets: string[];
}

/** One rule, ready to be shown. */
export interface PanelRuleRow {
  id: string;
  privilege: string;
  /** The questions of the tasks the rule names. */
  tasks: string[];
  maxAttempts?: number;
  expiryMinutes?: number;
  lockoutMinutes?: number;
  requiresApproval: boolean;
}

/** One reward, ready to be shown. */
export interface PanelRewardRow {
  privilege: string;
  entity: string;
  action: string;
  value: string;
  revert: string;
}

/** One ChoreOps mapping, ready to be shown. */
export interface PanelLinkRow {
  child: string;
  privilege: string;
  user: string;
  reward: string;
  /** The price override -- empty when the reward costs what ChoreOps says. */
  cost: string;
  bonus: string;
}

/** One ChoreOps reward, ready to be shown. */
export interface PanelChoreOpsRewardRow {
  privilege: string;
  reward: string;
  /** The price override -- empty when the reward costs what ChoreOps says. */
  cost: string;
}

/** One parent, ready to be shown. */
export interface PanelParentRow {
  id: string;
  account: string;
  notify: string;
  notifyEnabled: boolean;
  ownView: boolean;
}

/** What the panel may show for one document. */
export interface PanelResolution {
  /**
   * Whether the document carries a configuration at all.
   *
   * The command that hands the document out is parent-only, so a viewer
   * without the parent's rights never gets one -- the panel says so instead of
   * showing an empty page.
   */
  isParent: boolean;
  children: PanelChildRow[];
  tasks: PanelTaskRow[];
  taskSets: PanelTaskSetRow[];
  rules: PanelRuleRow[];
  rewards: PanelRewardRow[];
  choreopsLinks: PanelLinkRow[];
  choreopsRewards: PanelChoreOpsRewardRow[];
  parents: PanelParentRow[];
  repairIssues: string[];
  /** The rewards page: rewards, their ChoreOps reward and the children's connection. */
  rewardPage: RewardPage;
  /** The exercises page (v0.17.0). */
  exercisePage: ExercisePage;
  /** The assignments page (v0.20.0). */
  assignmentPage: AssignmentPage;
  /** What the children and parents forms offer; only an admin gets it (v1.4.0). */
  people?: PeopleChoices;
}

function text(value: unknown): string {
  // A trimmed string, or an empty string for anything else.
  if (typeof value !== "string") return "";
  return value.trim();
}

function optionalNumber(value: unknown): number | undefined {
  // A number, or undefined when the value is not one.
  if (typeof value !== "number" || Number.isNaN(value)) return undefined;
  return value;
}

function list<T>(value: unknown): T[] {
  // The value as a list, or an empty list when it is not one.
  return Array.isArray(value) ? (value as T[]) : [];
}

/** One child of the document, ready to be shown. */
function childRow(child: PanelChild): PanelChildRow {
  const id = text(child.child_id);
  return {
    id,
    name: text(child.name) || id,
    account: text(child.ha_user_id),
    grade: optionalNumber(child.grade),
    birthYear: optionalNumber(child.birth_year),
    schoolType: text(child.school_type) || undefined,
    taskIds: ids(child.task_ids),
    setTaskIds: ids(child.set_task_ids ?? child.task_ids),
    exceptions: ids(child.exceptions),
    generateMath: child.generate_math !== false,
    points: optionalNumber(child.points),
    level: optionalNumber(child.level),
    dayStreak: optionalNumber(child.day_streak),
  };
}

/** One task of the document, ready to be shown. */
function taskRow(task: PanelTask, privileges: Map<string, string[]>): PanelTaskRow {
  const id = text(task.task_id);
  return {
    id,
    question: text(task.question),
    title: text(task.title),
    schoolType: text(task.school_type),
    kind: text(task.kind),
    grade: optionalNumber(task.grade),
    subject: text(task.subject),
    tags: list<unknown>(task.tags)
      .map((tag) => text(tag))
      .filter((tag) => tag !== ""),
    ownTags: list<unknown>(task.own_tags)
      .map((tag) => text(tag))
      .filter((tag) => tag !== ""),
    lang: text(task.lang),
    image: text(task.image),
    solutionHint: text(task.solution_hint),
    tip: text(task.tip),
    options: list<unknown>(task.options).map((one) => String(one)),
    privileges: privileges.get(id) ?? [],
    sets: ids(task.sets),
  };
}

/**
 * One rule of the document, ready to be shown.
 *
 * The tasks a rule names are shown as the **questions** of those tasks: the
 * ids are slugs a parent never typed and never saw.
 */
function ruleRow(rule: PanelRule, questions: Map<string, string>): PanelRuleRow {
  const ids = Array.isArray(rule.task_ids) ? rule.task_ids : [];
  return {
    id: text(rule.rule_id),
    privilege: text(rule.privilege),
    tasks: ids.map((id) => questions.get(text(id)) ?? text(id)),
    maxAttempts: optionalNumber(rule.max_attempts),
    expiryMinutes: optionalNumber(rule.expiry_minutes),
    lockoutMinutes: optionalNumber(rule.lockout_minutes),
    requiresApproval: rule.require_approval === true,
  };
}

/** One reward of the document, ready to be shown. */
function rewardRow(reward: PanelReward): PanelRewardRow {
  return {
    privilege: text(reward.privilege),
    entity: text(reward.entity_id),
    action: text(reward.action),
    value: text(reward.value),
    revert: text(reward.revert_action),
  };
}

/** One ChoreOps mapping of the document, ready to be shown. */
function linkRow(link: PanelLink): PanelLinkRow {
  const cost = optionalNumber(link.cost_override);
  return {
    child: text(link.child_id),
    privilege: text(link.privilege),
    user: text(link.user_name),
    reward: text(link.reward_name),
    cost: cost === undefined ? "" : String(cost),
    bonus: text(link.bonus_name),
  };
}

/** One ChoreOps reward of the document, ready to be shown. */
function choreopsRewardRow(reward: PanelChoreOpsReward): PanelChoreOpsRewardRow {
  const cost = optionalNumber(reward.cost_override);
  return {
    privilege: text(reward.privilege),
    reward: text(reward.reward_name),
    cost: cost === undefined ? "" : String(cost),
  };
}

/** One parent of the document, ready to be shown. */
function parentRow(parent: PanelParent): PanelParentRow {
  return {
    id: text(parent.parent_id) || text(parent.ha_user_id),
    account: text(parent.ha_user_id),
    notify: text(parent.notify_service),
    // The switch on its own would say "on" for a parent without a target, which
    // reaches nobody -- the backend sends what actually happens.
    notifyEnabled: parent.notify_active === true,
    ownView: parent.own_view === true,
  };
}

/**
 * Resolve one document into the lists the panel shows.
 *
 * The function is pure, so the resolution can be tested without a browser
 * (see ``panel-model.test.ts``) -- and so the panel cannot show more than the
 * document carries.
 */
export function resolvePanel(document?: PanelDocument): PanelResolution {
  const children = list<PanelChild>(document?.children);
  const tasks = list<PanelTask>(document?.tasks);
  const rules = list<PanelRule>(document?.rules);
  const questions = new Map<string, string>();
  for (const task of tasks) {
    const id = text(task.task_id);
    if (id) questions.set(id, text(task.question));
  }
  // Which rules name a task: the task page shows where a task is used.
  const privileges = new Map<string, string[]>();
  for (const rule of rules) {
    const privilege = text(rule.privilege);
    for (const id of list<unknown>(rule.task_ids)) {
      const key = text(id);
      const known = privileges.get(key) ?? [];
      if (privilege && !known.includes(privilege)) known.push(privilege);
      privileges.set(key, known);
    }
  }
  const issues = list<string>(document?.repair_issues);
  return {
    // The command is parent-only, so a document that carries no key at all is
    // not a parent's document: the panel says so instead of showing nothing.
    isParent: document !== undefined && document !== null,
    children: children.map(childRow),
    tasks: tasks.map((task) => taskRow(task, privileges)),
    taskSets: list<PanelTaskSet>(document?.task_sets).map(taskSetRow),
    rules: rules.map((rule) => ruleRow(rule, questions)),
    rewards: list<PanelReward>(document?.rewards).map(rewardRow),
    choreopsLinks: list<PanelLink>(document?.choreops_links).map(linkRow),
    choreopsRewards: list<PanelChoreOpsReward>(document?.choreops_rewards).map(
      choreopsRewardRow,
    ),
    parents: list<PanelParent>(document?.parents).map(parentRow),
    repairIssues: issues.map((issue) => text(issue)).filter((issue) => issue !== ""),
    rewardPage: resolveRewardPage(document),
    exercisePage: resolveExercisePage(document),
    assignmentPage: resolveAssignmentPage(document),
    people: resolvePeople(document),
  };
}
