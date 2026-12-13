import { requireViewer } from "@/lib/auth";

export async function GET(request: Request) {
  const viewer = await requireViewer(request);
  if (viewer instanceof Response) return viewer;
  return Response.json(
    { name: viewer.name, email: viewer.email, stage: viewer.stage },
    { headers: { "cache-control": "private, no-store" } },
  );
}
