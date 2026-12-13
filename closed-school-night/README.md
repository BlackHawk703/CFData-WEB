# 闭校夜

浏览器可玩的**原创**校园追踪恐怖短篇 Demo。

灵感来自《白色情人节》一类「手电探索 + 解谜 + 不可击杀追猎者」的类型玩法，**不是**该系列的资源/剧情复制品。

## 运行

```bash
cd closed-school-night
npm install
npm run dev
```

打开终端提示的本地地址（默认 `http://127.0.0.1:5188`）。

## 部署到 Cloudflare Workers

静态资源 Worker（`wrangler.jsonc` → `assets.directory: ./dist`）：

```bash
npm run deploy
```

线上地址：https://closed-school-night.sdy9gm85nd.workers.dev

## 目标流程（防剧透略）

1. 在教室找板书与纸条，解开办公室密码锁  
2. 取回笔记本（此后校工开始巡视）  
3. 在准备室取得钥匙与保险片，打开档案室 / 配电间  
4. 集齐三枚校徽碎片，打开天台通道  
5. 在天台回答那个问题——真话与谎言通向不同结局  

## 操作

| 键 | 作用 |
| --- | --- |
| WASD | 移动 |
| Shift | 跑 |
| Ctrl | 蹲 |
| R | 手电 |
| F | 相机闪光（眩晕，胶卷有限） |
| E | 交互 |
| I / M / Esc | 背包 / 地图 / 暂停 |
