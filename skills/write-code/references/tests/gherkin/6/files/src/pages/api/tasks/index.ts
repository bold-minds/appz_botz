import type { APIRoute } from "astro";
import { open } from "../../../lib/tasks";

// POST /api/tasks {"title": string} opens a task and answers 201 with it: {"id", "title", "done": false}.
export const POST: APIRoute = async ({ request }) => {
  const { title } = (await request.json()) as { title: string };
  return Response.json(open(title), { status: 201 });
};
