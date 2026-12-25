"use strict";

/* ============================================================================
   Trang tô màu bản đồ Úc (bài toán thỏa ràng buộc, CSP): AC-3 và Backtracking.
   CSP không có frontier / explored nên trang này có bố cục riêng; chỉ mượn các hàm vẽ và
   cầu nối Python của web/shared/engine.js. Thuật toán: core/algorithms/ac3.py, backtracking.py;
   bài toán: problems/australia.py; ghi từng bước: tracing/csp_tracer.py.
   ============================================================================ */

const VALUE_COLOR = { R: [240, 92, 104], G: [88, 204, 128], B: [92, 146, 255], 1: [255, 190, 90], 2: [120, 214, 220], 3: [190, 150, 255] };
const TONE = { ok: COL.green, bad: COL.red, gold: COL.gold, warn: COL.orange, dim: COL.muted };
const FAINT = [70, 82, 112], LAND = [44, 54, 78], INK = [12, 16, 26];

/* Đường biên các bang theo (kinh độ, vĩ độ), rút gọn; điểm trên biên chung trùng nhau để không hở. */
const REGIONS = {
  WA: [129, -14.9, 128, -14.8, 127, -13.9, 125.8, -14.3, 124.6, -15.4, 124.4, -16.4, 123.6, -17.3, 122.9, -16.6, 122.2, -17.9, 121.5, -19, 119.2, -20, 116.8, -20.6, 115, -21.6, 114.1, -21.9, 113.7, -23, 113.5, -24.4, 114.2, -26.2, 114.1, -27.6, 114.8, -29.3, 115.7, -31.7, 115.6, -33.4, 115, -34.2, 116.6, -35, 118.1, -35, 119.8, -34, 121.9, -33.85, 123.6, -33.85, 124.2, -32.95, 126.1, -32.25, 129, -31.65, 129, -26],
  NT: [129, -14.9, 129.7, -14.9, 129.6, -13.9, 130.3, -13.2, 130.8, -12.4, 132.4, -12.2, 132.6, -11.4, 133.9, -11.8, 135.2, -12.2, 136.8, -12.2, 136.4, -13.2, 135.9, -13.7, 135.5, -14.8, 136.7, -15.8, 138, -16.6, 138, -26, 129, -26],
  Q: [138, -16.6, 139.2, -17.5, 140.8, -17.5, 141.3, -16.2, 141.6, -14.4, 141.6, -12.8, 142.1, -11.1, 142.6, -10.8, 143.2, -12.3, 143.6, -14.2, 144.6, -14.4, 145.3, -15.5, 145.9, -17.1, 146.3, -18.9, 147.8, -19.8, 149.2, -21.1, 150, -22.2, 150.8, -23.4, 152.1, -24.7, 153.2, -25.8, 153.1, -27.2, 153.5, -28.2, 152, -28.7, 149, -29, 141, -29, 141, -26, 138, -26],
  NSW: [141, -29, 149, -29, 152, -28.7, 153.5, -28.2, 153.1, -30.4, 152.5, -32.2, 151.4, -33.5, 150.8, -34.9, 150.1, -36.2, 149.95, -37.5, 148.1, -36.8, 147, -36.1, 145, -35.9, 143.4, -34.8, 142, -34.1, 141, -34],
  V: [141, -34, 142, -34.1, 143.4, -34.8, 145, -35.9, 147, -36.1, 148.1, -36.8, 149.95, -37.5, 148, -37.9, 146.4, -39.1, 145.5, -38.4, 144.9, -37.9, 144.4, -38.2, 143.5, -38.85, 141.6, -38.35, 141, -38.05],
  SA: [129, -26, 138, -26, 141, -26, 141, -38.05, 139.8, -37.2, 139.6, -36, 138.5, -35.6, 138.5, -34.8, 138, -34.2, 137.8, -35.1, 137, -35.2, 137.5, -34.1, 137.8, -32.8, 136.9, -33.8, 135.9, -34.9, 135.2, -34.5, 134.2, -32.9, 133.5, -32.1, 131.2, -31.5, 129, -31.65],
  T: [144.7, -40.7, 146.5, -41.1, 148.2, -40.8, 148.3, -42, 147.9, -43.1, 146.9, -43.6, 146, -43.5, 145.3, -42.4],
};
const LABEL_AT = { WA: [121.5, -26], NT: [133.5, -19.6], SA: [134.7, -29], Q: [145, -23], NSW: [146.6, -32], V: [144.2, -36.95], T: [151.4, -42] };
const NEAR = { V: 1, T: 1 };                 // vùng nhỏ: thẻ biến thu gọn
const ABK_AT = { A: [0.2, 0.72], B: [0.5, 0.2], K: [0.8, 0.72] };
const ABK_EDGES = [["A", "B", "A < B"], ["B", "K", "B < K"], ["A", "K", "A ≠ K"]];

