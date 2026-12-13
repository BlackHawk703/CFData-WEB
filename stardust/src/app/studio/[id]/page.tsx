import { CanvasEditor } from "@/components/CanvasEditor";

type Props = { params: Promise<{ id: string }> };

export default async function StudioCanvasPage({ params }: Props) {
  const { id } = await params;
  return <CanvasEditor canvasId={id} />;
}
