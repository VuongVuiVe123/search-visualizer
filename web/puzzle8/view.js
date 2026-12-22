"use strict";

/* View của bài 8-puzzle: CHỈ VẼ bàn cờ 3x3 trượt ô, thẻ trạng thái, hộp thoại tự đặt.
   Trạng thái đầu, đích và các bài mẫu khai báo ở problems/puzzle8.py (Python),
   tệp này đọc chúng qua View.problem (nạp lúc khởi động trong engine.js).
   Trạng thái từ Python là bàn 3x3 [[1,2,3],[4,0,6],[7,5,8]]; để vẽ thì trải phẳng thành 9 ô. */

const flat = state => state.flat();                                  // [[1,2,3],...] -> [1,2,3,...]
const grid = a => [a.slice(0, 3), a.slice(3, 6), a.slice(6, 9)];      // ngược lại
const TILE = { 1: [239, 122, 122], 2: [240, 170, 110], 3: [240, 214, 110], 4: [150, 215, 120], 5: [100, 210, 190], 6: [100, 170, 240], 7: [150, 130, 240], 8: [210, 130, 220] };

class BigBoard {
  constructor(x, y, size = 132) {
    this.x = x; this.y = y; this.size = size; this.ts = Math.floor((size - 16) / 3) - 2;
    this.state = null; this.pos = {}; this.alpha = 1;
  }
  slot(i) { const r = Math.floor(i / 3), c = i % 3, st = this.ts + 4; return [8 + c * st, 8 + r * st]; }
  setState(state, from) {
    state = flat(state);
    this.state = state;
    if (from) for (const v in from.pos) this.pos[v] = from.pos[v].slice();
    state.forEach((v, i) => { if (v && !this.pos[v]) this.pos[v] = this.slot(i); });
  }
  update(dt) {
    if (!this.state) return;
    this.state.forEach((v, i) => {
      if (!v) return;
      const [tx, ty] = this.slot(i), p = this.pos[v];
      p[0] = sm(p[0], tx, 10, dt); p[1] = sm(p[1], ty, 10, dt);
    });
  }
  get cx() { return this.x + this.size / 2; }
  get cy() { return this.y + this.size / 2; }
  draw(border, alpha = 1) {
    ctx.save(); ctx.globalAlpha = alpha; ctx.translate(this.x, this.y);
    fillRR(0, 0, this.size, this.size, 12, "rgb(24,30,48)");
    for (let i = 0; i < 9; i++) { const [sx, sy] = this.slot(i); fillRR(sx, sy, this.ts, this.ts, 8, "rgb(14,18,30)"); }
    if (this.state) {
      this.state.forEach((v, i) => {
        if (!v) return;
        const [px, py] = this.pos[v], [tx, ty] = this.slot(i);
        const mv = Math.min(1, Math.hypot(px - tx, py - ty) / 20);
        if (mv > 0.05) fillRR(px + 2, py + 5, this.ts, this.ts, 8, "rgba(0,0,0,0.35)");
        fillRR(px, py - 2 * mv, this.ts, this.ts, 8, css(TILE[v]));
        T(String(v), px + this.ts / 2, py + this.ts / 2 - 2 * mv, { s: 26, b: 1, c: [26, 26, 40], a: "center", v: "middle" });
      });
    }
    strokeRR(0, 0, this.size, this.size, 12, css(border), 3);
    ctx.restore();
  }
}

/* Một belief (BFS / DFS trong môi trường không cảm biến / quan sát một phần) là danh sách các bàn cờ. */
const isBelief = state => Array.isArray(state[0]) && Array.isArray(state[0][0]);
const ARROW = { "Lên": "↑", "Xuống": "↓", "Trái": "←", "Phải": "→" };

function drawMiniBoard(g, pw, ph, state) {
  const rad = (x, y, w, h, r) => { g.beginPath(); g.roundRect ? g.roundRect(x, y, w, h, r) : g.rect(x, y, w, h); };
  g.fillStyle = "rgb(26,33,52)"; rad(0, 0, pw, pw, Math.max(4, pw / 7)); g.fill();
  const pad = Math.max(2, pw / 12), gap = Math.max(1, pw / 26), ts = (pw - 2 * pad - 2 * gap) / 3;
  g.textAlign = "center"; g.textBaseline = "middle"; g.font = `bold ${Math.max(8, ts * 0.78)}px ${SANS}`;
  flat(state).forEach((v, i) => {
    const r = Math.floor(i / 3), c = i % 3, x = pad + c * (ts + gap), y = pad + r * (ts + gap);
    g.fillStyle = v ? css(TILE[v]) : "rgb(12,16,26)"; rad(x, y, ts, ts, 3); g.fill();
    if (v && ts >= 6) { g.fillStyle = "rgb(26,26,40)"; g.fillText(String(v), x + ts / 2, y + ts / 2 + ts * 0.04); }
  });
}

