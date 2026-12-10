// Bookmarks are kept in bookmarks.json in the folder DATA_DIR names: an array of { "title": string }.
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

export interface Bookmark {
  title: string;
}

const file = () => join(process.env.DATA_DIR ?? "data", "bookmarks.json");

export async function list(): Promise<Bookmark[]> {
  try {
    return JSON.parse(await readFile(file(), "utf8")) as Bookmark[];
  } catch {
    return [];
  }
}

export async function add(title: string): Promise<void> {
  const all = await list();
  await mkdir(process.env.DATA_DIR ?? "data", { recursive: true });
  await writeFile(file(), JSON.stringify([...all, { title }]));
}
