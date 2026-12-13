import Link from "next/link";

export default function HomePage() {
  return (
    <div className="container">
      <header className="site-header">
        <Link href="/" className="logo">
          ✦ 星尘
        </Link>
        <ul className="nav-links">
          <li>
            <a href="#home">首页</a>
          </li>
          <li>
            <a href="#features">功能</a>
          </li>
          <li>
            <a href="#about">关于</a>
          </li>
          <li>
            <Link href="/studio">创作</Link>
          </li>
        </ul>
        <Link href="/studio" className="btn btn-outline btn-compact">
          进入工作室
        </Link>
      </header>

      <main className="page">
        <section className="hero" id="home">
          <h1>
            让创意在
            <br />
            星尘中绽放
          </h1>
          <p>
            极简、快速、富有表现力。为下一代创作者打造的数字画布，一切从简，一切为你。
          </p>
          <div className="hero-actions">
            <Link href="/studio" className="btn btn-primary">
              开始构建
            </Link>
            <a href="#features" className="btn btn-outline">
              了解更多
            </a>
          </div>
        </section>

        <section className="features-section" id="features">
          <div className="section-title">
            <h2>为创造而生</h2>
            <p>三个简单却强大的理由，让你选择在这里开始。</p>
          </div>
          <div className="cards-grid">
            <article className="card">
              <div className="card-icon" aria-hidden="true">
                ⚡
              </div>
              <h3>极速体验</h3>
              <p>基于现代技术栈构建，毫秒级响应。你的想法无需等待，即刻呈现。</p>
            </article>
            <article className="card">
              <div className="card-icon" aria-hidden="true">
                🎨
              </div>
              <h3>无限定制</h3>
              <p>从配色到笔触，一切都可微调。在画布上直接创作，保存后随时回来继续。</p>
            </article>
            <article className="card">
              <div className="card-icon" aria-hidden="true">
                🛡️
              </div>
              <h3>安心可靠</h3>
              <p>作品按账号私有保存。让你专注于创作，而不是担心灵感丢失。</p>
            </article>
          </div>
        </section>

        <section className="about-section" id="about">
          <div className="section-title">
            <h2>关于星尘</h2>
            <p>
              我们相信工具应当隐入背景，让灵感站在台前。星尘是为创作者准备的轻量数字画布。
            </p>
          </div>
        </section>

        <section className="cta-banner" id="contact">
          <h2>准备好点亮星空了吗？</h2>
          <p>打开工作室，新建一张画布，把灵感落成作品。</p>
          <Link href="/studio" className="btn btn-primary btn-cta">
            免费开始创作
          </Link>
        </section>
      </main>

      <footer className="site-footer">
        <div className="footer-copy">© 2026 星尘 · 保留所有权利</div>
        <div className="footer-social">
          <Link href="/studio">工作室</Link>
          <a href="#features">功能</a>
          <a href="#about">关于</a>
        </div>
      </footer>
    </div>
  );
}
