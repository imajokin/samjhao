// The ribbon ring of the Aurora look.
//
// Many thin closed lines that move with the voice. In the original Aurora
// colours (Shubham's pick, 6 Dec 2026): neon green while the learner talks
// (it swells with their real mic level), mint while Samjhao talks (it spins
// the other way), and a dim green that turns faster while Samjhao thinks.
// <html data-look="aurora-ice"> gives the light-blue version instead. One animation loop draws every ring on
// screen; it stops while no ring is visible or the tab is hidden.

const Ring = (() => {
  // Three colour stops for each state, from the mockups.
  const LOOKS = {
    aurora: {
      // Glowing lines on a dark background: colours add up where lines cross.
      blend: "lighter",
      alpha: 0.34,
      glowAlpha: 0.14,
      colours: {
        student: [[53, 226, 127], [53, 226, 127], [53, 226, 127]],
        tutor: [[127, 243, 216], [127, 243, 216], [127, 243, 216]],
        idle: [[53, 226, 127], [53, 226, 127], [53, 226, 127]],
        think: [[40, 150, 95], [40, 150, 95], [40, 150, 95]],
      },
      glow: { student: [53, 226, 127], tutor: [127, 243, 216], idle: [53, 226, 127], think: [40, 150, 95] },
    },
    "aurora-ice": {
      blend: "source-over",
      alpha: 0.42,
      glowAlpha: 0.22,
      colours: {
        student: [[141, 178, 255], [79, 127, 232], [52, 96, 214]],
        tutor: [[160, 220, 255], [80, 168, 242], [110, 150, 240]],
        idle: [[160, 192, 252], [96, 142, 236], [128, 166, 242]],
        think: [[196, 208, 234], [150, 170, 215], [172, 188, 224]],
      },
      glow: { student: [110, 155, 245], tutor: [110, 190, 255], idle: [110, 155, 245], think: [172, 188, 224] },
    },
  };
  const LOOK = LOOKS[document.documentElement.dataset.look] || LOOKS.aurora;
  const COLOURS = LOOK.colours;
  const GLOW = LOOK.glow;
  const LINES = 24;
  const POINTS = 96;
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const rings = [];
  const mix = { idle: 1, student: 0, tutor: 0, think: 0 };
  let who = "idle";
  let micLevel = 0;
  let level = 0;
  let rot = 0;
  let phase = 0;
  let clock = 0;
  let last = 0;
  let running = false;

  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const rgba = (c, a) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${clamp(a, 0, 1).toFixed(3)})`;
  function blend(table) {
    const out = [0, 0, 0];
    let total = 0;
    for (const key of Object.keys(mix)) {
      for (let i = 0; i < 3; i++) out[i] += table[key][i] * mix[key];
      total += mix[key];
    }
    return out.map((v) => v / (total || 1));
  }

  // canvas: the canvas to draw on. options.shape: 2 for a circle or an
  // ellipse, 3 for a soft rounded rectangle that hugs a block of text.
  // options.swell: how far the lines may move with the voice (1 = full).
  function attach(canvas, options = {}) {
    const ring = { canvas, ctx: canvas.getContext("2d"), shape: options.shape || 2, swell: options.swell || 1, w: 0, h: 0 };
    rings.push(ring);
    const fit = () => {
      const box = canvas.getBoundingClientRect();
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      ring.w = box.width;
      ring.h = box.height;
      canvas.width = Math.max(1, Math.round(box.width * dpr));
      canvas.height = Math.max(1, Math.round(box.height * dpr));
      ring.dpr = dpr;
      wake();
    };
    if (window.ResizeObserver) new ResizeObserver(fit).observe(canvas);
    fit();
  }

  // "idle", "student", "tutor" or "think".
  function set(state) {
    if (!(state in mix) || state === who) return;
    who = state;
    if (state !== "student") micLevel = 0;
    wake();
  }

  // The learner's mic level, 0 to 1, while they talk.
  function setLevel(value) {
    micLevel = clamp(value || 0, 0, 1);
  }

  function visible(ring) {
    return ring.canvas.offsetParent !== null && ring.w > 0 && ring.h > 0;
  }

  function wake() {
    if (running || document.hidden) return;
    if (!rings.some(visible)) return;
    running = true;
    last = performance.now();
    requestAnimationFrame(frame);
  }

  function draw(ring) {
    const { ctx, w, h, dpr } = ring;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, ring.canvas.width, ring.canvas.height);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const R = Math.min(w, h) / 2;
    const speak = mix.student + mix.tutor;
    const amp = (0.05 * mix.idle + 0.08 * mix.think + speak * (0.045 + 0.2 * level)) * ring.swell;
    const room = R * (0.26 * ring.swell + 0.04) + 4;
    const a = w / 2 - room;
    const b = h / 2 - room;
    if (a <= 4 || b <= 4) return;
    const cx = w / 2;
    const cy = h / 2;

    // A soft glow behind the lines.
    const glow = blend(GLOW);
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(1, b / a);
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, a * 1.15);
    g.addColorStop(0, rgba(glow, LOOK.glowAlpha * (0.7 + 0.9 * level * speak)));
    g.addColorStop(1, rgba(glow, 0));
    ctx.fillStyle = g;
    ctx.fillRect(-a * 1.3, -a * 1.3, a * 2.6, a * 2.6);
    ctx.restore();

    // The lines, coloured along a diagonal.
    const stops = [0, 1, 2].map((k) => {
      const out = [0, 0, 0];
      let total = 0;
      for (const key of Object.keys(mix)) {
        for (let i = 0; i < 3; i++) out[i] += COLOURS[key][k][i] * mix[key];
        total += mix[key];
      }
      return out.map((v) => v / (total || 1));
    });
    const stroke = ctx.createLinearGradient(cx - a, cy - b, cx + a, cy + b);
    stroke.addColorStop(0, rgba(stops[0], 1));
    stroke.addColorStop(0.5, rgba(stops[1], 1));
    stroke.addColorStop(1, rgba(stops[2], 1));
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 1;
    ctx.globalCompositeOperation = LOOK.blend;
    const power = 2 / ring.shape;
    for (let j = 0; j < LINES; j++) {
      const jj = j / LINES;
      ctx.globalAlpha = LOOK.alpha * (0.5 + 0.5 * Math.sin(jj * Math.PI));
      ctx.beginPath();
      for (let p = 0; p <= POINTS; p++) {
        const th = (p / POINTS) * Math.PI * 2;
        const t2 = th + rot;
        const wave =
          0.6 * Math.sin(3 * t2 + phase + jj * 2.2) +
          0.35 * Math.sin(5 * t2 - phase * 1.4 + jj * 3.1) +
          0.3 * Math.sin(2 * t2 + phase * 0.6 - jj * 1.7);
        const push = R * (amp * wave + 0.04 * Math.sin(jj * 6.283 + clock * 0.7));
        const c = Math.cos(th);
        const s = Math.sin(th);
        const x = cx + Math.sign(c) * Math.pow(Math.abs(c), power) * (a + push);
        const y = cy + Math.sign(s) * Math.pow(Math.abs(s), power) * (b + push);
        if (p) ctx.lineTo(x, y);
        else ctx.moveTo(x, y);
      }
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = "source-over";
  }

  function frame(now) {
    const shown = rings.filter(visible);
    if (!shown.length || document.hidden) {
      running = false;
      return;
    }
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    if (!reduced) clock += dt;
    // While Samjhao speaks there is no mic to measure, so the level follows
    // a gentle speech-like rhythm instead.
    let target = 0;
    if (who === "student") target = micLevel;
    if (who === "tutor") target = 0.35 + 0.3 * Math.abs(Math.sin(clock * 6.1) * Math.sin(clock * 2.3 + 1));
    if (reduced) target = who === "idle" ? 0 : 0.4;
    const k = reduced ? 1 : 1 - Math.exp(-dt * 7);
    for (const key of Object.keys(mix)) mix[key] += ((key === who ? 1 : 0) - mix[key]) * k;
    level += (target - level) * (reduced ? 1 : 1 - Math.exp(-dt * 14));
    if (!reduced) {
      rot += dt * (0.14 * (mix.idle + mix.student) - 0.26 * mix.tutor + 0.9 * mix.think);
      phase += dt * (0.8 + 2.8 * level);
    }
    for (const ring of shown) draw(ring);
    if (reduced) {
      // One still picture per change is enough.
      running = false;
      return;
    }
    requestAnimationFrame(frame);
  }

  document.addEventListener("visibilitychange", wake);
  return { attach, set, setLevel, wake };
})();
