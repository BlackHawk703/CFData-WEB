import { Game } from './game.js';

const $ = (id) => document.getElementById(id);

const canvas = /** @type {HTMLCanvasElement} */ ($('game'));

const ui = {
  objective: $('objective'),
  toast: $('toast'),
  prompt: $('prompt'),
  hpBar: $('hp-bar'),
  staminaBar: $('stamina-bar'),
  filmCount: $('film-count'),
  toggleInventory: () => toggle('inventory'),
  toggleMap: () => toggle('map-overlay'),
  closeOverlaysOrPause: () => {
    if (game.mode !== 'play') return;
    if (!$('modal')?.classList.contains('hidden')) {
      hideModal();
      return;
    }
    if (!$('inventory')?.classList.contains('hidden')) {
      $('inventory')?.classList.add('hidden');
      game.modalOpen = overlayOpen();
      return;
    }
    if (!$('map-overlay')?.classList.contains('hidden')) {
      $('map-overlay')?.classList.add('hidden');
      game.modalOpen = overlayOpen();
      return;
    }
    const el = $('pause-screen');
    const pausing = el?.classList.contains('hidden');
    el?.classList.toggle('hidden');
    game.paused = !!pausing;
    game.modalOpen = overlayOpen();
  },
  togglePause: () => {
    ui.closeOverlaysOrPause?.();
  },
  refreshInventory: () => {
    const items = $('inv-items');
    const notes = $('inv-notes');
    if (!items || !notes) return;
    items.innerHTML = game.player.inv.length
      ? game.player.inv.map((i) => `<li title="${i.desc}">${i.name}</li>`).join('')
      : '<li style="color:var(--muted)">空</li>';
    notes.innerHTML = game.player.notes
      .map((n, idx) => `<li data-note="${idx}">${n.title}</li>`)
      .join('') || '<li style="color:var(--muted)">尚无笔记</li>';
    notes.querySelectorAll('li[data-note]').forEach((li) => {
      li.addEventListener('click', () => {
        notes.querySelectorAll('li').forEach((x) => x.classList.remove('active'));
        li.classList.add('active');
        const n = game.player.notes[Number(li.getAttribute('data-note'))];
        const view = $('note-view');
        if (view && n) view.textContent = n.text;
      });
    });
  },
  showModal: ({ title, body, actions }) => {
    game.modalOpen = true;
    game.keys.clear();
    $('modal')?.classList.remove('hidden');
    const t = $('modal-title');
    const b = $('modal-body');
    const a = $('modal-actions');
    if (t) t.textContent = title;
    if (b) b.innerHTML = body;
    if (a) {
      a.innerHTML = '';
      for (const act of actions || [{ label: '关闭', primary: true }]) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = `btn ${act.primary ? 'primary' : 'ghost'}`;
        btn.textContent = act.label;
        btn.addEventListener('click', () => {
          if (act.onClick) act.onClick();
          else hideModal();
        });
        a.appendChild(btn);
      }
    }
  },
  hideModal: () => hideModal(),
  showEnding: (ed) => {
    $('hud')?.classList.add('hidden');
    $('ending-screen')?.classList.remove('hidden');
    const kind = $('ending-kind');
    const title = $('ending-title');
    const body = $('ending-body');
    if (kind) kind.textContent = ed.kind;
    if (title) title.textContent = ed.title;
    if (body) body.textContent = ed.body;
  },
};

function hideModal() {
  game.modalOpen = false;
  game.keys.clear();
  $('modal')?.classList.add('hidden');
}

function overlayOpen() {
  return (
    !$('inventory')?.classList.contains('hidden') ||
    !$('map-overlay')?.classList.contains('hidden') ||
    !$('modal')?.classList.contains('hidden') ||
    !$('pause-screen')?.classList.contains('hidden')
  );
}

function toggle(id) {
  const el = $(id);
  if (!el) return;
  const opening = el.classList.contains('hidden');
  el.classList.toggle('hidden');
  if (id === 'inventory' && opening) ui.refreshInventory();
  if (id === 'map-overlay' && opening) {
    game.drawMiniMap(/** @type {HTMLCanvasElement} */ ($('mini-map')));
  }
  game.modalOpen = overlayOpen();
  if (opening) game.keys.clear();
}

const game = new Game(canvas, ui);

function showOnly(id) {
  ['title-screen', 'howto-screen', 'pause-screen', 'ending-screen'].forEach((sid) => {
    $(sid)?.classList.toggle('hidden', sid !== id);
  });
}

$('btn-start')?.addEventListener('click', () => {
  showOnly('');
  $('title-screen')?.classList.add('hidden');
  $('howto-screen')?.classList.add('hidden');
  $('ending-screen')?.classList.add('hidden');
  $('pause-screen')?.classList.add('hidden');
  $('hud')?.classList.remove('hidden');
  game.start();
});

$('btn-howto')?.addEventListener('click', () => {
  $('title-screen')?.classList.add('hidden');
  $('howto-screen')?.classList.remove('hidden');
});

$('btn-howto-back')?.addEventListener('click', () => {
  $('howto-screen')?.classList.add('hidden');
  $('title-screen')?.classList.remove('hidden');
});

$('btn-resume')?.addEventListener('click', () => {
  $('pause-screen')?.classList.add('hidden');
  game.paused = false;
});

$('btn-restart')?.addEventListener('click', () => {
  $('pause-screen')?.classList.add('hidden');
  game.paused = false;
  game.start();
});

$('btn-quit')?.addEventListener('click', () => {
  $('pause-screen')?.classList.add('hidden');
  $('hud')?.classList.add('hidden');
  $('inventory')?.classList.add('hidden');
  $('map-overlay')?.classList.add('hidden');
  hideModal();
  game.stopToTitle();
  $('title-screen')?.classList.remove('hidden');
});

$('btn-inv-close')?.addEventListener('click', () => {
  $('inventory')?.classList.add('hidden');
  game.modalOpen = false;
});

$('btn-map-close')?.addEventListener('click', () => {
  $('map-overlay')?.classList.add('hidden');
  game.modalOpen = false;
});

$('btn-ending-again')?.addEventListener('click', () => {
  $('ending-screen')?.classList.add('hidden');
  $('hud')?.classList.remove('hidden');
  game.start();
});

ui.hideModal = hideModal;
