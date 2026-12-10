import type { APIRoute } from "astro";
import { add, list } from "../../lib/store";

export const GET: APIRoute = async () => Response.json(await list());

export const POST: APIRoute = async ({ request }) => {
  const { title } = (await request.json()) as { title: string };
  await add(title);
  return new Response(null, { status: 201 });
};
