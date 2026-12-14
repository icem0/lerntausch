/**
 * The pictures of the task page: upload one per task, or take it away.
 *
 * The browser reads the picked file as a ``data:`` URL and hands it to
 * ``lerntausch/set_task_image``; the backend checks the bytes (PNG, JPEG,
 * WebP or GIF, at most 2 MB), stores them and keeps the path in the task.
 */

import { errorText } from "./panel-exchange";
import type { PanelHass } from "./panel-model";
import type { PanelStrings } from "./panel-strings";

export const CMD_SET_TASK_IMAGE = "lerntausch/set_task_image";
export const MAX_IMAGE_BYTES = 2 * 1024 * 1024;
export const IMAGE_ACCEPT = "image/png,image/jpeg,image/webp,image/gif";

/** The message that stores (``image``) or removes (``null``) the picture of a task. */
export function imageMessage(
  entryId: string | undefined,
  taskId: string,
  image: string | null,
): Record<string, unknown> {
  return {
    type: CMD_SET_TASK_IMAGE,
    task_id: taskId,
    image,
    ...(entryId ? { config_entry_id: entryId } : {}),
  };
}

/** Read a file as a ``data:`` URL. */
export function readDataUrl(file: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result ?? ""));
    reader.onerror = () => reject(reader.error ?? new Error("read failed"));
    reader.readAsDataURL(file);
  });
}

/**
 * Store or remove the picture of one task; answers the error in words, or nothing.
 *
 * A file over the limit is refused here already, so it never travels.
 */
export async function setTaskImage(
  hass: PanelHass,
  entryId: string | undefined,
  taskId: string,
  file: Blob | null,
  strings: PanelStrings,
  read: (file: Blob) => Promise<string> = readDataUrl,
): Promise<string | undefined> {
  if (file && file.size > MAX_IMAGE_BYTES) return strings.imageTooLarge;
  try {
    const image = file ? await read(file) : null;
    await hass.callWS(imageMessage(entryId, taskId, image));
    return undefined;
  } catch (error) {
    return errorText(error);
  }
}
