import { randomUUID } from "node:crypto";
import { requireViewer } from "@/lib/auth";
import { EMPTY_CONTENT, MAX_TITLE_LEN } from "@/lib/canvas";
import { sql } from "@/lib/db";

type CanvasRow = {
  id: string;
  title: string;
  thumbnail: string | null;
  updated_at: string;
  created_at: string;
};

export async function GET(request: Request) {
  const viewer = await requireViewer(request);
  if (viewer instanceof Response) return viewer;

  const rows = await sql<CanvasRow>(
    `select id, title, thumbnail, updated_at, created_at
     from canvases
     where owner_sub = $1 and stage = $2
     order by updated_at desc
     limit 100`,
    [viewer.sub, viewer.stage],
  );

  return Response.json(
    { canvases: rows },
    { headers: { "cache-control": "private, no-store" } },
  );
}

export async function POST(request: Request) {
  const viewer = await requireViewer(request);
  if (viewer instanceof Response) return viewer;

  let body: { title?: string } = {};
  try {
    body = await request.json();
  } catch {
    body = {};
  }

  const title = (body.title?.trim() || "未命名画布").slice(0, MAX_TITLE_LEN);
  const id = randomUUID();

  await sql(
    `insert into canvases (id, owner_sub, stage, title, content)
     values ($1, $2, $3, $4, $5::jsonb)`,
    [id, viewer.sub, viewer.stage, title, JSON.stringify(EMPTY_CONTENT)],
  );

  return Response.json(
    { id, title },
    { status: 201, headers: { "cache-control": "private, no-store" } },
  );
}
