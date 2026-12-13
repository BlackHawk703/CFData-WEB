import { requireViewer } from "@/lib/auth";
import {
  MAX_CONTENT_BYTES,
  MAX_THUMBNAIL_BYTES,
  MAX_TITLE_LEN,
  byteLength,
  parseContent,
} from "@/lib/canvas";
import { sql } from "@/lib/db";

type CanvasRow = {
  id: string;
  title: string;
  content: unknown;
  thumbnail: string | null;
  updated_at: string;
  created_at: string;
};

type Params = { params: Promise<{ id: string }> };

function isUuid(id: string): boolean {
  return /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(
    id,
  );
}

export async function GET(request: Request, { params }: Params) {
  const viewer = await requireViewer(request);
  if (viewer instanceof Response) return viewer;
  const { id } = await params;
  if (!isUuid(id)) return Response.json({ error: "not_found" }, { status: 404 });

  const rows = await sql<CanvasRow>(
    `select id, title, content, thumbnail, updated_at, created_at
     from canvases
     where id = $1 and owner_sub = $2 and stage = $3
     limit 1`,
    [id, viewer.sub, viewer.stage],
  );
  const row = rows[0];
  if (!row) return Response.json({ error: "not_found" }, { status: 404 });

  return Response.json(row, { headers: { "cache-control": "private, no-store" } });
}

export async function PUT(request: Request, { params }: Params) {
  const viewer = await requireViewer(request);
  if (viewer instanceof Response) return viewer;
  const { id } = await params;
  if (!isUuid(id)) return Response.json({ error: "not_found" }, { status: 404 });

  let body: { title?: string; content?: unknown; thumbnail?: string | null };
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "invalid_json" }, { status: 400 });
  }

  const title = (body.title?.trim() || "未命名画布").slice(0, MAX_TITLE_LEN);
  const content = parseContent(body.content);
  if (!content) return Response.json({ error: "invalid_content" }, { status: 400 });

  const contentJson = JSON.stringify(content);
  if (byteLength(contentJson) > MAX_CONTENT_BYTES) {
    return Response.json({ error: "content_too_large" }, { status: 413 });
  }

  let thumbnail: string | null = null;
  if (typeof body.thumbnail === "string" && body.thumbnail.startsWith("data:image/")) {
    if (byteLength(body.thumbnail) > MAX_THUMBNAIL_BYTES) {
      return Response.json({ error: "thumbnail_too_large" }, { status: 413 });
    }
    thumbnail = body.thumbnail;
  }

  const rows = await sql<{ id: string; updated_at: string }>(
    `update canvases
     set title = $1,
         content = $2::jsonb,
         thumbnail = coalesce($3, thumbnail),
         updated_at = now()
     where id = $4 and owner_sub = $5 and stage = $6
     returning id, updated_at`,
    [title, contentJson, thumbnail, id, viewer.sub, viewer.stage],
  );

  if (!rows[0]) return Response.json({ error: "not_found" }, { status: 404 });
  return Response.json(rows[0], { headers: { "cache-control": "private, no-store" } });
}

export async function DELETE(request: Request, { params }: Params) {
  const viewer = await requireViewer(request);
  if (viewer instanceof Response) return viewer;
  const { id } = await params;
  if (!isUuid(id)) return Response.json({ error: "not_found" }, { status: 404 });

  const rows = await sql<{ id: string }>(
    `delete from canvases
     where id = $1 and owner_sub = $2 and stage = $3
     returning id`,
    [id, viewer.sub, viewer.stage],
  );
  if (!rows[0]) return Response.json({ error: "not_found" }, { status: 404 });
  return new Response(null, { status: 204 });
}