const LY = {
  W: 1400, H: 900,
  code: { x: 12, y: 80, w: 528, h: 626 }, map: { x: 552, y: 80, w: 484, h: 410 }, side: { x: 1048, y: 80, w: 340, h: 410 },
  log: { x: 552, y: 502, w: 836, h: 204 }, belt: { x: 12, y: 718, w: 1376, h: 104 }, barY: 832, btnY: 846,
};
const geo = (lon, lat) => [LY.map.x + 34 + (lon - 113.3) * 0.89 * 11.2, LY.map.y + 36 + (-10.4 - lat) * 11.2];

const A = {
  algo: "ac3", inference: "fc", preset: 0, speedI: 2, evI: 0, evT: 0, playing: false, one: false,
  toast: ["", 0], cap: "", capAge: 0, buttons: [], tabs: [], anim: new Map(), belt: new Map(), logY: 0, barAt: 0, acc: [90, 200, 255],

  async start() {
    cv = document.getElementById("c"); ctx = cv.getContext("2d");
    W = LY.W; H = LY.H; resize();
    const st = document.getElementById("status");
    try {
      await loadPython("../../", t => { st.textContent = t; });
      this.info = PY.cspInfo();
      this.loadPreset(0);
      st.style.display = "none";
      let last = performance.now();
      const frame = now => {
        const dt = Math.min(0.05, (now - last) / 1000); last = now;
        this.update(dt); this.draw(); requestAnimationFrame(frame);
      };
      requestAnimationFrame(frame);
      window.addEventListener("pointerdown", e => { if (e.target.id === "c") this.click(pointer(e)); });
      window.addEventListener("keydown", e => this.key(e));
    } catch (e) { st.textContent = "Không khởi động được: " + e.message; console.error(e); }
  },

  get presets() { return this.info.presets[this.algo]; },
  get ev() { return this.rec.events[this.evI]; },
  get last() { return this.rec.events.length - 1; },
  get isMap() { return this.setup.kind === "map"; },

  loadPreset(i) { if (this.presets[i]) this.load(this.presets[i][1], i); },
  load(setup, preset = -1) {
    this.setup = setup; this.preset = preset;
    this.rec = PY.cspRecord(this.algo, setup, this.inference);
    this.rec.arcs.forEach((a, i) => { a.id = a.join("-"); a.i = i; });
    this.evI = 0; this.evT = 0; this.playing = false; this.one = false; this.logY = 0;
    this.anim.clear(); this.belt.clear();
    const r = LY.code;
    this.lh = Math.min(22, (r.h - 122) / this.rec.code.length);
    let fs = Math.min(15, this.lh - 2.5);
    const widest = Math.max(...this.rec.code.map(l => tw(this.halve(l), fs, false, true)));
    this.fs = Math.max(9, Math.min(fs, fs * (r.w - 62) / widest));
    this.barAt = r.y + 38;
  },
  halve(l) { const n = l.length - l.trimStart().length; return " ".repeat(n / 2) + l.trimStart(); },
  setAlgo(a) {
    if (a === this.algo) return;
    const i = this.preset; this.algo = a;
    this.loadPreset(i === 2 ? 2 : 0);             // bài A < B < K có ở cả hai thuật toán
  },
  setInference(k) {
    if (this.algo !== "backtracking" || k === this.inference) return;
    this.inference = k; this.load(this.setup, this.preset);
  },
  seek(i) { this.evI = Math.max(0, Math.min(this.last, i)); this.evT = 0; this.one = false; },

  press(k) {
    if (k === "play") { if (this.evI >= this.last) this.seek(0); this.playing = !this.playing; }
    else if (k === "next") { this.playing = false; this.seek(this.evI + 1); this.one = true; }
    else if (k === "back") { this.playing = false; this.seek(this.evI - 1); }
    else if (k === "jump") { let j = this.evI + 1; while (j < this.last && !this.rec.events[j].jump) j++; this.seek(j); this.one = true; }
    else if (k === "reset") { this.playing = false; this.seek(0); }
    else if (k === "end") { this.playing = false; this.seek(this.last); }
    else if (k === "slow") this.speedI = Math.max(0, this.speedI - 1);
    else if (k === "fast") this.speedI = Math.min(SPEEDS.length - 1, this.speedI + 1);
    else if (k === "rand") this.load(PY.cspRandom(this.algo));
    else if (k === "next_inf") this.setInference(this.inference === "fc" ? "none" : "fc");
    else if (k.startsWith("alg_")) this.setAlgo(k.slice(4));
    else if (k.startsWith("inf_")) this.setInference(k.slice(4));
    else if (/^p\d$/.test(k)) this.loadPreset(+k[1]);
  },
  key(e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const map = { " ": "play", ArrowRight: "next", ArrowLeft: "back", ArrowUp: "fast", ArrowDown: "slow", n: "jump", r: "reset", End: "end", g: "rand", m: "next_inf", 1: "p0", 2: "p1", 3: "p2" };
    for (const a in this.info.algos) map[this.info.algos[a].hotkey] = "alg_" + a;
    const k = map[e.key.length === 1 ? e.key.toLowerCase() : e.key];
    if (k) { e.preventDefault(); this.press(k); }
  },
  click(m) {
    for (const b of [...this.tabs, ...this.buttons]) if (inRect(m, b)) { this.press(b.key); return; }
    if (m.y >= LY.barY - 6 && m.y <= LY.barY + 10) { this.playing = false; this.seek(Math.floor((m.x - 12) / (W - 24) * (this.last + 1))); return; }
    const v = this.isMap && inRect(m, LY.map) ? this.regionAt(m) : null;
    if (!v) return;
    if (this.algo !== "ac3") { this.toast = ["Cho sẵn màu từng vùng chỉ dùng với AC-3. Backtracking: bấm Ngẫu nhiên để đổi thứ tự biến.", 3]; return; }
    const cyc = [null, ...this.info.colors], assigned = { ...this.setup.assigned };
    const c = cyc[(cyc.indexOf(assigned[v] || null) + 1) % cyc.length];
    if (c) assigned[v] = c; else delete assigned[v];
    this.load({ ...this.setup, assigned });
  },
  regionAt(m) {
    for (const v in REGIONS) { const [x, y] = this.at(v); if (Math.abs(m.x - x) < 27 && Math.abs(m.y - y) < 17) return v; }
    for (const v in REGIONS) {
      const p = REGIONS[v]; let hit = false;
      for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) {
        const [xi, yi] = geo(p[i], p[i + 1]), [xj, yj] = geo(p[j], p[j + 1]);
        if ((yi > m.y) !== (yj > m.y) && m.x < (xj - xi) * (m.y - yi) / (yj - yi) + xi) hit = !hit;
      }
      if (hit) return v;
    }
    return null;
  },

  /* Giá trị mờ dần tới đích, theo tên khóa. */
  ease(key, target, k, dt, from = target) {
    const v = sm(this.anim.has(key) ? this.anim.get(key) : from, target, k, dt);
    this.anim.set(key, v); return v;
  },
  val(key, d = 0) { return this.anim.has(key) ? this.anim.get(key) : d; },

  /* Màu một vùng đang mang: đã gán (Backtracking) hoặc miền còn đúng một giá trị (AC-3). */
  valueOf(v, ev) {
    if (this.algo === "backtracking") return ev.asg[v] !== undefined ? ev.asg[v] : null;
    return ev.dom[v].length === 1 ? ev.dom[v][0] : null;
  },

  update(dt) {
    this.toast[1] = Math.max(0, this.toast[1] - dt);
    if (this.playing || this.one) {
      this.evT += dt * SPEEDS[this.speedI];
      while (this.playing && this.evT >= this.ev.dur) {
        if (this.evI >= this.last) { this.playing = false; this.evT = this.ev.dur; break; }
        this.evT -= this.ev.dur; this.evI++;
      }
      if (this.one && this.evT >= this.ev.dur) { this.evT = this.ev.dur; this.one = false; }
    }
    const ev = this.ev;
    if (ev.cap !== this.cap) { this.cap = ev.cap; this.capAge = 0; }
    this.capAge += dt;
    this.barAt = sm(this.barAt, LY.code.y + 38 + ev.line * this.lh, 30, dt);
    for (const v of this.rec.variables) {
      this.ease("fill:" + v, this.valueOf(v, ev) !== null ? 1 : 0, 10, dt);
      for (const x of this.rec.dom0[v]) this.ease(`d:${v}:${x}`, ev.dom[v].includes(x) ? 1 : 0, 9, dt);
    }
    const c = this.valueColors(ev);
    for (const v in c) this.anim.set("col:" + v, c[v]);
    this.ease("log", Math.max(0, ev.tn * 22 - (LY.log.h - 66)), 9, dt);
    if (this.algo === "ac3") {
      const seen = new Set();
      ev.queue.forEach((q, i) => {
        const id = q.join("-"), x = this.slotX(i); seen.add(id);
        const a = this.belt.get(id) || { x: x + 60, al: 0 };
        a.x = sm(a.x, x, 9, dt); a.al = sm(a.al, 1, 9, dt); a.q = q; this.belt.set(id, a);
      });
      for (const [id, a] of this.belt) if (!seen.has(id)) { a.al = sm(a.al, 0, 12, dt); a.x = sm(a.x, this.slotX(-1), 9, dt); if (a.al < 0.03) this.belt.delete(id); }
    }
  },
  valueColors(ev) {
    const o = {};
    for (const v of this.rec.variables) { const x = this.valueOf(v, ev); if (x !== null) o[v] = VALUE_COLOR[x]; }
    return o;
  },
  slotX(i) { return LY.belt.x + 158 + i * 66; },

  draw() {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = css(COL.bg); ctx.fillRect(0, 0, window.innerWidth, window.innerHeight);
    ctx.setTransform(dpr * scale, 0, 0, dpr * scale, dpr * offX, dpr * offY);
    const ev = this.ev, goal = this.info.algos[this.algo].color;
    this.acc = mixc(this.acc, goal, 0.15);
    this.drawHeader(ev); this.drawCode(ev); this.drawMap(ev); this.drawSide(ev); this.drawLog(ev); this.drawBelt(ev); this.drawControls();
    if (this.toast[1] > 0) {
      const w = tw(this.toast[0], 14) + 36, x = (W - w) / 2, al = Math.min(1, this.toast[1] / 0.4);
      ctx.globalAlpha = al; fillRR(x, 664, w, 34, 17, "rgb(60,40,18)"); strokeRR(x, 664, w, 34, 17, css(COL.orange), 2); ctx.globalAlpha = 1;
      T(this.toast[0], W / 2, 681, { s: 14, c: COL.orange, a: "center", v: "middle", al });
    }
  },

  drawHeader(ev) {
    const al = this.info.algos[this.algo];
    T(al.full, 16, 8, { s: 26, b: 1, c: this.acc });
    T(`${this.isMap ? "Tô màu bản đồ Úc" : "A < B < K, A ≠ K"} · ${al.sub}`, 18, 45, { s: 14, c: COL.muted });
    this.tabs = [];
    const tab = (x, w, label, key, on, off) => {
      const r = { x, y: 16, w, h: 44, key }; if (!off) this.tabs.push(r);
      fillRR(x, 16, w, 44, 10, on && !off ? css(this.acc) : !off && inRect(mouse, r) ? "rgb(52,64,92)" : css(COL.panel));
      if (!on || off) strokeRR(x, 16, w, 44, 10, css(COL.panelL), 1);
      T(label, x + w / 2, 39, { s: 16, b: 1, c: on && !off ? INK : COL.text, a: "center", v: "middle", al: off ? 0.3 : 1 });
    };
    let x = 430;
    for (const k in this.info.algos) { const w = k === "ac3" ? 86 : 136; tab(x, w, this.info.algos[k].name, "alg_" + k, k === this.algo); x += w + 8; }
    x += 18;
    if (this.algo === "backtracking")
      for (const k in this.info.inferences) { const w = k === "fc" ? 156 : 140; tab(x, w, this.info.inferences[k], "inf_" + k, k === this.inference); x += w + 8; }
    let cx = W - 12;
    for (const [i, [name, v]] of [...ev.chips.entries()].reverse()) {
      const w = tw(name, 13) + 24, col = [COL.cyan, COL.red, COL.gold][i];
      cx -= w; fillRR(cx, 12, w, 54, 10, css(COL.panel)); strokeRR(cx, 12, w, 54, 10, css(shade(col, 0.55)), 1);
      T(name, cx + w / 2, 18, { s: 13, c: COL.muted, a: "center" }); T(String(v), cx + w / 2, 35, { s: 22, b: 1, c: col, a: "center" });
      cx -= 8;
    }
  },

  drawCode(ev) {
    const r = LY.code, lh = this.lh, fs = this.fs, acc = this.acc;
    panel(r, "mã nguồn", acc); strokeRR(r.x, r.y, r.w, r.h, 14, css(shade(acc, 0.6)), 2);
    T(`dòng ${ev.line + 1} · sự kiện ${this.evI + 1}/${this.last + 1}`, r.x + r.w - 14, r.y + 12, { s: 13, c: COL.muted, a: "right" });
    fillRR(r.x + 8, this.barAt, r.w - 16, lh, 5, css(acc, 0.18)); fillRR(r.x + 8, this.barAt, 4, lh, 2, css(acc));
    this.rec.code.forEach((ln, i) => {
      if (!ln.trim()) return;
      const y = r.y + 38 + i * lh + lh / 2, on = i === ev.line;
      T(String(i + 1), r.x + 36, y, { s: Math.min(12, fs), f: "m", c: on ? acc : FAINT, a: "right", v: "middle" });
      let x = r.x + 48;
      for (const [s, c] of tokenize(ln)) { T(s, x, y, { s: fs, f: "m", c: on ? c : shade(c, 0.6), v: "middle" }); x += tw(s, fs, false, true); }
    });
    const cy = r.y + r.h - 74, cw = r.w - 20;
    fillRR(r.x + 10, cy, cw, 64, 10, "rgb(14,20,34)"); strokeRR(r.x + 10, cy, cw, 64, 10, css(COL.panelL), 1);
    wrapText(this.cap, 15, cw - 24).slice(0, 3).forEach((l, k) => T(l, r.x + 22, cy + 7 + k * 18, { s: 15, al: Math.min(1, this.capAge / 0.2) }));
  },

  poly(v) {
    const p = REGIONS[v]; ctx.beginPath();
    for (let i = 0; i < p.length; i += 2) { const q = geo(p[i], p[i + 1]); i ? ctx.lineTo(...q) : ctx.moveTo(...q); }
    ctx.closePath(); ctx.lineJoin = "round";
  },
  at(v) {
    if (this.isMap) return geo(...LABEL_AT[v]);
    const [u, w] = ABK_AT[v]; return [LY.map.x + u * LY.map.w, LY.map.y + 50 + w * (LY.map.h - 70)];
  },
  ring(v, ev) { return v === ev.a ? COL.orange : v === ev.b ? COL.cyan : null; },

  drawMap(ev) {
    const r = LY.map, t = 0.5 + 0.5 * Math.sin(performance.now() / 220);
    panel(r, this.isMap ? "bản đồ" : "đồ thị ràng buộc", COL.gold);
    if (this.isMap) {
      T(this.algo === "ac3" ? "bấm vào một vùng để cho sẵn màu" : "thứ tự: " + this.rec.variables.join(" → "), r.x + r.w - 14, r.y + 12, { s: 12, c: COL.muted, a: "right" });
      const vs = [...this.rec.variables], focus = v => (this.ring(v, ev) ? 1 : 0);
      for (const v of vs) {
        const f = this.val("fill:" + v), col = this.val("col:" + v, LAND);
        this.poly(v); ctx.fillStyle = css(mixc(LAND, shade(col, 0.8), f)); ctx.fill();
        ctx.strokeStyle = css(COL.bg); ctx.lineWidth = 2; ctx.stroke();
      }
      for (const v of vs.filter(focus)) { this.poly(v); ctx.strokeStyle = css(this.ring(v, ev), 0.65 + 0.35 * t); ctx.lineWidth = 3; ctx.stroke(); }
      for (const [a, b] of this.info.edges) line(...this.at(a), ...this.at(b), "rgba(228,234,246,0.22)", 1.5);
    } else {
      for (const [a, b, label] of ABK_EDGES) {
        const p = this.at(a), q = this.at(b), mx = (p[0] + q[0]) / 2, my = (p[1] + q[1]) / 2;
        line(...p, ...q, css(FAINT), 2);
        const dx = a === "A" && b === "B" ? -46 : b === "K" && a === "B" ? 46 : 0, dy = dx ? -10 : 22;
        T(label, mx + dx, my + dy, { s: 17, b: 1, c: COL.muted, a: "center", v: "middle" });
      }
    }
    if (ev.a && ev.b) this.arrow(this.at(ev.a), this.at(ev.b), ev.test === null ? COL.orange : ev.test ? COL.green : COL.red);
    for (const v of this.rec.variables) this.drawVar(v, ev);
  },
  arrow(p, q, col) {
    const d = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, u = [(q[0] - p[0]) / d, (q[1] - p[1]) / d], e = Math.max(14, d - (this.isMap ? 24 : 48));
    const x = p[0] + u[0] * e, y = p[1] + u[1] * e;
    line(p[0], p[1], x, y, css(COL.bg), 8); line(p[0], p[1], x, y, css(col), 4);
    ctx.beginPath(); ctx.moveTo(x + u[0] * 10, y + u[1] * 10); ctx.lineTo(x - u[1] * 8, y + u[0] * 8); ctx.lineTo(x + u[1] * 8, y - u[0] * 8); ctx.fillStyle = css(col); ctx.fill();
  },
  /* Thẻ tên biến trên bản đồ, dưới tên là các giá trị còn trong miền (chấm rỗng = đã bị loại). */
  drawVar(v, ev) {
    const [x, y] = this.at(v), val = this.valueOf(v, ev), ring = this.ring(v, ev), big = !this.isMap, dom = this.rec.dom0[v];
    const w = big ? 104 : NEAR[v] ? 46 : 54, h = big ? 74 : NEAR[v] ? 30 : 38, gap = big ? 28 : 14, rad = big ? 11 : 4.5;
    fillRR(x - w / 2, y - h / 2, w, h, 9, "rgba(13,17,27,0.86)");
    strokeRR(x - w / 2, y - h / 2, w, h, 9, css(ring || (val !== null ? VALUE_COLOR[val] : FAINT)), ring ? 2.5 : 1.5);
    T(v, x, y - h * 0.2, { s: big ? 24 : NEAR[v] ? 13 : 15, b: 1, a: "center", v: "middle", c: val !== null ? mixc(VALUE_COLOR[val], [255, 255, 255], 0.35) : COL.text });
    dom.forEach((d, i) => {
      const cx = x + (i - (dom.length - 1) / 2) * gap, cy = y + h * 0.26, al = this.val(`d:${v}:${d}`, 1);
      circle(cx, cy, rad, css(mixc([30, 38, 56], VALUE_COLOR[d], al)));
      if (big) T(String(d), cx, cy + 1, { s: 14, b: 1, c: al > 0.5 ? INK : FAINT, a: "center", v: "middle" });
    });
  },

  drawSide(ev) {
    const r = LY.side, vs = this.rec.variables, rh = Math.min(35, 250 / vs.length);
    panel(r, "MIỀN GIÁ TRỊ", COL.gold);
    T(this.algo === "ac3" ? "đỏ = sắp bị xóa" : "khung sáng = đã gán", r.x + r.w - 14, r.y + 12, { s: 12, c: COL.muted, a: "right" });
    vs.forEach((v, i) => {
      const y = r.y + 38 + i * rh, ring = this.ring(v, ev), mid = y + rh / 2;
      if (ring) { fillRR(r.x + 8, y + 1, r.w - 16, rh - 2, 7, css(ring, 0.13)); fillRR(r.x + 8, y + 1, 4, rh - 2, 2, css(ring)); }
      T(v, r.x + 24, mid, { s: 16, b: 1, c: ring || COL.text, v: "middle" });
      const mk = ev.marks[v] || [];
      this.rec.dom0[v].forEach((d, k) => {
        const x = r.x + 84 + k * 46, al = this.val(`d:${v}:${d}`, 1), c = VALUE_COLOR[d], marked = mk.includes(d);
        const tried = (v === ev.a && d === ev.x) || (v === ev.b && d === ev.y), h = rh - 9;
        fillRR(x, mid - h / 2, 38, h, 7, css(mixc([28, 35, 52], c, al)));
        T(String(d), x + 19, mid + 1, { s: 15, b: 1, c: al > 0.5 ? INK : FAINT, a: "center", v: "middle" });
        if (marked) strokeRR(x - 2, mid - h / 2 - 2, 42, h + 4, 8, css(COL.red), 3);
        else if (tried) strokeRR(x - 2, mid - h / 2 - 2, 42, h + 4, 8, "rgb(255,255,255)", 2.5);
        else if (this.algo === "backtracking" && ev.asg[v] === d) strokeRR(x - 2, mid - h / 2 - 2, 42, h + 4, 8, css(COL.gold), 2.5);
        if (marked || al < 0.4) line(x + 6, mid, x + 32, mid, css(marked ? COL.red : FAINT), 2);
      });
      const n = ev.dom[v].length;
      T(this.algo === "backtracking" && ev.asg[v] !== undefined ? `= ${ev.asg[v]}` : n ? `còn ${n}` : "RỖNG", r.x + r.w - 18, mid, { s: 14, b: !n, c: !n ? COL.red : COL.muted, a: "right", v: "middle" });
    });
    const y = r.y + 296;
    line(r.x + 14, y, r.x + r.w - 14, y, css(COL.panelL));
    if (ev.a) {
      const box = (x, name, v, c) => {
        fillRR(x, y + 12, 104, 40, 9, "rgb(14,20,34)"); strokeRR(x, y + 12, 104, 40, 9, css(name ? c : FAINT), 2);
        T(name ? `${name} = ${v === null || v === undefined ? "?" : v}` : "–", x + 52, y + 33, { s: 17, b: 1, c: name ? (VALUE_COLOR[v] || COL.text) : FAINT, a: "center", v: "middle" });
      };
      box(r.x + 18, ev.a, ev.x, COL.orange); box(r.x + r.w - 122, ev.b, ev.y, COL.cyan);
      const [sym, c] = ev.test === null ? ["?", COL.muted] : ev.test ? ["✓", COL.green] : ["✗", COL.red];
      circle(r.x + r.w / 2, y + 32, 17, css(shade(c, 0.35))); T(sym, r.x + r.w / 2, y + 33, { s: 20, b: 1, c, a: "center", v: "middle" });
    } else T("chưa xét biến nào", r.x + r.w / 2, y + 33, { s: 14, c: COL.muted, a: "center", v: "middle" });
    if (ev.verdict) {
      const c = TONE[ev.verdict[0]];
      fillRR(r.x + 18, y + 64, r.w - 36, 38, 19, css(shade(c, 0.28))); strokeRR(r.x + 18, y + 64, r.w - 36, 38, 19, css(c), 2);
      T(ev.verdict[1], r.x + r.w / 2, y + 84, { s: 16, b: 1, c, a: "center", v: "middle" });
    }
  },

  drawLog(ev) {
    const r = LY.log, ac = this.algo === "ac3", heads = ac ? ["Bước", "Cung", "Xóa", "Miền còn lại"] : ["Var", "Value", "FC", "Result"];
    const xs = ac ? [0, 80, 190, 340] : [0, 110, 190, 560];
    panel(r, ac ? "BẢNG TỪNG BƯỚC AC-3" : "BẢNG BACKTRACKING", this.acc);
    T(`${ev.tn} dòng`, r.x + r.w - 16, r.y + 12, { s: 13, c: COL.muted, a: "right" });
    heads.forEach((h, i) => T(h, r.x + 24 + xs[i], r.y + 34, { s: 13, b: 1, c: COL.muted }));
    line(r.x + 14, r.y + 54, r.x + r.w - 14, r.y + 54, css(COL.panelL));
    const top = r.y + 57, off = this.val("log");
    ctx.save(); ctx.beginPath(); ctx.rect(r.x + 6, top, r.w - 12, r.h - 62); ctx.clip();
    for (let i = Math.max(0, Math.floor(off / 22) - 1); i < ev.tn; i++) {
      const row = this.rec.rows[i], y = top + i * 22 - off, c = TONE[row.tone];
      if (i === ev.tn - 1) fillRR(r.x + 12, y + 1, r.w - 24, 20, 5, css(c, 0.13));
      row.cells.forEach((s, k) => T(s, r.x + 24 + xs[k] + (k === 0 && !ac ? row.depth * 6 : 0), y + 12, { s: 14, f: "m", v: "middle", c: k === 3 && !ac ? c : k === 2 && ac ? c : row.tone === "dim" ? COL.muted : COL.text }));
    }
    ctx.restore();
    if (!ev.tn) T("chưa có dòng nào", r.x + r.w / 2, r.y + 120, { s: 14, c: COL.muted, a: "center", v: "middle" });
  },

  drawBelt(ev) {
    const r = LY.belt, acc = this.acc;
    panel(r); strokeRR(r.x, r.y, r.w, r.h, 14, css(shade(acc, 0.6)), 2);
    if (this.algo === "ac3") {
      T("QUEUE", 28, r.y + 20, { s: 15, b: 1, c: acc }); T("các cung chờ xét", 28, r.y + 42, { s: 13, c: COL.muted }); T(`${ev.queue.length} cung`, 28, r.y + 63, { s: 13, c: COL.muted });
      T("ĐẦU  (REMOVE_FIRST)", this.slotX(0), r.y + 10, { s: 12, b: 1, c: COL.green }); T("CUỐI  (append)", r.x + r.w - 16, r.y + 10, { s: 12, b: 1, c: COL.orange, a: "right" });
      ctx.save(); ctx.beginPath(); ctx.rect(this.slotX(0) - 6, r.y + 26, r.w - 164, 72); ctx.clip();
      for (const [id, a] of this.belt) {
        const fresh = ev.pushed && ev.pushed.join("-") === id;
        ctx.globalAlpha = a.al; fillRR(a.x, r.y + 34, 60, 54, 9, "rgb(14,20,34)"); strokeRR(a.x, r.y + 34, 60, 54, 9, css(fresh ? COL.green : COL.blue), fresh ? 3 : 1.5); ctx.globalAlpha = 1;
        T(a.q[0], a.x + 30, r.y + 48, { s: 14, b: 1, a: "center", v: "middle", al: a.al }); T("↓", a.x + 30, r.y + 61, { s: 11, c: COL.muted, a: "center", v: "middle", al: a.al }); T(a.q[1], a.x + 30, r.y + 75, { s: 14, b: 1, a: "center", v: "middle", al: a.al });
      }
      ctx.restore();
      const over = ev.queue.length - 18;
      if (over > 0) T(`+${over} cung nữa`, r.x + r.w - 130, r.y + 10, { s: 12, c: COL.muted, a: "right" });
      if (!ev.queue.length) T("queue rỗng", r.x + r.w / 2, r.y + 60, { s: 15, c: COL.muted, a: "center", v: "middle" });
      return;
    }
    const vs = this.rec.variables, n = Object.keys(ev.asg).length, x0 = 180, pitch = Math.min(168, (r.x + r.w - 20 - x0) / vs.length), w = pitch - 32;
    T("ASSIGNMENT", 28, r.y + 20, { s: 15, b: 1, c: acc }); T("theo thứ tự biến", 28, r.y + 42, { s: 13, c: COL.muted }); T(`đã gán ${n}/${vs.length}`, 28, r.y + 63, { s: 13, c: COL.muted });
    vs.forEach((v, i) => {
      const x = x0 + i * pitch, set = ev.asg[v] !== undefined, now = v === ev.a, c = set ? VALUE_COLOR[ev.asg[v]] : FAINT;
      if (i) { line(x - 28, r.y + 54, x - 8, r.y + 54, css(set ? COL.text : FAINT), 2); ctx.beginPath(); ctx.moveTo(x - 4, r.y + 54); ctx.lineTo(x - 11, r.y + 49); ctx.lineTo(x - 11, r.y + 59); ctx.fillStyle = css(set ? COL.text : FAINT); ctx.fill(); }
      fillRR(x, r.y + 24, w, 60, 10, set ? css(shade(c, 0.32)) : "rgb(14,20,34)"); strokeRR(x, r.y + 24, w, 60, 10, css(now ? COL.orange : c), now ? 3 : 1.5);
      T(v, x + w / 2, r.y + 42, { s: 17, b: 1, c: set || now ? COL.text : COL.muted, a: "center", v: "middle" });
      T(set ? `= ${ev.asg[v]}` : now && ev.x !== null ? `thử ${ev.x}` : "chưa gán", x + w / 2, r.y + 66, { s: 14, b: set, c: set ? c : now ? COL.orange : FAINT, a: "center", v: "middle" });
    });
  },

  drawControls() {
    const y = LY.btnY, b = []; let bx = 12, sx = 0;
    const add = (w, label, key, active) => { b.push({ x: bx, y, w, h: 40, label, key, active }); bx += w + 8; };
    add(80, "Về đầu", "reset"); add(70, "Lùi", "back"); add(90, this.playing ? "Dừng" : "Phát", "play", this.playing); add(70, "Tiếp", "next");
    add(112, this.info.algos[this.algo].jump, "jump"); add(92, "Về cuối", "end");
    add(38, "−", "slow"); sx = bx + 22; bx += 52; add(38, "+", "fast");
    bx += 100; const px = bx - 14;
    this.presets.forEach((p, i) => add(122, p[0], "p" + i, i === this.preset));
    add(120, "Ngẫu nhiên", "rand");
    this.buttons = b;
    fillRR(12, LY.barY, W - 24, 6, 3, css(COL.panelL));
    fillRR(12, LY.barY, Math.max(6, (W - 24) * (this.evI + Math.min(1, this.evT / this.ev.dur)) / (this.last + 1)), 6, 3, css(this.acc));
    for (const k of b) {
      fillRR(k.x, k.y, k.w, k.h, 10, k.active ? css(this.acc) : inRect(mouse, k) ? "rgb(52,64,92)" : css(COL.panelL));
      T(k.label, k.x + k.w / 2, k.y + 21, { s: 15, b: 1, c: k.active ? INK : COL.text, a: "center", v: "middle" });
    }
    T(`x${SPEEDS[this.speedI]}`, sx, y + 21, { s: 16, b: 1, c: this.acc, a: "center", v: "middle" });
    T("Bài mẫu:", px + 6, y + 21, { s: 14, c: COL.muted, a: "right", v: "middle" });
  },
};

A.start();
