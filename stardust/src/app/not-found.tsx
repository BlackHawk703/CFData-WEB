import Link from "next/link";

export default function NotFound() {
  return (
    <div className="container" style={{ padding: "80px 24px", textAlign: "center" }}>
      <Link href="/" className="logo" style={{ display: "inline-block", marginBottom: 24 }}>
        ✦ 星尘
      </Link>
      <h1 style={{ fontSize: "2rem", marginBottom: 12 }}>页面不存在</h1>
      <p className="muted" style={{ marginBottom: 28 }}>
        这个地址没有对应内容，回到首页或工作室继续创作。
      </p>
      <div style={{ display: "flex", gap: 12, justifyContent: "center", flexWrap: "wrap" }}>
        <Link href="/" className="btn btn-outline">
          首页
        </Link>
        <Link href="/studio" className="btn btn-primary">
          进入工作室
        </Link>
      </div>
    </div>
  );
}
