/**
 * What the children and parents forms of the panel offer, as data (v1.4.0).
 *
 * The document carries it for an admin only: only an admin may add or change a
 * child or a parent, so everybody else sees the lists without the buttons.
 */

import type { PanelDocument } from "./panel-model";

/** The choices, as the document holds them. */
export interface PanelPeople {
  accounts?: { id?: string; name?: string; admin?: boolean }[];
  notify_services?: { id?: string; name?: string }[];
  /** The notify service of every child, empty for none. */
  child_notify?: Record<string, string>;
}

/** One Home Assistant account. */
export interface PeopleAccount {
  id: string;
  name: string;
  admin: boolean;
}

/** The choices, ready to be shown. */
export interface PeopleChoices {
  accounts: PeopleAccount[];
  notifyServices: { id: string; name: string }[];
  childNotify: Record<string, string>;
}

export function resolvePeople(document?: PanelDocument): PeopleChoices | undefined {
  const people = document?.people;
  if (!people) return undefined;
  return {
    accounts: (people.accounts ?? [])
      .filter((one) => one.id)
      .map((one) => ({ id: String(one.id), name: one.name || String(one.id), admin: one.admin === true })),
    notifyServices: (people.notify_services ?? [])
      .filter((one) => one.id)
      .map((one) => ({ id: String(one.id), name: one.name || String(one.id) })),
    childNotify: people.child_notify ?? {},
  };
}

/** The name of an account; its id when the panel does not know it. */
export function accountName(id: string, people?: PeopleChoices): string {
  return people?.accounts.find((one) => one.id === id)?.name ?? id;
}
