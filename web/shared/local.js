"use strict";

/* ============================================================================
   Phần vẽ riêng cho Hill Climbing, Simulated Annealing và RBFS (E.mode = "hill" / "sa" / "rbfs").
   Nạp sau engine.js, trước view.js. Tệp này CHỈ VẼ; việc ghi lại từng dòng nằm ở
   tracing/local_tracer.py và tracing/rbfs_tracer.py.

   Các khung dùng lại chỗ của khung frontier / explored ở thuật toán khác:
     Hill   bảng = các hàng xóm sinh ra ở từng bước leo · khung trên = SUCCESSORS · khung dưới = PATH (đường leo)
     SA     bảng = biểu đồ VALUE / nhiệt độ T theo t   · khung trên = NHIỆT ĐỘ    · khung dưới = TRAIL
     RBFS   bảng = node theo độ sâu (số ở góc = f)     · khung trên = CALL STACK  · khung dưới = SUCCESSORS
   ============================================================================ */

const fmtv = v => (v === null || v === undefined ? "–" : String(v));     // vô cùng đã là chuỗi "∞" từ Python
const signed = v => (v > 0 ? `+${v}` : String(v));
const OUT_COL = { better: COL.green, prob: COL.gold, reject: COL.red };
const OUT_TXT = { better: "nhận (tốt hơn)", prob: "nhận (theo xác suất)", reject: "từ chối" };
const LOCAL_VERDICT = {
  ok: ["Trạng thái mới → giữ", COL.green], dup: ["Không đổi trạng thái → bỏ", COL.red],
  added: ["Thêm vào successors", COL.green], better: ["Tốt hơn best → cập nhật", COL.green],
  worse: ["Không hơn best → bỏ qua", COL.muted], climb: ["Leo lên neighbor", COL.green],
  peak: ["Không leo được → DỪNG", COL.red], goal: ["ĐÍCH!", COL.gold],
  acc_better: ["Nhận: tốt hơn", COL.green], acc_prob: ["Nhận theo xác suất", COL.gold],
  reject: ["Từ chối, giữ current", COL.red], cold: ["T = 0 → dừng", COL.muted],
  call: ["Gọi đệ quy xuống best", COL.cyan], over: ["best.f > f_limit → quay lui", COL.red],
  backed: ["Nhánh thất bại → cập nhật f", COL.orange], found: ["Có lời giải → trả lên", COL.gold],
};
const LOCAL_REJECTED = new Set(["dup", "peak", "reject", "over"]);
const DIM = [70, 82, 112];

