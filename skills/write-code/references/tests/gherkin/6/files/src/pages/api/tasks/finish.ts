import type { APIRoute } from "astro";
import { finish } from "../../../lib/tasks";

// POST /api/tasks/finish {"title": string} marks the task done and answers 200 with it: {"id", "title", "done": true}.
export const POST: APIRoute = async ({ request }) => {
  const { title } = (await request.json()) as { title: string };
  const task = finish(title);
  return task ? Response.json(task) : new Response(null, { status: 404 });
};
