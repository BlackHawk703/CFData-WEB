"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, useTransition } from "react";

type CanvasItem = {
  id: string;
  title: string;
  thumbnail: string | null;
  updated_at: string;
};

type Me = { name: string; email: string; stage: string };

export function StudioHome() {
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [canvases, setCanvases] = useState<CanvasItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [pending, startTransition] = useTransition();

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [meRes, listRes] = await Promise.all([
          fetch("/api/me", { cache: "no-store" }),
          fetch("/api/canvases", { cache: "no-store" }),
        ]);
        if (!meRes.ok || !listRes.ok) {
          throw new Error("无法加载工作室，请确认已登录。");
        }
        const meJson = (await meRes.json()) as Me;
        const listJson = (await listRes.json()) as { canvases: CanvasItem[] };
        if (!cancelled) {
          setMe(meJson);
          setCanvases(listJson.canvases);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "加载失败");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  function createCanvas() {
    startTransition(async () => {
      setError(null);
      const res = await fetch("/api/canvases", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ title: "未命名画布" }),
      });
      if (!res.ok) {
        setError("创建画布失败");
        return;
      }
      const data = (await res.json()) as { id: string };
      router.push(`/studio/${data.id}`);
    });
  }

  async function removeCanvas(id: string) {
    const ok = window.confirm("确定删除这张画布吗？");
    if (!ok) return;
    const res = await fetch(`/api/canvases/${id}`, { method: "DELETE" });
    if (!res.ok) {
      setError("删除失败");
      return;
    }
    setCanvases((prev) => prev.filter((c) => c.id !== id));
  }

  return (
    <div className="container">
      <header className="site-header">
        <Link href="/" className="logo">
          ✦ 星尘
        </Link>
        <ul className="nav-links">
          <li>
            <Link href="/">首页</Link>
          </li>
          <li>
            <Link href="/studio">工作室</Link>
          </li>
        </ul>
        <button className="btn btn-primary btn-compact" onClick={createCanvas} disabled={pending}>
          {pending ? "创建中…" : "新建画布"}
        </button>
      </header>

      <main className="page">
        <div className="studio-top">
          <div>
            <h1>创作工作室</h1>
            <p className="muted">
              {me
                ? `你好，${me.name} · 作品会保存到你的账号`
                : "加载中…"}
              {me?.stage === "preview" ? " · 预览环境" : ""}
            </p>
          </div>
        </div>

        {error ? <p className="status-line">{error}</p> : null}
        {loading ? <p className="status-line">正在载入画布…</p> : null}

        {!loading && canvases.length === 0 ? (
          <div className="empty-state">
            <p>还没有作品。点「新建画布」开始第一笔创作。</p>
            <button className="btn btn-primary" style={{ marginTop: 20 }} onClick={createCanvas}>
              新建画布
            </button>
          </div>
        ) : null}

        <div className="canvas-grid">
          {canvases.map((item) => (
            <div key={item.id} className="canvas-tile">
              <Link href={`/studio/${item.id}`}>
                {item.thumbnail ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img className="canvas-tile-thumb" src={item.thumbnail} alt="" />
                ) : (
                  <div className="canvas-tile-thumb" />
                )}
              </Link>
              <div className="canvas-tile-body">
                <h3>{item.title}</h3>
                <p className="muted">
                  {new Date(item.updated_at).toLocaleString("zh-CN", {
                    timeZone: "Asia/Shanghai",
                  })}
                </p>
                <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
                  <Link href={`/studio/${item.id}`} className="btn btn-outline btn-compact">
                    打开
                  </Link>
                  <button
                    className="btn btn-outline btn-compact"
                    onClick={() => removeCanvas(item.id)}
                    type="button"
                  >
                    删除
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