Object.assign(E, {
  /* f của một nút RBFS ở sự kiện i (f thay đổi khi một nhánh thất bại). */
  fOf(n, i) { let v = null; for (const [at, f] of n.fh) { if (at > i) break; v = f; } return v; },
  localBadge(n) { return this.mode === "rbfs" ? this.fOf(n, this.evI) : this.mode === "andor" ? n.action : n.value; },
  localNodeTag(ev) {
    if (this.mode === "rbfs") return [`f = ${fmtv(ev.nodeF)} · f_limit = ${fmtv(ev.fLimit)}`, COL.gold];
    if (this.mode === "andor") return [`độ sâu ${ev.nodeDepth}`, COL.gold];
    return [`VALUE = ${fmtv(ev.nodeVal)}`, COL.gold];
  },
  localChildTag(ev) {
    if (!ev.child) return null;
    if (this.mode === "rbfs") return ev.childEid === null ? null : `f = ${fmtv(this.fOf(this.rec.nodes[ev.childEid], this.evI))}`;
    if (this.mode === "andor") { const n = ev.childEid === null ? null : this.rec.nodes[ev.childEid]; return n ? `kết quả ${n.k + 1}/${n.n}` : null; }
    return `VALUE = ${ev.childVal}`;
  },
  localChips(ev) {
    const acc = this.acc;
    if (this.mode === "hill") return [["Bước leo", ev.step, acc], ["VALUE current", ev.nodeVal, COL.gold], ["Nút sinh ra", ev.tn, COL.cyan]];
    if (this.mode === "sa") {
      const [b, pr, rj] = ev.counts, T = ev.T === null ? "–" : ev.T === 0 ? "0" : ev.T.toFixed(3);
      return [["t", ev.t, acc], ["T", T, COL.orange], ["VALUE", ev.nodeVal, COL.gold], ["Nhận / từ chối", `${b + pr} / ${rj}`, COL.cyan]];
    }
    if (this.mode === "andor") return [["OR_SEARCH", ev.ors, acc], ["path", ev.frontier.length, COL.orange], ["Độ sâu", ev.nodeDepth, COL.gold],
      ["Nút sinh ra", ev.tn, COL.cyan]];
    if (this.mode === "beam") return [["Vòng", ev.round, acc], ["k", this.rec.k || 3, COL.orange], ["VALUE tốt nhất", fmtv(ev.bestVal), COL.gold],
      ["Nút sinh ra", ev.tn, COL.cyan]];
    return [["Lời gọi", ev.frontier.length, acc], ["f_limit", fmtv(ev.fLimit), COL.orange], ["f node", fmtv(ev.nodeF), COL.gold],
      ["Nút sinh ra", ev.tn, COL.cyan]];
  },
  rowLabel(d) {
    if (this.mode === "hill") return d === 0 ? "Trạng thái đầu" : `Bước ${d}: hàng xóm`;
    if (this.mode === "beam") return Number.isInteger(d) ? `Vòng ${d}: k trạng thái` : `Vòng ${d - 0.5}: successors`;
    return `Độ sâu ${d}`;
  },
  /* Trạng thái đi qua khi bấm nút chạy lại: đường leo (Hill), trail (SA), lời giải (RBFS và thuật toán khác). */
  replayPath() {
    if (this.mode === "sa") return this.rec.nodes.map((_, i) => i);
    return this.events[this.events.length - 1].path;
  },

  /* Vai trò của một nút trong bảng (màu viền) ở sự kiện hiện tại. */
  nodeStatus(e, ev) {
    if (this.isBelief) return this.beliefStatus(e, ev);
    const s = this.sets;
    if (this.mode === "hill") {
      if (e === ev.nodeEid) return "current";
      if (s.path.has(e)) return "path";
      if (e === ev.best) return "best";
      if (s.fr.has(e)) return "cand";
      return "done";
    }
    if (s.path.has(e)) return "path";
    if (e === ev.nodeEid) return "current";
    if (s.fr.has(e)) return "stack";
    if (e === ev.best) return "best";
    if (s.ex.has(e)) return "cand";
    const n = this.rec.nodes[e];
    if (n.parent !== null && s.fr.has(n.parent)) return "other";       // con của một lời gọi còn trên ngăn xếp
    if (n.ret === "fail" && n.retAt !== null && n.retAt <= this.evI) return "dead";
    return "done";
  },
  localCellStyle(e, ev, pulse) {
    const st = this.nodeStatus(e, ev);
    return {
      path: [COL.gold, 3, 1], current: [mixc(COL.orange, [255, 240, 200], pulse * 0.6), 3, 1], stack: [COL.blue, 2, 1],
      best: [COL.green, 3, 1], cand: [COL.cyan, 2, 1], dead: [COL.red, 2, 0.5], done: [DIM, 1, 0.5], other: [DIM, 1, 1],
    }[st];
  },
  /* Vẽ dưới các thẻ của bảng: Hill nối current với các hàng xóm + đường leo; RBFS nối các nút trên ngăn xếp. */
  drawTableUnder(ev, oy) {
    if (this.isBelief) { this.beliefTableUnder(ev, oy); return; }
    const TAB = this.view.layout.tab, cw = this.view.layout.cell.w, ch = this.view.layout.cell.h;
    const at = e => [TAB.x + this.animTab.get(e)[0] + cw / 2, oy + this.animTab.get(e)[1] + ch / 2];
    const poly = (ids, col, lw) => {
      const pts = ids.filter(e => this.animTab.has(e)).map(at);
      if (pts.length < 2) return;
      ctx.beginPath(); pts.forEach((q, i) => (i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])));
      ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.stroke();
    };
    if (this.mode === "hill") {
      const ne = ev.nodeEid;
      if (ne !== null && this.animTab.has(ne)) for (const e of ev.frontier) if (this.animTab.has(e)) { const a = at(ne), b = at(e); line(a[0], a[1], b[0], b[1], css(shade(COL.cyan, 0.45)), 1); }
      poly(ev.path, css(shade(COL.gold, 0.8)), 3);
    } else poly(ev.frontier, css(shade(COL.orange, 0.7)), 2);
  },

  /* ---------------- khung, huy hiệu, thẻ trượt ---------------- */
  badge(r, value, al = 1, col = null, bottom = false) {
    if (value === null || value === undefined) return;
    const t = String(value), w = Math.max(17, tw(t, 11, 1) + 9), x = bottom ? r.x - 5 : r.x + r.w - w + 5, y = bottom ? r.y + r.h - 8 : r.y - 7;
    ctx.save(); ctx.globalAlpha = al;
    fillRR(x, y, w, 15, 7, css(col || this.acc));
    T(t, x + w / 2, y + 7.5, { s: 11, b: 1, c: [16, 14, 30], a: "center", v: "middle" });
    ctx.restore();
  },
  strip(y, h, title, titleCol, sub, count, accent = false) {
    const rect = { x: 12, y, w: W - 24, h }, big = h >= 90;
    panel(rect);
    if (accent) strokeRR(rect.x, rect.y, rect.w, rect.h, 14, css(shade(this.acc, 0.6)), 2);
    T(title, 26, y + (big ? 18 : 10), { s: 15, b: 1, c: titleCol });
    T(sub, 26, y + (big ? 40 : 31), { s: 13, c: COL.muted });
    T(count, 26, y + (big ? 62 : 49), { s: 13, c: COL.muted });
  },
  infoBox(x, y, w, h, title, lines) {
    fillRR(x, y, w, h, 10, "rgb(14,20,34)"); strokeRR(x, y, w, h, 10, css(shade(this.acc, 0.5)), 1);
    T(title, x + 12, y + 7, { s: 12, b: 1, c: this.acc });
    let yy = y + 26;
    for (const [label, size, col] of lines) { T(label, x + 12, yy, { s: size, b: size >= 18 ? 1 : 0, c: col }); yy += size + 5; }
  },
  beltCards(anim, w, h, styleOf, badgeOf, badge2Of = null) {
    const nodes = this.rec.nodes;
    for (const [e, a] of [...anim].sort((u, v) => !!u[1][4] - !!v[1][4])) {
      const r = this.view.drawCard(nodes[e].state, a[0], a[1], w, h, a[2], a[3]);
      if (a[4]) continue;
      const [col, bw] = styleOf(e);
      strokeRR(r.x - 1, r.y - 1, r.w + 2, r.h + 2, 8, css(col), bw);
      this.badge(r, badgeOf(e), a[3]);
      if (badge2Of) { const b = badge2Of(e); if (b) this.badge(r, b[0], a[3], b[1], true); }
    }
  },
  /* Khung trên (chỗ của FRONTIER): băng thẻ bên trái, hộp thông tin bên phải. */
  topBelt() {
    const L = this.view.layout, bx = L.qx - 8, bw = this.qmax() * L.qp + 2;
    return { bx, bw, by: L.qy + 28, ix: this.limitX() - 8 };
  },

  drawLocal(ev, p) {
    if (this.isBelief) this.drawBelief(ev);
    else if (this.mode === "hill") { this.drawSuccHill(ev); this.drawPathStrip(ev); }
    else if (this.mode === "sa") { this.drawTemperature(ev); this.drawTrail(ev); }
    else { this.drawRbfsStack(ev); this.drawSuccRbfs(ev); }
  },

  drawSuccHill(ev) {
    const L = this.view.layout, qy = L.qy, nodes = this.rec.nodes, { bx, bw, by, ix } = this.topBelt();
    this.strip(qy, 100, "SUCCESSORS", this.acc, "của current", `${ev.frontier.length} trạng thái`, true);
    fillRR(bx, by, bw, 64, 10, "rgb(14,20,34)");
    T("viền xanh lá = best (VALUE lớn nhất)", bx + 4, qy + 8, { s: 12, b: 1, c: COL.green });
    T("viền xanh nhạt = đang xét", bx + bw - 4, qy + 8, { s: 12, c: COL.muted, a: "right" });
    ctx.save(); ctx.beginPath(); ctx.rect(bx + 2, by - 8, bw - 4, 76); ctx.clip();
    this.beltCards(this.animQ, L.qcard.w, L.qcard.h, e => (e === ev.best ? [COL.green, 3] : e === ev.childEid ? [COL.cyan, 3] : [COL.blue, 2]), e => nodes[e].value);
    ctx.restore();
    if (!ev.frontier.length) T("chưa sinh hàng xóm", L.qx, qy + 60, { s: 13, c: COL.muted, v: "middle" });
    const bv = ev.best === null || ev.best === undefined ? "–" : nodes[ev.best].value;
    this.infoBox(ix, qy + 10, W - 12 - ix - 14, 80, "SO SÁNH", [[`best: VALUE = ${bv}`, 15, COL.green], [`current: VALUE = ${ev.nodeVal}`, 15, COL.orange]]);
  },

  drawPathStrip(ev) {
    const L = this.view.layout, ey = L.ey, nodes = this.rec.nodes, path = ev.explored;
    this.strip(ey, 72, "PATH", COL.gold, "đường leo", `${path.length} trạng thái`);
    ctx.save(); ctx.beginPath(); ctx.rect(L.qx - 8, ey + 4, W - L.qx - 12, 64); ctx.clip();
    const keys = [...this.animE.keys()].sort((a, b) => this.animE.get(a)[0] - this.animE.get(b)[0]);
    for (let k = 1; k < keys.length; k++) {
      const a = this.animE.get(keys[k - 1]), b = this.animE.get(keys[k]);
      line(a[0] + L.ecard.w / 2, a[1], b[0] - L.ecard.w / 2, a[1], css(shade(COL.gold, 0.6)), 2);
    }
    const last = path[path.length - 1];
    this.beltCards(this.animE, L.ecard.w, L.ecard.h, e => (e === last ? [COL.orange, 3] : [COL.gold, 2]), e => nodes[e].value);
    ctx.restore();
  },

  drawRbfsStack(ev) {
    const L = this.view.layout, qy = L.qy, st = ev.frontier, { bx, bw, by, ix } = this.topBelt();
    const hidden = Math.max(0, st.length - this.qmax()), nodes = this.rec.nodes, top = st.length ? st[st.length - 1] : null;
    this.strip(qy, 100, "CALL STACK", this.acc, "lời gọi đệ quy", `${st.length} lời gọi`, true);
    fillRR(bx, by, bw, 64, 10, "rgb(14,20,34)");
    T("ĐÁY: nút gốc" + (hidden ? `  (+${hidden} ẩn)` : "") + "  ·  góc trên = f, góc dưới = f_limit", bx + 4, qy + 8, { s: 12, b: 1, c: COL.muted });
    T("ĐỈNH: lời gọi đang chạy", bx + bw - 4, qy + 8, { s: 12, b: 1, c: COL.green, a: "right" });
    const limits = new Map(st.map((e, i) => [e, ev.limits[i]]));
    ctx.save(); ctx.beginPath(); ctx.rect(bx + 2, by - 8, bw - 4, 80); ctx.clip();
    this.beltCards(this.animQ, L.qcard.w, L.qcard.h, e => (e === top ? [COL.orange, 3] : [COL.blue, 2]),
      e => this.fOf(nodes[e], this.evI), e => (limits.has(e) ? [limits.get(e), COL.orange] : null));
    ctx.restore();
    if (top !== null && this.animQ.has(top)) {
      const x = this.animQ.get(top)[0];
      ctx.beginPath(); ctx.moveTo(x - 7, qy + 22); ctx.lineTo(x + 7, qy + 22); ctx.lineTo(x, qy + 30); ctx.fillStyle = css(COL.orange); ctx.fill();
    }
    if (!st.length) T(ev.kind === "done" ? "trống: RBFS đã trả về kết quả" : "trống: chưa gọi RBFS_RECURSIVE", bx + bw / 2, by + 32, { s: 14, c: COL.muted, a: "center", v: "middle" });
    this.infoBox(ix, qy + 10, W - 12 - ix - 14, 80, "GIỚI HẠN f", [[`f_limit = ${fmtv(ev.fLimit)}`, 18, COL.text], [`alternative = ${fmtv(ev.alt)}`, 13, COL.muted]]);
  },

  drawSuccRbfs(ev) {
    const L = this.view.layout, ey = L.ey, nodes = this.rec.nodes;
    this.strip(ey, 72, "SUCCESSORS", COL.cyan, "con của node", `${ev.explored.length} nút`);
    ctx.save(); ctx.beginPath(); ctx.rect(L.qx - 8, ey + 4, W - L.qx - 12, 64); ctx.clip();
    this.beltCards(this.animE, L.ecard.w, L.ecard.h, e => (e === ev.best ? [COL.green, 3] : e === ev.childEid ? [COL.cyan, 3] : [COL.blue, 2]),
      e => this.fOf(nodes[e], this.evI));
    ctx.restore();
    if (!ev.explored.length) T("chưa mở rộng node", L.qx, ey + 36, { s: 13, c: COL.muted, v: "middle" });
  },

  drawTrail(ev) {
    const L = this.view.layout, ey = L.ey, nodes = this.rec.nodes, n = ev.tn;
    this.strip(ey, 72, "TRAIL", COL.gold, "current đã qua", `${n - 1} lần đổi`);
    ctx.save(); ctx.beginPath(); ctx.rect(L.qx - 8, ey + 4, W - L.qx - 12, 64); ctx.clip();
    this.beltCards(this.animE, L.ecard.w, L.ecard.h, e => (e === n - 1 ? [COL.orange, 3] : [COL.gold, 1]), e => nodes[e].value);
    ctx.restore();
  },

  gauge(x, y, w, frac, col, marks = []) {
    fillRR(x, y, w, 16, 8, "rgb(14,20,34)"); strokeRR(x, y, w, 16, 8, css(COL.panelL), 1);
    if (frac > 0) fillRR(x, y, Math.max(10, w * Math.min(1, frac)), 16, 8, css(col));
    for (const [v, mc, label] of marks) {
      const mx = x + w * Math.min(1, Math.max(0, v));
      line(mx, y - 6, mx, y + 22, css(mc), 3);
      if (label) {                        // nhãn luôn nằm trong bề ngang thanh đo
        const half = tw(label, 12, true) / 2;
        T(label, Math.min(x + w - half, Math.max(x + half, mx)), y + 24, { s: 12, b: 1, c: mc, a: "center" });
      }
    }
  },

  drawTemperature(ev) {
    const L = this.view.layout, qy = L.qy, [b, pr, rj] = ev.counts, T0 = ev.T;
    this.strip(qy, 100, "NHIỆT ĐỘ", this.acc, "T = schedule(t)", `lần lặp t = ${ev.t}`, true);
    const ibw = 250, ibx = W - 12 - 14 - ibw, x0 = L.qx, w = Math.floor((ibx - 30 - 50 - x0) / 2);
    T("T = 0.98^t  (dừng khi T < 0.02)", x0, qy + 10, { s: 13, b: 1, c: COL.orange });
    T(T0 === null ? "–" : T0 === 0 ? "0" : T0.toFixed(3), x0 + w, qy + 6, { s: 20, b: 1, a: "right" });
    this.gauge(x0, qy + 42, w, T0 || 0, COL.orange, [[0.02, COL.red, "0.02"]]);
    const x1 = x0 + w + 50;
    T("xác suất nhận bước xấu  p = e^(delta/T)", x1, qy + 10, { s: 13, b: 1, c: COL.gold });
    if (ev.p !== null) {
      T(ev.p.toFixed(3), x1 + w, qy + 6, { s: 20, b: 1, a: "right" });
      const ok = ev.r < ev.p;
      this.gauge(x1, qy + 42, w, ev.p, COL.gold, [[ev.r, ok ? COL.green : COL.red, `random() = ${ev.r.toFixed(3)}`]]);
    } else {
      this.gauge(x1, qy + 42, w, 0, COL.gold);
      const d = ev.delta;
      T(d !== null && d > 0 ? "delta > 0 → nhận luôn, không cần xác suất" : "chưa tính", x1, qy + 66, { s: 12, c: COL.muted });
    }
    this.infoBox(ibx, qy + 10, ibw, 80, "ĐÃ QUYẾT ĐỊNH", [[`nhận vì tốt hơn: ${b}`, 13, COL.green], [`nhận theo xác suất: ${pr}`, 13, COL.gold], [`từ chối: ${rj}`, 13, COL.red]]);
  },

  /* Biểu đồ SA thay cho bảng node: đường VALUE của current, nền cam = T, chấm đỏ = đề xuất bị từ chối,
     chấm vàng = nhận theo xác suất; bên cạnh (hoặc bên dưới) là history, dòng mới nhất ở dưới. */
  drawChart(ev) {
    const tab = this.view.layout.tab, rec = this.rec, al = this.algos[this.algo];
    panel(tab, al.table, COL.gold);
    const wide = tab.w > tab.h * 2;
    let area, log;
    if (wide) {
      area = { x: tab.x + 46, y: tab.y + 56, w: Math.floor(tab.w * 0.58) - 60, h: tab.h - 88 };
      log = { x: area.x + area.w + 24, y: tab.y + 36 }; log.w = tab.x + tab.w - log.x - 12; log.h = tab.h - 46;
    } else {
      area = { x: tab.x + 46, y: tab.y + 44, w: tab.w - 64, h: Math.floor(tab.h * 0.52) };
      log = { x: tab.x + 12, y: area.y + area.h + 34, w: tab.w - 24 }; log.h = tab.y + tab.h - log.y - 10;
    }
    const total = Math.max(1, rec.series.length), vmin = rec.vmin, vmax = rec.vmax, span = Math.max(1, vmax - vmin), bot = area.y + area.h;
    const X = t => area.x + area.w * (t - 1) / Math.max(1, total - 1), Y = v => bot - area.h * (v - vmin) / span;
    fillRR(area.x - 4, area.y - 4, area.w + 8, area.h + 8, 8, "rgb(14,20,34)");
    for (let v = vmin; v <= vmax; v += span <= 8 ? 1 : 2) {
      line(area.x, Y(v), area.x + area.w, Y(v), "rgb(30,38,58)");
      T(String(v), area.x - 8, Y(v), { s: 11, c: COL.muted, a: "right", v: "middle" });
    }
    T("VALUE", area.x - 40, area.y - 18, { s: 11, b: 1, c: COL.gold });
    T("t →", area.x + area.w, bot + 6, { s: 11, b: 1, c: COL.muted, a: "right" });
    const rows = rec.series.slice(0, ev.nh);
    const trace = (pts, col, lw) => { ctx.beginPath(); pts.forEach((q, i) => (i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]))); ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.stroke(); };
    if (rec.series.length) {
      const pts = rec.series.map(r => [X(r[0]), bot - area.h * r[1]]);
      ctx.beginPath(); ctx.moveTo(area.x, bot); pts.forEach(q => ctx.lineTo(q[0], q[1])); ctx.lineTo(pts[pts.length - 1][0], bot); ctx.closePath();
      ctx.fillStyle = css(COL.orange, 0.11); ctx.fill();
      if (rows.length > 1) trace(pts.slice(0, rows.length), css(shade(COL.orange, 0.8)), 1);
    }
    for (const r of rows) if (r[5] === "reject") circle(X(r[0]), Y(r[3]), 2, css(shade(COL.red, 0.75)));
    const vline = [[area.x, Y(rec.nodes[0].value)], ...rows.map(r => [X(r[0]), Y(r[4])])];
    if (vline.length > 1) trace(vline, css(COL.gold), 2);
    for (const r of rows) if (r[5] === "prob") circle(X(r[0]), Y(r[4]), 3, css(COL.gold));
    if (ev.t) {
      const cx = X(Math.min(ev.t, total));
      line(cx, area.y - 4, cx, bot + 4, css(this.acc), 2);
      circle(cx, Y(ev.nodeVal), 5, css(this.acc));
    }
    let lx = area.x; const ly = bot + (wide ? 8 : 10);
    for (const [label, col] of [["VALUE current", COL.gold], ["nhận theo xác suất", COL.gold], ["đề xuất bị từ chối", COL.red], ["T", COL.orange]]) {
      if (wide && lx > area.x + area.w - 80) break;
      circle(lx + 5, ly + 8, 4, css(col)); T(label, lx + 14, ly + 1, { s: 11, c: COL.muted });
      lx += tw(label, 11) + 30;
    }
    T("history (mới nhất ở dưới)", log.x, log.y, { s: 12, b: 1, c: COL.muted });
    const rh = 17, nrows = Math.max(1, Math.floor((log.h - 22) / rh)), shown = rows.slice(-nrows);
    shown.forEach((r, k) => {
      const [t, Tk, vb, vn, , out] = r, last = k === shown.length - 1, y = log.y + 22 + k * rh;
      T(`t=${String(t).padEnd(3)} T=${Tk.toFixed(3)} Δ=${signed(vn - vb).padStart(2)}`, log.x, y, { s: 12, f: "m", c: last ? COL.text : [170, 180, 200] });
      T(OUT_TXT[out], log.x + log.w, y, { s: 12, b: 1, c: last ? OUT_COL[out] : shade(OUT_COL[out], 0.75), a: "right" });
    });
  },
});
