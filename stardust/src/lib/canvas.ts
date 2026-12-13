export type Point = { x: number; y: number };
export type Stroke = {
  tool: "pen" | "eraser";
  color: string;
  size: number;
  points: Point[];
};

export type CanvasContent = {
  version: 1;
  strokes: Stroke[];
  background: string;
};

export const EMPTY_CONTENT: CanvasContent = {
  version: 1,
  strokes: [],
  background: "#0b0d15",
};

export const MAX_TITLE_LEN = 80;
export const MAX_CONTENT_BYTES = 1_500_000;
export const MAX_THUMBNAIL_BYTES = 400_000;

export function parseContent(raw: unknown): CanvasContent | null {
  if (!raw || typeof raw !== "object") return null;
  const value = raw as Partial<CanvasContent>;
  if (value.version !== 1 || !Array.isArray(value.strokes)) return null;
  if (typeof value.background !== "string") return null;
  return {
    version: 1,
    background: value.background.slice(0, 32),
    strokes: value.strokes.slice(0, 4000).map((stroke) => ({
      tool: stroke?.tool === "eraser" ? "eraser" : "pen",
      color: typeof stroke?.color === "string" ? stroke.color.slice(0, 32) : "#f0f3fa",
      size: Math.min(64, Math.max(1, Number(stroke?.size) || 4)),
      points: Array.isArray(stroke?.points)
        ? stroke.points.slice(0, 4000).map((p) => ({
            x: Number(p?.x) || 0,
            y: Number(p?.y) || 0,
          }))
        : [],
    })),
  };
}

export function byteLength(value: string): number {
  return Buffer.byteLength(value, "utf8");
}