const MOD = { x: 350, y: 200, w: 700, h: 500 };

const View = {
  id: "puzzle8", pythonBase: "../../", problem: null,
  layout: {
    W: 1400, H: 900, lh: 20,
    code: { x: 12, y: 92, w: 528, h: 540 }, tab: { x: 552, y: 92, w: 468, h: 540 },
    qy: 644, ey: 752, barY: 832, btnY: 846, presetX: 688,
    qx: 150, qp: 60, qmax: 20, qcard: { w: 46, h: 46 }, ecard: { w: 52, h: 52 }, estep: 58, emax: 20,
    cell: { w: 50, h: 50, gap: 6 },
  },
  tableTitle: "bảng trạng thái theo độ sâu  (mỗi ô = một nút)",
  tableTitleLimited: "bảng node theo độ sâu  (số ở góc = limit còn lại)",
  nodeBoard: new BigBoard(1032 + 356 / 2 - 66, 92 + 56),
  childBoard: new BigBoard(1032 + 356 / 2 - 66, 92 + 56 + 132 + 68),
  lastChildKey: null, replay: null,

  get goal() { return this.problem.goal.slice(); },
  presets(algo) { const ps = this.problem.presets; return ps[algo] || ps[Object.keys(ps)[0]]; },
  randomPuzzle(E) { return PY.random("puzzle8", E.algo, this.goal); },
  subtitle() { return "8-puzzle · từng dòng code sáng lên trên hình"; },
  anchors() { return { child: [this.childBoard.cx, this.childBoard.cy], node: [this.nodeBoard.cx, this.nodeBoard.cy] }; },
  drawCard(state, cx, cy, w, h, sc, al) {
    if (isBelief(state)) return drawCached("p8b:" + sk(state), w, h, (g, pw, ph) => drawBeliefGrid(g, pw, ph, state, 1, drawMiniBoard), cx, cy, sc, al);
    return drawCached("p8:" + sk(state), w, h, (g, pw, ph) => drawMiniBoard(g, pw, ph, state), cx, cy, sc, al);
  },
  /* Cỡ thẻ: một bàn cờ (mặc định) hoặc một belief gồm nhiều bàn cờ (thẻ rộng hơn). */
  sizeCards(belief) {
    const L = this.layout;
    if (belief) Object.assign(L, { cell: { w: 132, h: 62, gap: 6 }, qcard: { w: 116, h: 56 }, qp: 124, qmax: 9, ecard: { w: 100, h: 56 }, estep: 106, emax: 11 });
    else Object.assign(L, { cell: { w: 50, h: 50, gap: 6 }, qcard: { w: 46, h: 46 }, qp: 60, qmax: 20, ecard: { w: 52, h: 52 }, estep: 58, emax: 20 });
  },
  extraButtons(E) {
    if (E.mode === "andor") return [{ w: 140, label: E.showPlan ? "Ẩn kế hoạch" : "Xem kế hoạch", key: "replay", active: !!E.showPlan }];
    return [{ w: 140, label: this.replay ? "Dừng" : E.algos[E.algo].replay || "Chạy lời giải", key: "replay", active: !!this.replay }];
  },
  keys: { v: "replay" },
  press(key, E) { if (key === "replay") this.startReplay(E); },
  drawGoal(xr, E) {
    T("Đích", xr - 54, 38, { s: 14, b: 1, c: COL.green, a: "right", v: "middle" });
    this.drawCard(E.goal, xr - 26, 38, 46, 46, 1, 1);
  },

  onLoad(E) {
    this.replay = null;
    this.sizeCards(E.envOn);
    this.nodeBoard.state = null; this.nodeBoard.pos = {};
    this.childBoard.state = null; this.childBoard.pos = {}; this.childBoard.alpha = 0;
    this.lastChildKey = null; this.syncBoards(E.ev, true);
  },
  syncBoards(ev, snap) {
    const nb = this.nodeBoard, cb = this.childBoard;
    if (isBelief(ev.nodeState)) return;
    if (!nb.state || sk(nb.state) !== sk(ev.nodeState)) nb.setState(ev.nodeState);
    const ch = ev.child, ck = ch ? ch.key : null;
    if (ch && ck !== this.lastChildKey) { cb.state = null; cb.pos = {}; cb.setState(ch.state, nb); }
    this.lastChildKey = ck;
    if (snap) for (const b of [nb, cb]) if (b.state) b.state.forEach((v, i) => { if (v) b.pos[v] = b.slot(i); });
  },
  /* ---------- chạy lời giải: bàn cờ lớn trượt lần lượt từng nước từ đầu tới đích ---------- */
  startReplay(E) {
    if (E.mode === "andor") { E.showPlan = !E.showPlan; if (E.showPlan) E.showTree = false; return; }   // AND-OR: bảng đổi thành kế hoạch có điều kiện
    if (this.replay) { this.replay = null; return; }
    if (!E.rec.solution.length) {
      E.toast = [E.mode === "beam" ? "Beam chưa tới đích nên không có đường đi để chạy." : E.mode ? "Chưa đi bước nào, không có gì để chạy." : "Chưa có lời giải để chạy.", 3];
      return;
    }
    const path = E.replayPath();
    E.playing = false; E.seek(E.events.length - 1);
    this.replay = { states: path.map(e => E.rec.nodes[e].state), t: 0, step: E.envOn ? 1.2 : 0.8, k: -1, belief: E.envOn };
  },
  updateReplay(dt, E) {
    const rp = this.replay, nb = this.nodeBoard, last = rp.states.length - 1;
    rp.t += dt * Math.min(8, Math.max(1, E.speed()));
    const k = Math.min(last, Math.floor(rp.t / rp.step));
    if (rp.belief) rp.k = k;
    else if (k !== rp.k) {
      if (rp.k < 0) { nb.state = null; nb.pos = {}; nb.setState(rp.states[0]); nb.state.forEach((v, i) => { if (v) nb.pos[v] = nb.slot(i); }); }
      else nb.setState(rp.states[k]);
      rp.k = k;
    }
    if (k >= last && rp.t > last * rp.step + 1.6) this.replay = null;
  },

  update(dt, ev, E) {
    if (this.replay) this.updateReplay(dt, E);
    else this.syncBoards(ev);
    this.nodeBoard.update(dt); this.childBoard.update(dt);
    this.childBoard.alpha = sm(this.childBoard.alpha, ev.child ? 1 : 0.18, 8, dt);
  },

  drawMain(ev, p, E) {
    if (this.replay) { this.drawReplay(E); return; }
    if (E.envOn) { this.drawBeliefMain(ev, p, E); return; }
    const r = { x: 1032, y: 92, w: 356, h: 540 }, nb = this.nodeBoard, cb = this.childBoard, vb = ev.verdict;
    panel(r, "nút đang xét", COL.orange);
    T(E.nodeLabel(ev), nb.x - 2, nb.y - 20, { s: 15, b: 1, c: COL.orange });
    const [tag, tagCol] = E.nodeTag(ev);
    T(tag, r.x + r.w - 14, nb.y - 19, { s: 14, c: tagCol, a: "right" });
    nb.draw(COL.orange);
    if (ev.act) {
      const cx = r.x + r.w / 2, y = nb.y + nb.size + 12;
      fillRR(cx - 74, y, 148, 30, 15, css(shade(E.acc, 0.3))); strokeRR(cx - 74, y, 148, 30, 15, css(E.acc), 2);
      const g = { "Lên": "↑", "Xuống": "↓", "Trái": "←", "Phải": "→" }[ev.act];
      T(`${g}  ${ev.act}`, cx, y + 15, { s: 18, b: 1, c: E.acc, a: "center", v: "middle" });
    }
    const border = E.verdictColor(vb), ctag = E.childTag(ev);
    T(E.childLabel(ev), cb.x - 2, cb.y - 20, { s: 15, b: 1, c: border });
    if (ctag) T(ctag, r.x + r.w - 14, cb.y - 19, { s: 14, c: COL.gold, a: "right" });
    cb.draw(border, cb.alpha);
    if (E.isRejected(vb) && ev.child) { ctx.fillStyle = `rgba(255,98,112,${0.27 * (0.5 + 0.5 * Math.sin(p * 12))})`; ctx.fillRect(cb.x, cb.y, cb.size, cb.size); }
    E.drawVerdict(r, cb.y + cb.size + 12, ev);
  },

  /* BFS / DFS trên belief: hai thẻ lớn là belief của node và của child (mỗi bàn cờ một trạng thái có thể). */
  drawBeliefMain(ev, p, E) {
    const r = { x: 1032, y: 92, w: 356, h: 540 }, nb = this.nodeBoard, cb = this.childBoard, vb = ev.verdict, bw = r.w - 24;
    panel(r, "belief đang xét", COL.orange);
    const cnt = st => `${st.length} bàn`;
    T(E.nodeLabel(ev), r.x + 14, nb.y - 20, { s: 15, b: 1, c: COL.orange });
    T(`độ sâu ${ev.nodeDepth} · ${cnt(ev.nodeState)}`, r.x + r.w - 14, nb.y - 19, { s: 14, c: COL.muted, a: "right" });
    const a = this.drawCard(ev.nodeState, r.x + r.w / 2, nb.cy, bw, nb.size, 1, 1);
    strokeRR(a.x - 1, a.y - 1, a.w + 2, a.h + 2, 10, css(COL.orange), 3);
    if (ev.act) {
      const cx = r.x + r.w / 2, y = nb.y + nb.size + 12;
      fillRR(cx - 74, y, 148, 30, 15, css(shade(E.acc, 0.3))); strokeRR(cx - 74, y, 148, 30, 15, css(E.acc), 2);
      T(`${ARROW[ev.act]}  ${ev.act}`, cx, y + 15, { s: 18, b: 1, c: E.acc, a: "center", v: "middle" });
    }
    const border = E.verdictColor(vb), ch = ev.child;
    T(E.childLabel(ev), r.x + 14, cb.y - 20, { s: 15, b: 1, c: border });
    if (ch) {
      T(`apply_action → ${cnt(ch.state)}`, r.x + r.w - 14, cb.y - 19, { s: 14, c: COL.muted, a: "right" });
      const b = this.drawCard(ch.state, r.x + r.w / 2, cb.cy, bw, cb.size, 1, 1);
      strokeRR(b.x - 1, b.y - 1, b.w + 2, b.h + 2, 10, css(border), 3);
      if (E.isRejected(vb)) { ctx.fillStyle = `rgba(255,98,112,${0.27 * (0.5 + 0.5 * Math.sin(p * 12))})`; ctx.fillRect(b.x, b.y, b.w, b.h); }
    } else {
      fillRR(r.x + 12, cb.y, bw, cb.size, 10, "rgb(18,24,38)");
      T("chưa sinh nút con", r.x + r.w / 2, cb.cy, { s: 14, c: COL.muted, a: "center", v: "middle" });
    }
    E.drawVerdict(r, cb.y + cb.size + 12, ev);
    if (E.envNote) wrapText(E.envNote, 13, r.w - 28).slice(0, 2).forEach((l, k) => T(l, r.x + 14, r.y + r.h - 38 + k * 16, { s: 13, c: COL.cyan }));
  },

  drawReplay(E) {
    const r = { x: 1032, y: 92, w: 356, h: 540 }, nb = this.nodeBoard, rp = this.replay;
    const k = Math.max(0, rp.k), n = rp.states.length - 1, sol = E.rec.solution;
    panel(r, "chạy lời giải", COL.gold);
    T(k === n ? "ĐÃ TỚI ĐÍCH" : `bước ${k} / ${n}`, r.x + r.w / 2, nb.y - 20, { s: 15, b: 1, c: COL.gold, a: "center" });
    if (rp.belief) {
      const b = this.drawCard(rp.states[k], r.x + r.w / 2, nb.cy, r.w - 24, nb.size, 1, 1);
      strokeRR(b.x - 1, b.y - 1, b.w + 2, b.h + 2, 10, css(k === n ? COL.green : COL.gold), 3);
    } else nb.draw(k === n ? COL.green : COL.gold);
    const cx = r.x + r.w / 2, y = nb.y + nb.size + 12;
    const act = k >= 1 ? sol[k - 1] : null, g = { "Lên": "↑", "Xuống": "↓", "Trái": "←", "Phải": "→" }[act];
    fillRR(cx - 74, y, 148, 30, 15, css(shade(COL.gold, 0.3))); strokeRR(cx - 74, y, 148, 30, 15, css(COL.gold), 2);
    T(act ? `${g}  ${act}` : "trạng thái đầu", cx, y + 15, { s: 18, b: 1, c: COL.gold, a: "center", v: "middle" });
    const by = y + 52, bw = r.w - 48;
    fillRR(r.x + 24, by, bw, 8, 4, css(COL.panelL)); fillRR(r.x + 24, by, Math.max(8, bw * k / Math.max(1, n)), 8, 4, css(COL.gold));
    T("các nước tiếp theo", r.x + 24, by + 24, { s: 13, b: 1, c: COL.muted });
    const next = sol.slice(k, k + 12).map(a => ({ "Lên": "↑", "Xuống": "↓", "Trái": "←", "Phải": "→" }[a])).join("  ");
    T(next || "—", r.x + 24, by + 46, { s: 18, b: 1, c: COL.text });
    if (rp.belief) T(`belief còn ${rp.states[k].length} bàn · một dãy hành động cho MỌI bàn`, cx, by + 82, { s: 13, c: COL.cyan, a: "center" });
    T(`${E.mode === "hill" ? "Đường leo" : E.mode === "sa" || E.mode === "beam" ? "Đường đi" : "Lời giải"} ${n} bước · bấm "Dừng" hoặc phím V để thoát`, cx, r.y + r.h - 28, { s: 12, c: COL.muted, a: "center" });
  },

  /* ---------- hộp thoại tự đặt trạng thái đầu / đích ---------- */
  editor: {
    active: false, ed: null,
    open(E) { this.active = true; E.playing = false; View.replay = null; this.ed = { init: flat(E.rec.init), goal: flat(E.goal), sel: null }; this.check(E); },
    cell(which, i) {
      const size = 3 * 70 + 2 * 6, bx = which === "init" ? MOD.x + 56 : MOD.x + MOD.w - 56 - size;
      return { x: bx + (i % 3) * 76, y: MOD.y + 96 + Math.floor(i / 3) * 76, w: 70, h: 70 };
    },
    buttons() {
      return [
        { x: MOD.x + 56, y: MOD.y + 330, w: 222, h: 36, label: "Xáo ngẫu nhiên", key: "shuffle" },
        { x: MOD.x + MOD.w - 56 - 222, y: MOD.y + 330, w: 222, h: 36, label: "Đích chuẩn 1-8", key: "std" },
        { x: MOD.x + MOD.w - 56 - 230, y: MOD.y + MOD.h - 62, w: 110, h: 42, label: "Hủy", key: "cancel" },
        { x: MOD.x + MOD.w - 56 - 112, y: MOD.y + MOD.h - 62, w: 112, h: 42, label: "Áp dụng", key: "apply", primary: true },
      ];
    },
    check(E) {
      const ed = this.ed, al = E.algos[E.algo], nm = al.name;
      if (!PY.solvable("puzzle8", grid(ed.init), grid(ed.goal))) { ed.ok = false; ed.col = COL.red; ed.msg = "Không giải được: hai bàn cờ khác tính chẵn lẻ. Hãy đổi chỗ thêm một cặp ô."; return; }
      const st = E.quick(grid(ed.init), grid(ed.goal));
      const big = E.isIDS ? `cần lời giải sâu hơn ${al.maxDepth} bước hoặc phải sinh hơn ${al.limit} nút`
        : E.isDLS ? `cần giới hạn quá ${al.maxDepth} hoặc phải sinh hơn ${al.limit} nút` : `phải mở hơn ${al.limit} nút`;
      if (!st) { ed.ok = false; ed.col = COL.orange; ed.msg = `Giải được nhưng quá lớn: ${nm} ${big}, khó theo dõi. Hãy đặt gần đích hơn.`; }
      else if (E.mode) { ed.ok = true; ed.col = st[3] ? COL.green : COL.orange; ed.msg = st[2]; }
      else if (st[0] === 0) { ed.ok = true; ed.col = COL.green; ed.msg = "Trạng thái đầu đã bằng đích: 0 bước."; }
      else if (E.isIDS) { ed.ok = true; ed.col = COL.green; ed.msg = `IDS tìm được lời giải ${st[0]} bước ở vòng depth = ${st[2]}, sinh ${st[1]} nút qua mọi vòng.`; }
      else if (E.isDLS) { ed.ok = true; ed.col = COL.green; ed.msg = `DLS tìm được lời giải ${st[0]} bước với giới hạn limit = ${st[2]}, sinh ${st[1]} nút.`; }
      else { ed.ok = true; ed.col = COL.green; ed.msg = `${nm} tìm được lời giải ${st[0]} bước, mở ${st[1]} nút.`; }
    },
    press(key, E) {
      const ed = this.ed;
      if (key === "cancel") this.active = false;
      else if (key === "apply") { if (ed.ok) { this.active = false; E.preset = -1; E.load(grid(ed.init), grid(ed.goal)); } }
      else if (key === "std") { ed.goal = flat(View.goal); ed.sel = null; this.check(E); }
      else if (key === "shuffle") { ed.init = flat(PY.random("puzzle8", E.algo, grid(ed.goal))[0]); ed.sel = null; this.check(E); }
    },
    click(m, E) {
      for (const b of this.buttons()) if (inRect(m, b)) { this.press(b.key, E); return; }
      const ed = this.ed;
      for (const which of ["init", "goal"]) {
        for (let i = 0; i < 9; i++) if (inRect(m, this.cell(which, i))) {
          const sel = ed.sel;
          if (!sel || sel[0] !== which) ed.sel = [which, i];
          else if (sel[1] === i) ed.sel = null;
          else { const a = ed[which];[a[sel[1]], a[i]] = [a[i], a[sel[1]]]; ed.sel = null; this.check(E); }
          return;
        }
      }
      if (!inRect(m, MOD)) ed.sel = null;
    },
    key(e, E) {
      if (e.key === "Escape") this.active = false;
      else if (e.key === "Enter" && this.ed.ok) this.press("apply", E);
    },
    draw(E) {
      ctx.fillStyle = "rgba(4,6,12,0.76)"; ctx.fillRect(0, 0, W, H);
      const ed = this.ed;
      fillRR(MOD.x, MOD.y, MOD.w, MOD.h, 18, "rgb(22,29,46)"); strokeRR(MOD.x, MOD.y, MOD.w, MOD.h, 18, css(E.acc), 2);
      T("Tự đặt trạng thái", MOD.x + 28, MOD.y + 18, { s: 22, b: 1 });
      T("Bấm một ô rồi bấm ô thứ hai (cùng bàn cờ) để đổi chỗ hai ô.", MOD.x + 28, MOD.y + 46, { s: 13, c: COL.muted });
      for (const [which, title, col] of [["init", "Trạng thái đầu", COL.orange], ["goal", "Trạng thái đích", COL.green]]) {
        const c0 = this.cell(which, 0);
        T(title, c0.x, c0.y - 30, { s: 16, b: 1, c: col });
        fillRR(c0.x - 8, c0.y - 8, 238, 238, 12, "rgb(14,18,30)");
        ed[which].forEach((v, i) => {
          const r = this.cell(which, i);
          if (v) { fillRR(r.x, r.y, r.w, r.h, 10, css(TILE[v])); T(String(v), r.x + 35, r.y + 35, { s: 30, b: 1, c: [26, 26, 40], a: "center", v: "middle" }); }
          else { fillRR(r.x, r.y, r.w, r.h, 10, "rgb(30,38,58)"); T("trống", r.x + 35, r.y + 35, { s: 13, c: COL.muted, a: "center", v: "middle" }); }
          if (ed.sel && ed.sel[0] === which && ed.sel[1] === i) strokeRR(r.x - 2, r.y - 2, r.w + 4, r.h + 4, 12, css(COL.cyan), 4);
        });
      }
      T("→", MOD.x + MOD.w / 2, MOD.y + 207, { s: 40, b: 1, c: COL.muted, a: "center", v: "middle" });
      fillRR(MOD.x + 56, MOD.y + 386, MOD.w - 112, 40, 10, css(shade(ed.col, 0.22))); strokeRR(MOD.x + 56, MOD.y + 386, MOD.w - 112, 40, 10, css(ed.col), 2);
      wrapText(ed.msg, 15, MOD.w - 136).slice(0, 2).forEach((l, k) => T(l, MOD.x + 68, MOD.y + 390 + k * 17, { s: 15, c: ed.col }));
      for (const b of this.buttons()) {
        const on = b.primary && ed.ok, hot = inRect(mouse, b);
        fillRR(b.x, b.y, b.w, b.h, 10, on ? css(E.acc) : hot ? "rgb(52,64,92)" : css(COL.panelL));
        T(b.label, b.x + b.w / 2, b.y + b.h / 2, { s: 16, b: 1, c: on ? [10, 22, 30] : COL.text, a: "center", v: "middle" });
      }
    },
  },
};

E.start(View);
