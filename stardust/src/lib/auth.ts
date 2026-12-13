import { requireIdentity } from "../../cursor/identity.js";

export type Viewer = {
  sub: string;
  name: string;
  email: string;
  stage: "production" | "preview";
  kind: string;
};

export async function requireViewer(request: Request): Promise<Viewer | Response> {
  const identity = await requireIdentity(request);
  if (identity instanceof Response) return identity;
  if (identity.kind === "key") {
    return Response.json({ error: "person_required" }, { status: 403 });
  }
  return {
    sub: identity.sub,
    name: identity.name || "创作者",
    email: identity.email || "",
    stage: identity.stage === "preview" ? "preview" : "production",
    kind: identity.kind,
  };
}
