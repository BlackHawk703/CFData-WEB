import { AudioBus } from './audio.js';
import { TILE, T, buildSchoolMap, blocksMovement, floorColor } from './map.js';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const dist = (ax, ay, bx, by) => Math.hypot(ax - bx, ay - by);
const lerp = (a, b, t) => a + (b - a) * t;

export class Game {
  /**
   * @param {HTMLCanvasElement} canvas
   * @param {Record<string, HTMLElement>} ui
   */
  constructor(canvas, ui) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.ui = ui;
    this.audio = new AudioBus();
    this.keys = new Set();
    this.pointerMove = { x: 0, y: 0 };
    this.running = false;
    this.paused = false;
    this.mode = 'title'; // title | play | ending
    this.last = 0;
    this.toastTimer = 0;
    this.nearEntity = null;
    this.modalOpen = false;
    this.cam = { x: 0, y: 0 };
    this.shake = 0;
    this.storyFlags = {
      stalkerActive: false,
      toldTruth: null,
      foundNotebook: false,
    };
    this.resetWorld();
    this.bindInput();
    this.resize();
    window.addEventListener('resize', () => this.resize());
    requestAnimationFrame((t) => this.frame(t));
  }

  resetWorld() {
    const map = buildSchoolMap();
    this.map = map;
    this.player = {
      x: map.spawn.x,
      y: map.spawn.y,
      vx: 0,
      vy: 0,
      hp: 100,
      stamina: 100,
      crouch: false,
      flashlight: true,
      film: 2,
      inv: /** @type {{id:string,name:string,desc:string}[]} */ ([]),
      notes: /** @type {{id:string,title:string,text:string}[]} */ ([]),
      radius: 0.28,
    };
    this.stalker = {
      x: map.stalkerSpawn.x,
      y: map.stalkerSpawn.y,
      state: 'patrol', // patrol | investigate | chase | stunned
      target: null,
      wait: 0,
      stun: 0,
      pathT: 0,
      facing: 0,
      speed: 2.15,
    };
    this.patrol = [
      { x: 10, y: 17.5 },
      { x: 24, y: 17.5 },
      { x: 38, y: 17.5 },
      { x: 38, y: 5 },
      { x: 24, y: 5 },
      { x: 10, y: 5 },
      { x: 10, y: 29 },
      { x: 24, y: 29 },
      { x: 38, y: 29 },
    ];
    this.patrolIndex = 0;
    this.entities = map.entities.map((e) => ({ ...e, taken: false }));
    this.doors = { ...Object.fromEntries(Object.entries(map.doors).map(([k, v]) => [k, { ...v }])) };
    this.doorOpenMap = this.buildDoorOpenLookup();
    this.storyFlags = {
      stalkerActive: false,
      toldTruth: null,
      foundNotebook: false,
    };
    this.setObjective('进入教学楼，找回落在办公室的笔记本。');
    this.updateHud();
  }

  buildDoorOpenLookup() {
    /** @type {Record<string, boolean>} */
    const open = {};
    for (const d of Object.values(this.doors)) {
      open[`${d.x},${d.y}`] = !!d.open;
    }
    return open;
  }

  bindInput() {
    window.addEventListener('keydown', (e) => {
      const tag = document.activeElement?.tagName || '';
      if (tag === 'INPUT' || tag === 'TEXTAREA') return;
      const k = e.key.toLowerCase();
      // Overlay shortcuts still work while inventory/map/modal are open.
      if (this.mode === 'play' && this.modalOpen) {
        if (k === 'i') {
          this.ui.toggleInventory?.();
          return;
        }
        if (k === 'm') {
          this.ui.toggleMap?.();
          return;
        }
        if (k === 'escape') {
          this.ui.closeOverlaysOrPause?.();
          return;
        }
        // Block movement / E / R / F so they don't leak into inputs or gameplay.
        return;
      }
      if (['arrowup', 'arrowdown', 'arrowleft', 'arrowright', ' '].includes(k) || k === 'shift') {
        e.preventDefault();
      }
      this.keys.add(k);
      if (this.mode === 'play') {
        if (k === 'e') this.tryInteract();
        if (k === 'r') this.toggleFlashlight();
        if (k === 'f') this.useFlash();
        if (k === 'i') this.ui.toggleInventory?.();
        if (k === 'm') this.ui.toggleMap?.();
        if (k === 'escape') this.ui.closeOverlaysOrPause?.();
      }
    });
    window.addEventListener('keyup', (e) => {
      this.keys.delete(e.key.toLowerCase());
      if (e.key === 'Control') this.keys.delete('control');
    });

    this.canvas.addEventListener('pointerdown', (e) => {
      if (this.mode !== 'play' || this.modalOpen) return;
      const world = this.screenToWorld(e.clientX, e.clientY);
      if (this.nearEntity && dist(world.x, world.y, this.nearEntity.x, this.nearEntity.y) < 1.2) {
        this.tryInteract();
      }
    });

    // Mobile stick
    const stick = document.getElementById('stick');
    const knob = document.getElementById('knob');
    if (stick && knob) {
      let active = false;
      const update = (clientX, clientY) => {
        const rect = stick.getBoundingClientRect();
        const cx = rect.left + rect.width / 2;
        const cy = rect.top + rect.height / 2;
        let dx = clientX - cx;
        let dy = clientY - cy;
        const max = rect.width * 0.35;
        const len = Math.hypot(dx, dy) || 1;
        if (len > max) {
          dx = (dx / len) * max;
          dy = (dy / len) * max;
        }
        knob.style.transform = `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px))`;
        this.pointerMove.x = dx / max;
        this.pointerMove.y = dy / max;
      };
      stick.addEventListener('pointerdown', (e) => {
        active = true;
        stick.setPointerCapture(e.pointerId);
        update(e.clientX, e.clientY);
      });
      stick.addEventListener('pointermove', (e) => {
        if (active) update(e.clientX, e.clientY);
      });
      const end = () => {
        active = false;
        this.pointerMove.x = 0;
        this.pointerMove.y = 0;
        knob.style.transform = 'translate(-50%, -50%)';
      };
      stick.addEventListener('pointerup', end);
      stick.addEventListener('pointercancel', end);
    }

    document.querySelectorAll('.mob-btns button').forEach((btn) => {
      btn.addEventListener('click', () => {
        const act = btn.getAttribute('data-act');
        if (act === 'interact') this.tryInteract();
        if (act === 'flash') this.useFlash();
        if (act === 'light') this.toggleFlashlight();
        if (act === 'crouch') this.player.crouch = !this.player.crouch;
      });
    });
  }

  resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = this.canvas.clientWidth || window.innerWidth;
    const h = this.canvas.clientHeight || window.innerHeight;
    this.canvas.width = Math.floor(w * dpr);
    this.canvas.height = Math.floor(h * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.viewW = w;
    this.viewH = h;
  }

  start() {
    this.resetWorld();
    this.mode = 'play';
    this.running = true;
    this.paused = false;
    this.audio.startAmbience();
    this.audio.beep(220, 0.1, 'sine', 0.05);
    this.toast('铁门在身后合上。手电还剩半管电。');
  }

  stopToTitle() {
    this.mode = 'title';
    this.running = false;
    this.audio.stopAmbience();
  }

  setObjective(text) {
    if (this.ui.objective) this.ui.objective.textContent = `目标：${text}`;
  }

  toast(msg, time = 2.4) {
    const el = this.ui.toast;
    if (!el) return;
    el.textContent = msg;
    el.classList.remove('hidden');
    this.toastTimer = time;
  }

  updateHud() {
    const hp = this.ui.hpBar;
    const st = this.ui.staminaBar;
    const film = this.ui.filmCount;
    if (hp) hp.style.transform = `scaleX(${clamp(this.player.hp / 100, 0, 1)})`;
    if (st) st.style.transform = `scaleX(${clamp(this.player.stamina / 100, 0, 1)})`;
    if (film) film.textContent = String(this.player.film);
  }

  screenToWorld(clientX, clientY) {
    const rect = this.canvas.getBoundingClientRect();
    const sx = clientX - rect.left;
    const sy = clientY - rect.top;
    return {
      x: (sx + this.cam.x) / TILE,
      y: (sy + this.cam.y) / TILE,
    };
  }

  tileAt(x, y) {
    const tx = Math.floor(x);
    const ty = Math.floor(y);
    if (ty < 0 || tx < 0 || ty >= this.map.H || tx >= this.map.W) return T.WALL;
    return this.map.grid[ty][tx];
  }

  doorOpenAt(tx, ty) {
    return !!this.doorOpenMap[`${tx},${ty}`];
  }

  solidAt(x, y) {
    const tx = Math.floor(x);
    const ty = Math.floor(y);
    const kind = this.tileAt(x, y);
    return blocksMovement(kind, this.doorOpenAt(tx, ty));
  }

  tryMove(ent, nx, ny, radius = 0.28) {
    const blocked = (x, y) => {
      const pts = [
        [x - radius, y - radius],
        [x + radius, y - radius],
        [x - radius, y + radius],
        [x + radius, y + radius],
        [x, y],
      ];
      return pts.some(([px, py]) => this.solidAt(px, py));
    };
    if (!blocked(nx, ny)) {
      ent.x = nx;
      ent.y = ny;
      return;
    }
    if (!blocked(nx, ent.y)) ent.x = nx;
    if (!blocked(ent.x, ny)) ent.y = ny;
  }

  hasItem(id) {
    return this.player.inv.some((i) => i.id === id);
  }

  countSeals() {
    return ['seal_wind', 'seal_moon', 'seal_night'].filter((id) => this.hasItem(id)).length;
  }

  refreshNear() {
    let best = null;
    let bestD = 1.15;
    for (const e of this.entities) {
      if (e.taken) continue;
      if (e.requiresDoorOpen && !this.doors[e.requiresDoorOpen]?.open) continue;
      const d = dist(this.player.x, this.player.y, e.x, e.y);
      if (d < bestD) {
        best = e;
        bestD = d;
      }
    }
    // nearby locked doors
    for (const d of Object.values(this.doors)) {
      const dd = dist(this.player.x, this.player.y, d.x + 0.5, d.y + 0.5);
      if (dd < bestD) {
        best = { type: 'door', ...d, x: d.x + 0.5, y: d.y + 0.5 };
        bestD = dd;
      }
    }
    this.nearEntity = best;
    const prompt = this.ui.prompt;
    if (!prompt) return;
    if (!best || this.modalOpen) {
      prompt.classList.add('hidden');
      return;
    }
    let text = 'E 交互';
    if (best.type === 'item') text = `E 拾取「${best.name}」`;
    if (best.type === 'note') text = `E 阅读「${best.title}」`;
    if (best.type === 'door') text = best.open ? `E 关闭「${best.name}」` : `E 打开「${best.name}」`;
    if (best.type === 'choice') text = 'E 倾听天台的声音';
    prompt.textContent = text;
    prompt.classList.remove('hidden');
  }

  tryInteract() {
    if (!this.nearEntity || this.modalOpen) return;
    const e = this.nearEntity;
    if (e.type === 'item') {
      this.pickupItem(e);
      return;
    }
    if (e.type === 'note') {
      this.readNote(e);
      return;
    }
    if (e.type === 'door') {
      this.useDoor(e.id);
      return;
    }
    if (e.type === 'choice') {
      this.openEndingChoice();
    }
  }

  pickupItem(e) {
    e.taken = true;
    this.player.inv.push({ id: e.itemId, name: e.name, desc: e.desc });
    this.audio.pickup();
    this.toast(`获得：${e.name}`);
    if (e.itemId === 'notebook') {
      this.storyFlags.foundNotebook = true;
      this.setObjective('笔记本到手。收集三枚校徽碎片，打开天台通道离开。');
      if (!this.storyFlags.stalkerActive) {
        this.storyFlags.stalkerActive = true;
        this.toast('楼道尽头传来对讲机杂音……有人开始巡视了。');
        this.audio.alert();
      }
    }
    if (this.countSeals() >= 3) {
      this.setObjective('校徽碎片已齐。前往北侧天台通道拼合离开。');
    }
    this.updateHud();
    this.ui.refreshInventory?.();
  }

  readNote(e) {
    if (!this.player.notes.some((n) => n.id === e.id)) {
      this.player.notes.push({ id: e.id, title: e.title, text: e.text });
    }
    e.taken = true;
    this.audio.beep(520, 0.06, 'triangle', 0.05);
    this.ui.showModal?.({
      title: e.title,
      body: `<pre class="note-view" style="margin:0">${escapeHtml(e.text)}</pre>`,
      actions: [{ label: '收起', primary: true }],
    });
    this.ui.refreshInventory?.();
  }

  useDoor(id) {
    const d = this.doors[id];
    if (!d) return;
    if (d.open) {
      d.open = false;
      this.doorOpenMap[`${d.x},${d.y}`] = false;
      this.audio.door();
      this.toast(`关上了${d.name}的门`);
      return;
    }
    if (d.locked) {
      if (d.lockType === 'code') {
        this.ui.showModal?.({
          title: `${d.name} · 密码锁`,
          body: `<p style="color:var(--muted)">三位数字口令。提示在教室板书里。</p>
            <div class="code-row"><input id="door-code" maxlength="3" inputmode="numeric" pattern="[0-9]*" placeholder="•••" autocomplete="off" /></div>`,
          actions: [
            {
              label: '确认',
              primary: true,
              onClick: () => {
                const input = /** @type {HTMLInputElement|null} */ (document.getElementById('door-code'));
                const code = (input?.value || '').replace(/\D/g, '').trim();
                if (code === '379') {
                  d.locked = false;
                  d.open = true;
                  this.doorOpenMap[`${d.x},${d.y}`] = true;
                  this.audio.door();
                  this.toast('办公室门锁开了。');
                  this.setObjective('进入办公室找回笔记本。小心中廊。');
                  this.ui.hideModal?.();
                } else {
                  this.audio.hurt();
                  this.toast('密码错误。锁芯咬住不动。');
                }
              },
            },
            { label: '取消' },
          ],
        });
        queueMicrotask(() => {
          const input = /** @type {HTMLInputElement|null} */ (document.getElementById('door-code'));
          if (!input) return;
          input.value = '';
          input.focus();
          input.addEventListener('input', () => {
            input.value = input.value.replace(/\D/g, '').slice(0, 3);
          });
        });
        return;
      }
      if (d.lockType === 'key') {
        if (!this.hasItem('archive_key')) {
          this.toast('需要档案室钥匙。');
          this.audio.beep(120, 0.1, 'square', 0.05);
          return;
        }
      }
      if (d.lockType === 'fuse') {
        if (!this.hasItem('fuse')) {
          this.toast('电闸缺保险片，拉不下来。');
          this.audio.beep(120, 0.1, 'square', 0.05);
          return;
        }
      }
      if (d.lockType === 'seals') {
        if (this.countSeals() < 3) {
          this.toast(`校徽凹槽还缺 ${3 - this.countSeals()} 枚碎片。`);
          this.audio.beep(120, 0.1, 'square', 0.05);
          return;
        }
        if (!this.storyFlags.foundNotebook) {
          this.toast('你还没拿到笔记本，却已经站在离开的门口。');
        }
      }
      d.locked = false;
    }
    d.open = true;
    this.doorOpenMap[`${d.x},${d.y}`] = true;
    this.audio.door();
    this.toast(`打开了${d.name}`);
    if (id === 'roof') {
      this.setObjective('走上天台。有什么东西在等你回答。');
    }
  }

  openEndingChoice() {
    if (this.countSeals() < 3) {
      this.toast('门还没真正打开。');
      return;
    }
    this.ui.showModal?.({
      title: '天台的声音',
      body: `<p style="color:var(--muted);line-height:1.7">风停了。身后的楼梯吞掉所有回声。<br/>
        一个轻得不像人的嗓音问：<br/><br/>
        「你的同学……还在楼里吗？」</p>`,
      actions: [
        {
          label: '说谎：他们已经走了',
          primary: true,
          onClick: () => {
            this.storyFlags.toldTruth = false;
            this.ui.hideModal?.();
            this.triggerEnding('lie');
          },
        },
        {
          label: '说实话：我不知道',
          onClick: () => {
            this.storyFlags.toldTruth = true;
            this.ui.hideModal?.();
            this.triggerEnding('truth');
          },
        },
      ],
    });
  }

  triggerEnding(kind) {
    this.running = false;
    this.mode = 'ending';
    this.audio.ending();
    const endings = {
      lie: {
        kind: '结局 · 谎言之花',
        title: '它放你离开',
        body: '你说他们走了。声音笑了一下，像花瓣互相摩擦。\n\n楼梯重新响起你的脚步。校门外的路灯一只一只亮起来。\n笔记本最后一页多了一行陌生字迹：\n「谢谢你说谎。」\n\n——短篇演示通关。这是更接近「活下来」的结局。',
      },
      truth: {
        kind: '结局 · 诚实的人',
        title: '它跟着你下楼',
        body: '你说不知道。风突然变冷。\n\n天台的门在身后锁死。对讲机杂音变成很近的呼吸。\n你跑过中廊时，玻璃窗里有一张没有五官的脸。\n\n清晨清扫的人只找到一本摊开的笔记本。\n\n——短篇演示坏结局。下次可以试试说谎。',
      },
    };
    const ed = endings[kind];
    this.ui.showEnding?.(ed);
  }

  toggleFlashlight() {
    this.player.flashlight = !this.player.flashlight;
    this.audio.beep(this.player.flashlight ? 700 : 300, 0.05, 'square', 0.04);
    this.toast(this.player.flashlight ? '手电打开' : '手电关闭');
  }

  useFlash() {
    if (this.player.film <= 0) {
      this.toast('胶卷用完了。');
      return;
    }
    this.player.film -= 1;
    this.audio.flash();
    this.shake = 0.25;
    this.updateHud();
    const d = dist(this.player.x, this.player.y, this.stalker.x, this.stalker.y);
    if (this.storyFlags.stalkerActive && d < 7) {
      this.stalker.state = 'stunned';
      this.stalker.stun = 3.2;
      this.toast('闪光命中！追猎者踉跄停住。');
    } else {
      this.toast('快门空响。白光吞没走廊。');
    }
  }

  losClear(ax, ay, bx, by) {
    const steps = Math.ceil(dist(ax, ay, bx, by) * 4);
    for (let i = 1; i < steps; i++) {
      const t = i / steps;
      const x = lerp(ax, bx, t);
      const y = lerp(ay, by, t);
      const kind = this.tileAt(x, y);
      const tx = Math.floor(x);
      const ty = Math.floor(y);
      if (blocksMovement(kind, this.doorOpenAt(tx, ty)) && kind !== T.DOOR) return false;
      if (kind === T.DOOR && !this.doorOpenAt(tx, ty)) return false;
    }
    return true;
  }

  updatePlayer(dt) {
    const p = this.player;
    p.crouch = this.keys.has('control');
    let mx = 0;
    let my = 0;
    if (this.keys.has('w') || this.keys.has('arrowup')) my -= 1;
    if (this.keys.has('s') || this.keys.has('arrowdown')) my += 1;
    if (this.keys.has('a') || this.keys.has('arrowleft')) mx -= 1;
    if (this.keys.has('d') || this.keys.has('arrowright')) mx += 1;
    mx += this.pointerMove.x;
    my += this.pointerMove.y;
    const len = Math.hypot(mx, my);
    if (len > 1) {
      mx /= len;
      my /= len;
    }
    const running = (this.keys.has('shift') || false) && !p.crouch && p.stamina > 0 && len > 0.1;
    let speed = p.crouch ? 1.35 : 2.55;
    if (running) {
      speed = 3.85;
      p.stamina = Math.max(0, p.stamina - 28 * dt);
    } else {
      p.stamina = Math.min(100, p.stamina + 16 * dt);
    }
    this.tryMove(p, p.x + mx * speed * dt, p.y + my * speed * dt, p.radius);

    // Soft heal out of chase
    if (this.stalker.state !== 'chase') {
      p.hp = Math.min(100, p.hp + 4 * dt);
    }
    this.updateHud();
  }

  updateStalker(dt) {
    if (!this.storyFlags.stalkerActive) return;
    const s = this.stalker;
    const p = this.player;
    if (s.stun > 0) {
      s.stun -= dt;
      s.state = 'stunned';
      if (s.stun <= 0) s.state = 'patrol';
      return;
    }

    const canSee =
      dist(s.x, s.y, p.x, p.y) < (p.flashlight ? 9.5 : 6.5) &&
      this.losClear(s.x, s.y, p.x, p.y) &&
      !(p.crouch && dist(s.x, s.y, p.x, p.y) > 3.2 && !p.flashlight);

    // Noise from running / open doors nearby increases detect
    const noisy = this.keys.has('shift');
    if (canSee || (noisy && dist(s.x, s.y, p.x, p.y) < 5 && this.losClear(s.x, s.y, p.x, p.y))) {
      if (s.state !== 'chase') this.audio.alert();
      s.state = 'chase';
      s.target = { x: p.x, y: p.y };
    }

    if (s.state === 'chase') {
      s.speed = 3.35;
      const tx = p.x;
      const ty = p.y;
      this.steer(s, tx, ty, dt);
      if (dist(s.x, s.y, p.x, p.y) < 0.55) {
        p.hp -= 34 * dt * 8;
        this.shake = 0.35;
        this.audio.hurt();
        if (p.hp <= 0) {
          p.hp = 0;
          this.caught();
        }
      }
      // lose sight
      if (!canSee && dist(s.x, s.y, p.x, p.y) > 11) {
        s.state = 'investigate';
        s.wait = 2.5;
        s.target = { x: p.x, y: p.y };
      }
      return;
    }

    if (s.state === 'investigate' && s.target) {
      this.steer(s, s.target.x, s.target.y, dt);
      s.wait -= dt;
      if (dist(s.x, s.y, s.target.x, s.target.y) < 0.4 || s.wait <= 0) {
        s.state = 'patrol';
      }
      return;
    }

    // patrol
    s.speed = 2.05;
    const node = this.patrol[this.patrolIndex];
    this.steer(s, node.x, node.y, dt);
    if (dist(s.x, s.y, node.x, node.y) < 0.35) {
      this.patrolIndex = (this.patrolIndex + 1) % this.patrol.length;
    }
  }

  steer(ent, tx, ty, dt) {
    const ang = Math.atan2(ty - ent.y, tx - ent.x);
    ent.facing = ang;
    const nx = ent.x + Math.cos(ang) * ent.speed * dt;
    const ny = ent.y + Math.sin(ang) * ent.speed * dt;
    this.tryMove(ent, nx, ny, 0.3);
  }

  caught() {
    this.audio.hurt();
    this.toast('你被追上了……眼前一黑。');
    // respawn near entrance with partial reset of chase
    this.player.hp = 100;
    this.player.x = this.map.spawn.x;
    this.player.y = this.map.spawn.y;
    this.stalker.state = 'patrol';
    this.stalker.x = this.map.stalkerSpawn.x;
    this.stalker.y = this.map.stalkerSpawn.y;
    this.shake = 0.5;
    this.setObjective('还活着。别再被校工抓住——手电与关门是你的朋友。');
  }

  update(dt) {
    if (!this.running || this.paused || this.modalOpen) return;
    this.updatePlayer(dt);
    this.updateStalker(dt);
    this.refreshNear();
    if (this.toastTimer > 0) {
      this.toastTimer -= dt;
      if (this.toastTimer <= 0) this.ui.toast?.classList.add('hidden');
    }
    this.shake = Math.max(0, this.shake - dt);
    this.cam.x = this.player.x * TILE - this.viewW / 2;
    this.cam.y = this.player.y * TILE - this.viewH / 2;
    this.cam.x = clamp(this.cam.x, 0, this.map.W * TILE - this.viewW);
    this.cam.y = clamp(this.cam.y, 0, this.map.H * TILE - this.viewH);
    if (this.shake > 0) {
      this.cam.x += (Math.random() - 0.5) * 10 * this.shake;
      this.cam.y += (Math.random() - 0.5) * 10 * this.shake;
    }
  }

  draw() {
    const ctx = this.ctx;
    const w = this.viewW;
    const h = this.viewH;
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = '#020507';
    ctx.fillRect(0, 0, w, h);

    if (this.mode === 'title') {
      // subtle parallax floor under UI
      ctx.save();
      ctx.globalAlpha = 0.35;
      ctx.translate(-((performance.now() / 80) % TILE), 0);
      for (let y = 0; y < h; y += TILE) {
        for (let x = 0; x < w + TILE; x += TILE) {
          ctx.fillStyle = (x / TILE + y / TILE) % 2 === 0 ? '#0c151c' : '#0a1218';
          ctx.fillRect(x, y, TILE, TILE);
        }
      }
      ctx.restore();
      return;
    }

    const x0 = Math.max(0, Math.floor(this.cam.x / TILE) - 1);
    const y0 = Math.max(0, Math.floor(this.cam.y / TILE) - 1);
    const x1 = Math.min(this.map.W - 1, Math.ceil((this.cam.x + w) / TILE) + 1);
    const y1 = Math.min(this.map.H - 1, Math.ceil((this.cam.y + h) / TILE) + 1);

    // floor / walls
    for (let ty = y0; ty <= y1; ty++) {
      for (let tx = x0; tx <= x1; tx++) {
        const kind = this.map.grid[ty][tx];
        const sx = tx * TILE - this.cam.x;
        const sy = ty * TILE - this.cam.y;
        if (kind === T.WALL) {
          ctx.fillStyle = '#0a0e12';
          ctx.fillRect(sx, sy, TILE + 0.5, TILE + 0.5);
          ctx.fillStyle = '#151c24';
          ctx.fillRect(sx + 4, sy + 4, TILE - 8, TILE - 8);
          ctx.strokeStyle = 'rgba(90, 120, 130, 0.35)';
          ctx.strokeRect(sx + 1.5, sy + 1.5, TILE - 3, TILE - 3);
        } else {
          ctx.fillStyle = floorColor(kind);
          ctx.fillRect(sx, sy, TILE + 0.5, TILE + 0.5);
          // subtle tile seams for readability
          ctx.strokeStyle = 'rgba(0,0,0,0.18)';
          ctx.strokeRect(sx + 0.5, sy + 0.5, TILE - 1, TILE - 1);
          if (kind === T.GLASS) {
            ctx.fillStyle = 'rgba(120,199,160,0.14)';
            ctx.fillRect(sx + 4, sy + 4, TILE - 8, TILE - 8);
          }
          if (kind === T.DOOR) {
            const open = this.doorOpenAt(tx, ty);
            ctx.fillStyle = open ? '#3a2e22' : '#8a5a38';
            ctx.fillRect(sx + 6, sy + 2, TILE - 12, TILE - 4);
            if (!open) {
              ctx.fillStyle = '#e0c05a';
              ctx.fillRect(sx + TILE / 2 - 2, sy + TILE / 2 - 2, 4, 4);
            }
          }
        }
      }
    }

    // room labels faint
    ctx.font = '12px "Noto Serif SC", serif';
    ctx.fillStyle = 'rgba(127,151,166,0.35)';
    for (const r of this.map.rooms) {
      const sx = ((r.x0 + r.x1) / 2) * TILE - this.cam.x;
      const sy = ((r.y0 + r.y1) / 2) * TILE - this.cam.y;
      ctx.fillText(r.name, sx - 28, sy);
    }

    // entities
    for (const e of this.entities) {
      if (e.taken) continue;
      if (e.requiresDoorOpen && !this.doors[e.requiresDoorOpen]?.open) continue;
      const sx = e.x * TILE - this.cam.x;
      const sy = e.y * TILE - this.cam.y;
      if (e.type === 'item') {
        ctx.fillStyle = '#c9a227';
        ctx.beginPath();
        ctx.arc(sx, sy, 5, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = 'rgba(201,162,39,0.45)';
        ctx.beginPath();
        ctx.arc(sx, sy, 9 + Math.sin(performance.now() / 200) * 1.5, 0, Math.PI * 2);
        ctx.stroke();
      } else if (e.type === 'note') {
        ctx.fillStyle = '#8fa8b8';
        ctx.fillRect(sx - 5, sy - 6, 10, 12);
      } else if (e.type === 'choice') {
        ctx.fillStyle = 'rgba(120,199,160,0.55)';
        ctx.beginPath();
        ctx.arc(sx, sy, 8 + Math.sin(performance.now() / 320) * 2, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // stalker
    if (this.storyFlags.stalkerActive) {
      const s = this.stalker;
      const sx = s.x * TILE - this.cam.x;
      const sy = s.y * TILE - this.cam.y;
      ctx.fillStyle = s.state === 'chase' ? '#b84a4a' : s.state === 'stunned' ? '#5a6a78' : '#3a4550';
      ctx.beginPath();
      ctx.arc(sx, sy, 11, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = 'rgba(184,74,74,0.35)';
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(sx + Math.cos(s.facing) * 18, sy + Math.sin(s.facing) * 18);
      ctx.stroke();
    }

    // player
    const px = this.player.x * TILE - this.cam.x;
    const py = this.player.y * TILE - this.cam.y;
    ctx.fillStyle = this.player.crouch ? '#6f8f9c' : '#d7e6ee';
    ctx.beginPath();
    ctx.arc(px, py, this.player.crouch ? 7 : 9, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#78c7a0';
    ctx.fillRect(px - 2, py - 2, 4, 4);

    // darkness + flashlight
    this.drawLighting(ctx, w, h, px, py);

    // Wall silhouettes after lighting so corridors stay readable
    ctx.save();
    ctx.strokeStyle = 'rgba(150, 190, 200, 0.22)';
    ctx.lineWidth = 2;
    for (let ty = y0; ty <= y1; ty++) {
      for (let tx = x0; tx <= x1; tx++) {
        if (this.map.grid[ty][tx] !== T.WALL) continue;
        const sx = tx * TILE - this.cam.x;
        const sy = ty * TILE - this.cam.y;
        const nearFloor =
          (tx > 0 && this.map.grid[ty][tx - 1] !== T.WALL) ||
          (tx < this.map.W - 1 && this.map.grid[ty][tx + 1] !== T.WALL) ||
          (ty > 0 && this.map.grid[ty - 1][tx] !== T.WALL) ||
          (ty < this.map.H - 1 && this.map.grid[ty + 1][tx] !== T.WALL);
        if (!nearFloor) continue;
        const dx = sx + 16 - px;
        const dy = sy + 16 - py;
        if (dx * dx + dy * dy > 220 * 220) continue;
        ctx.strokeRect(sx + 2, sy + 2, TILE - 4, TILE - 4);
      }
    }
    ctx.restore();

    // vignette
    const g = ctx.createRadialGradient(w / 2, h / 2, h * 0.25, w / 2, h / 2, h * 0.82);
    g.addColorStop(0, 'rgba(0,0,0,0)');
    g.addColorStop(1, 'rgba(0,0,0,0.4)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
  }

  drawLighting(ctx, w, h, px, py) {
    // Build a light map on an offscreen canvas, then multiply once.
    if (!this._lightCanvas) {
      this._lightCanvas = document.createElement('canvas');
      this._lightCtx = this._lightCanvas.getContext('2d');
    }
    const lc = this._lightCanvas;
    const lctx = this._lightCtx;
    if (!lctx) return;
    if (lc.width !== Math.floor(w) || lc.height !== Math.floor(h)) {
      lc.width = Math.floor(w);
      lc.height = Math.floor(h);
    }
    lctx.setTransform(1, 0, 0, 1, 0, 0);
    lctx.clearRect(0, 0, w, h);
    lctx.fillStyle = '#141c22';
    lctx.fillRect(0, 0, w, h);

    const punch = (x, y, radius, inner) => {
      const g = lctx.createRadialGradient(x, y, 4, x, y, radius);
      g.addColorStop(0, inner);
      g.addColorStop(0.4, '#b0c0b4');
      g.addColorStop(0.75, '#4a5a58');
      g.addColorStop(1, '#141c22');
      lctx.fillStyle = g;
      lctx.beginPath();
      lctx.arc(x, y, radius, 0, Math.PI * 2);
      lctx.fill();
    };

    const radius = this.player.flashlight ? 210 : 72;
    punch(px, py, radius, this.player.flashlight ? '#ffffff' : '#8a9aa2');

    for (const [tx, ty] of [
      [23, 17],
      [24, 5],
      [24, 29],
    ]) {
      const sx = tx * TILE - this.cam.x + 16;
      const sy = ty * TILE - this.cam.y + 16;
      punch(sx, sy, 42, '#c8d4b8');
    }

    ctx.save();
    ctx.globalCompositeOperation = 'multiply';
    ctx.drawImage(lc, 0, 0, w, h);
    ctx.restore();

    if (this.player.flashlight) {
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const tint = ctx.createRadialGradient(px, py, 0, px, py, 150);
      tint.addColorStop(0, 'rgba(120,199,160,0.09)');
      tint.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = tint;
      ctx.fillRect(0, 0, w, h);
      ctx.restore();
    }
  }

  drawMiniMap(canvas) {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const scaleX = canvas.width / this.map.W;
    const scaleY = canvas.height / this.map.H;
    ctx.fillStyle = '#071016';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    for (let y = 0; y < this.map.H; y++) {
      for (let x = 0; x < this.map.W; x++) {
        const kind = this.map.grid[y][x];
        if (kind === T.WALL) continue;
        ctx.fillStyle = kind === T.DOOR ? '#8a5a3a' : '#1c2a33';
        ctx.fillRect(x * scaleX, y * scaleY, scaleX + 0.5, scaleY + 0.5);
      }
    }
    ctx.fillStyle = '#78c7a0';
    ctx.beginPath();
    ctx.arc(this.player.x * scaleX, this.player.y * scaleY, 3, 0, Math.PI * 2);
    ctx.fill();
    if (this.storyFlags.stalkerActive) {
      ctx.fillStyle = '#b84a4a';
      ctx.beginPath();
      ctx.arc(this.stalker.x * scaleX, this.stalker.y * scaleY, 3, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  frame(t) {
    const dt = Math.min(0.033, (t - this.last) / 1000 || 0.016);
    this.last = t;
    this.update(dt);
    this.draw();
    requestAnimationFrame((nt) => this.frame(nt));
  }
}

function escapeHtml(s) {
  return String(s)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;');
}
