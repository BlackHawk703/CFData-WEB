/** Minimal WebAudio ambience / SFX — no external assets. */

export class AudioBus {
  constructor() {
    /** @type {AudioContext | null} */
    this.ctx = null;
    this.master = null;
    this.ambGain = null;
    this.ambNodes = [];
    this.enabled = true;
  }

  ensure() {
    if (this.ctx) return;
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    this.ctx = new Ctx();
    this.master = this.ctx.createGain();
    this.master.gain.value = 0.35;
    this.master.connect(this.ctx.destination);
    this.ambGain = this.ctx.createGain();
    this.ambGain.gain.value = 0.12;
    this.ambGain.connect(this.master);
  }

  resume() {
    this.ensure();
    if (this.ctx?.state === 'suspended') this.ctx.resume();
  }

  startAmbience() {
    this.resume();
    if (!this.ctx || this.ambNodes.length) return;

    const hum = this.ctx.createOscillator();
    hum.type = 'sine';
    hum.frequency.value = 62;
    const humGain = this.ctx.createGain();
    humGain.gain.value = 0.35;
    hum.connect(humGain);
    humGain.connect(this.ambGain);

    const hiss = this.ctx.createOscillator();
    hiss.type = 'triangle';
    hiss.frequency.value = 180;
    const lfo = this.ctx.createOscillator();
    lfo.frequency.value = 0.07;
    const lfoGain = this.ctx.createGain();
    lfoGain.gain.value = 40;
    lfo.connect(lfoGain);
    lfoGain.connect(hiss.frequency);
    const hissGain = this.ctx.createGain();
    hissGain.gain.value = 0.04;
    hiss.connect(hissGain);
    hissGain.connect(this.ambGain);

    hum.start();
    hiss.start();
    lfo.start();
    this.ambNodes = [hum, hiss, lfo];
  }

  stopAmbience() {
    for (const n of this.ambNodes) {
      try {
        n.stop();
      } catch {
        /* ignore */
      }
    }
    this.ambNodes = [];
  }

  beep(freq = 440, dur = 0.08, type = 'square', vol = 0.08) {
    if (!this.enabled) return;
    this.resume();
    if (!this.ctx || !this.master) return;
    const o = this.ctx.createOscillator();
    const g = this.ctx.createGain();
    o.type = type;
    o.frequency.value = freq;
    g.gain.value = vol;
    o.connect(g);
    g.connect(this.master);
    const t = this.ctx.currentTime;
    g.gain.setValueAtTime(vol, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + dur);
    o.start(t);
    o.stop(t + dur + 0.02);
  }

  pickup() {
    this.beep(660, 0.07, 'triangle', 0.07);
    setTimeout(() => this.beep(880, 0.09, 'triangle', 0.06), 60);
  }

  door() {
    this.beep(140, 0.12, 'sawtooth', 0.05);
  }

  alert() {
    this.beep(220, 0.18, 'square', 0.09);
    setTimeout(() => this.beep(180, 0.22, 'square', 0.08), 100);
  }

  flash() {
    this.beep(1200, 0.04, 'square', 0.05);
    this.beep(400, 0.12, 'triangle', 0.07);
  }

  hurt() {
    this.beep(90, 0.25, 'sawtooth', 0.1);
  }

  ending() {
    this.beep(330, 0.2, 'sine', 0.08);
    setTimeout(() => this.beep(247, 0.35, 'sine', 0.07), 180);
  }
}
