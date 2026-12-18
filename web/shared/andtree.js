"use strict";

/* ============================================================================
   AND-OR Search: cây OR / AND như vẽ trên bảng (E.mode = "andor", E.showTree).
   Nạp sau belief.js. Tệp này CHỈ VẼ; cây do andor_tree trong tracing/belief_tracer.py dựng sẵn (E.rec.atree).

     trạng thái ── OR ──hành động──> AND ──> mọi kết quả của hành động (mỗi kết quả lại là một trạng thái)
     OR  = chỉ cần MỘT hành động có kế hoạch          AND = MỌI kết quả đều phải có kế hoạch
     lá: goal (GOAL_TEST đúng) · loop (trạng thái đã có trên đường từ gốc tới nó)

   Cây vẽ ĐẦY ĐỦ như trên bảng: một kết quả loop không chặn các kết quả khác của nút AND.
   Vết chạy của AND_OR_SEARCH (notebook) tô lên trên: viền cam = OR_SEARCH đang chạy / trên path, xanh lơ = kết quả
   đang xét, xanh lá = có kế hoạch, đỏ = failure; nút thuật toán không xét tới giữ màu xám.
   Giới hạn độ sâu (nút − / + hoặc phím [ ]) chỉ vẽ các trạng thái có độ sâu ≤ giới hạn; nút bị cắt ghi "+n".
   Kéo chuột để di chuyển, lăn chuột để phóng to / thu nhỏ, phím C bật / tắt cây.
   ============================================================================ */

const TREE = { top: 12, minScale: 0.6, orR: 14, andRx: 24, andRy: 13, orDy: 26, andDy: 74, gap: 14 };
const TREE_GREY = [96, 110, 142];

Object.assign(E, {
  /* Khung cây: che khung cảnh và bảng node, chừa khung code bên trái. */
  treeArea() { const L = this.view.layout; return { x: L.tab.x, y: L.code.y, w: W - 12 - L.tab.x, h: L.code.h }; },
  treeView() { const r = this.treeArea(); return { x: r.x + 8, y: r.y + 42, w: r.w - 16, h: r.h - 42 - 34 }; },

  /* Dựng một lần cho mỗi lần chạy:
       nodes  các nút của cây đầy đủ {state, parent, depth, action, k, kind, size}, size = số nút con cháu
       groups nhóm con của từng nút (một nhóm = một hành động = một nút AND, bắt đầu ở kết quả có k = 0)
       eid    nút cây → nút mà thuật toán đã ghi lại (hoặc null), idx: chiều ngược lại
       visit  nút thuật toán → sự kiện đầu tiên OR_SEARCH xét nó (lên ngăn xếp) */
  treePrep() {
    const rec = this.rec;
    if (rec.tp) return rec.tp;
    const at = rec.atree, nodes = at.nodes.map(([state, parent, depth, action, k, kind]) => ({ state, parent, depth, action, k, kind, size: 0 }));
    const groups = nodes.map(() => []), eid = nodes.map(() => null), visit = rec.nodes.map(() => null);
    nodes.forEach((n, i) => {
      if (n.parent === null) return;
      const gs = groups[n.parent];
      if (!gs.length || n.k === 0) gs.push({ act: n.action, ids: [] });
      gs[gs.length - 1].ids.push(i);
    });
    for (let i = nodes.length - 1; i > 0; i--) nodes[nodes[i].parent].size += 1 + nodes[i].size;
    at.eid.forEach((t, e) => { if (t !== null) eid[t] = e; });
    this.events.forEach((ev, i) => { for (const e of ev.frontier) if (visit[e] === null) visit[e] = i; });
    return (rec.tp = { nodes, groups, eid, idx: at.eid, visit, maxD: Math.max(1, at.maxD), complete: at.complete });
  },

  /* Vị trí các nút có độ sâu ≤ lim: lá xếp lần lượt từ trái sang, nút cha nằm giữa các con. */
  treeLayout(lim) {
    const { nodes, groups } = this.treePrep(), L = this.view.layout, ch = L.cell.h, lev = ch + 122;
    const slot = Math.max(L.cell.w, 56) + TREE.gap, pos = new Map(), gpos = new Map();
    let cur = 0, maxY = 0;
    const place = i => {
      const y = TREE.top + nodes[i].depth * lev + ch / 2;
      maxY = Math.max(maxY, y);
      if (nodes[i].depth >= lim || !groups[i].length) { pos.set(i, [cur + slot / 2, y]); cur += slot; return; }
      for (const g of groups[i]) {
        g.ids.forEach(place);
        gpos.set(g, [(pos.get(g.ids[0])[0] + pos.get(g.ids[g.ids.length - 1])[0]) / 2, y + ch / 2 + TREE.andDy]);
      }
      pos.set(i, [(gpos.get(groups[i][0])[0] + gpos.get(groups[i][groups[i].length - 1])[0]) / 2, y]);
    };
    place(0);
    return { pos, gpos, lim, w: Math.max(cur, slot), h: maxY + ch / 2 + 34 };
  },

  /* Lúc nạp bài: giới hạn mặc định = độ sâu lớn nhất mà cả cây vẫn vẽ vừa khung đủ to. */
  treeReset() {
    if (this.showTree === undefined) this.showTree = true;
    this.treeZoom = 1; this.treeCam = null; this.treeManual = null; this.treeDrag = null; this.tl = null;
    if (!this.rec.atree) return;
    const { maxD } = this.treePrep(), V = this.treeView();
    let d = maxD;
    for (; d > 1; d--) { const t = this.treeLayout(d); if (Math.min(V.w / t.w, V.h / t.h) >= 0.75) break; }
    this.treeDepth = d;
  },

  changeTreeDepth(d) {
    if (!this.rec.atree) return;
    const { maxD, complete } = this.treePrep(), v = Math.max(1, Math.min(maxD, this.treeDepth + d));
    if (v === this.treeDepth) {
      this.toast = [v === 1 ? "Giới hạn nhỏ nhất là độ sâu 1." : complete ? `Cây chỉ sâu tới ${maxD}: đang hiện hết.`
        : `Trên giao diện chỉ dựng cây tới độ sâu ${maxD} (sâu hơn thì quá nhiều nút).`, 3]; return;
    }
    this.treeDepth = v; this.treeZoom = 1; this.treeManual = null;
  },

  toggleTree() {
    this.showTree = !this.showTree;
    if (this.showTree) { this.showPlan = false; this.treeManual = null; }
  },

  treeButtons() {
    if (!this.showTree) {
      const TAB = this.view.layout.tab;
      return [{ x: TAB.x + TAB.w - 100, y: TAB.y + 6, w: 90, h: 28, label: "Xem cây", key: "tree" }];
    }
    const A = this.treeArea(), xr = A.x + A.w - 10;
    return [{ x: xr - 84, y: A.y + 7, w: 84, h: 28, label: "Ẩn cây", key: "tree" },
      { x: xr - 84 - 12 - 32, y: A.y + 7, w: 32, h: 28, label: "+", key: "tree_inc" },
      { x: xr - 84 - 12 - 32 - 132 - 32, y: A.y + 7, w: 32, h: 28, label: "−", key: "tree_dec" }];
  },

  /* Vết chạy ở sự kiện đang xem, cho nút e mà thuật toán đã ghi lại:
     goal / plan / cycle / fail (OR_SEARCH đã trả về), seen (đang chạy / trên path), wait (chưa tới lượt),
     skip (không bao giờ được xét: nút AND đã hỏng ở một kết quả trước, hoặc OR đã chọn xong hành động). */
  traceStatus(e, ev, tp) {
    if (e === null || e >= ev.tn) return "none";
    const nodes = this.rec.nodes, n = nodes[e], r = this.retOf(n);
    if (r) return r;
    if (tp.visit[e] !== null && tp.visit[e] <= this.evI) return "seen";
    const p = n.parent;
    if (p === null) return "wait";
    if (this.retOf(nodes[p])) return "skip";
    for (let c = e + 1; c < ev.tn; c++) if (nodes[c].parent === p && nodes[c].k === 0) return "skip";    // đã sang hành động khác
    for (let c = e - n.k; c < e; c++) if (["cycle", "fail"].includes(this.retOf(nodes[c]))) return "skip";
    return "wait";
  },
  groupStatus(g, ev, tp) {
    const es = g.ids.map(i => tp.eid[i]).filter(e => e !== null && e < ev.tn);
    if (!es.length) return "none";
    const rs = es.map(e => this.retOf(this.rec.nodes[e]));
    if (rs.some(r => r === "cycle" || r === "fail")) return "fail";
    if (es.length === g.ids.length && rs.every(r => r === "goal" || r === "plan")) return "ok";
    return ev.explored.length && ev.explored[0] === es[0] ? "active" : "tried";
  },

  /* Nút cây đang cần nhìn: kết quả đang xét, hoặc OR_SEARCH đang chạy; bị cắt vì giới hạn thì lấy tổ tiên gần nhất còn vẽ. */
  treeFocus(ev, tp, t) {
    const pick = e => (e === null || e === undefined ? null : tp.idx[e]);
    let f = pick(ev.childEid);
    if (f === null || f === undefined) f = pick(ev.nodeEid);
    if (f === null || f === undefined) return null;
    while (f !== null && !t.pos.has(f)) f = tp.nodes[f].parent;
    return f;
  },

  updateTree(dt) {
    if (!this.rec.atree) return;
    const ev = this.ev, V = this.treeView(), tp = this.treePrep();
    if (!this.tl || this.tl.lim !== this.treeDepth) this.tl = this.treeLayout(this.treeDepth);
    const t = this.tl, fit = Math.min(1, V.w / t.w, V.h / t.h), s = Math.max(fit, TREE.minScale) * this.treeZoom;
    let tx, ty;
    if (this.treeManual && this.treeManual.at === this.evI) ({ x: tx, y: ty } = this.treeManual);
    else {
      this.treeManual = null;
      const f = this.treeFocus(ev, tp, t), [fx, fy] = f === null ? [t.w / 2, 0] : t.pos.get(f), sw = t.w * s, sh = t.h * s;
      tx = sw <= V.w ? (V.w - sw) / 2 : Math.max(V.w - sw, Math.min(0, V.w / 2 - fx * s));
      ty = sh <= V.h ? 0 : Math.max(V.h - sh, Math.min(0, V.h * 0.42 - fy * s));
    }
    const c = this.treeCam || (this.treeCam = { x: tx, y: ty, s });
    c.x = sm(c.x, tx, 8, dt); c.y = sm(c.y, ty, 8, dt); c.s = sm(c.s, s, 10, dt);
  },

  drawAndTree(ev) {
    const A = this.treeArea(), V = this.treeView(), L = this.view.layout, cw = L.cell.w, ch = L.cell.h;
    panel(A, "cây AND-OR", COL.gold);
    strokeRR(A.x, A.y, A.w, A.h, 14, css(shade(COL.gold, 0.45)), 2);
    T("OR: chọn MỘT hành động  ·  AND: MỌI kết quả phải có kế hoạch", A.x + 112, A.y + 13, { s: 13, c: COL.muted });
    fillRR(V.x, V.y, V.w, V.h, 10, "rgb(14,20,34)");
    if (!this.rec.atree || !this.tl || !this.treeCam) { this.treeFooter(ev, A, null); return; }
    const tp = this.treePrep(), t = this.tl, c = this.treeCam, nodes = tp.nodes, stack = this.sets.fr;
    const bx = A.x + A.w - 10 - 84 - 12 - 32 - 132;
    T(`độ sâu ≤ ${this.treeDepth}`, bx + 66, A.y + 15, { s: 15, b: 1, c: COL.text, a: "center", v: "middle" });
    T(`${tp.complete ? "cả cây" : "dựng tới"} ${tp.maxD}  ·  phím [ ]`, bx + 66, A.y + 31, { s: 11, c: COL.muted, a: "center", v: "middle" });
    const pulse = 0.5 + 0.5 * Math.sin(performance.now() / 220);
    const vis = (x, y, m) => {                    // còn nằm trong khung (bỏ qua phần ở xa để vẽ nhanh)
      const sx = c.x + x * c.s, sy = c.y + y * c.s, r = m * c.s;
      return sx > -r && sx < V.w + r && sy > -r && sy < V.h + r;
    };
    ctx.save(); ctx.beginPath(); ctx.rect(V.x, V.y, V.w, V.h); ctx.clip();
    ctx.translate(V.x + c.x, V.y + c.y); ctx.scale(c.s, c.s);
    const st = new Map(), eidOf = i => tp.eid[i];
    for (const i of t.pos.keys()) st.set(i, this.traceStatus(eidOf(i), ev, tp));
    const EDGE = { ok: COL.green, fail: shade(COL.red, 0.85), active: COL.cyan, tried: COL.blue, none: TREE_GREY };
    // ----- cạnh: trạng thái → OR → (hành động) → AND → mọi kết quả -----
    for (const [i, [x, y]] of t.pos) {
      if (nodes[i].depth >= t.lim || !tp.groups[i].length) continue;
      const gs = tp.groups[i], oy = y + ch / 2 + TREE.orDy, e = eidOf(i), r = st.get(i);
      const orCol = r === "plan" ? COL.green : r === "fail" ? COL.red : e !== null && stack.has(e) ? COL.orange : TREE_GREY;
      const last = gs.reduce((m, g, k) => (this.groupStatus(g, ev, tp) !== "none" ? k : m), -1);
      for (const [k, g] of gs.entries()) {
        const [gx, gy] = t.gpos.get(g);
        const gst = this.groupStatus(g, ev, tp), chosen = r === "plan" && k === last;
        const col = chosen ? COL.green : EDGE[gst], lw = chosen || gst === "active" ? 3 : 2;
        line(x, oy + TREE.orR, gx, gy - TREE.andRy, css(col), lw);
        const mx = x + (gx - x) * 0.55, my = oy + TREE.orR + (gy - TREE.andRy - oy - TREE.orR) * 0.55, lab = String(g.act), lw2 = tw(lab, 13, true) + 12;
        fillRR(mx - lw2 / 2, my - 10, lw2, 20, 10, "rgb(14,20,34)"); strokeRR(mx - lw2 / 2, my - 10, lw2, 20, 10, css(col), 1);
        T(lab, mx, my + 0.5, { s: 13, b: 1, c: chosen ? COL.green : gst === "none" ? COL.muted : mixc(col, COL.text, 0.4), a: "center", v: "middle" });
        for (const j of g.ids) {
          const [kx, ky] = t.pos.get(j), sj = st.get(j), quiet = sj === "none" || sj === "skip" || sj === "wait";
          line(gx, gy + TREE.andRy, kx, ky - ch / 2 - 2, css(chosen ? COL.green : quiet ? shade(TREE_GREY, 0.8) : col), chosen ? 3 : 1.5);
        }
        ctx.beginPath(); ctx.ellipse(gx, gy, TREE.andRx, TREE.andRy, 0, 0, Math.PI * 2);
        ctx.fillStyle = css(shade(col, 0.22)); ctx.fill(); ctx.strokeStyle = css(col); ctx.lineWidth = 2; ctx.stroke();
        T("AND", gx, gy + 0.5, { s: 11, b: 1, c: col, a: "center", v: "middle" });
      }
      line(x, y + ch / 2, x, oy - TREE.orR, css(orCol), 2);
      circle(x, oy, TREE.orR + 1, css(orCol)); circle(x, oy, TREE.orR - 1, css(shade(orCol, 0.22)));
      T("OR", x, oy + 0.5, { s: 11, b: 1, c: orCol, a: "center", v: "middle" });
      if (r === "fail") T("failure", x + TREE.orR + 6, oy, { s: 12, b: 1, c: COL.red, v: "middle" });
    }
    // ----- các trạng thái -----
    for (const [i, [x, y]] of t.pos) {
      if (!vis(x, y, 80)) continue;
      const n = nodes[i], s = st.get(i), e = eidOf(i), quiet = s === "none" || s === "wait" || s === "skip";
      const card = this.view.drawCard(n.state, x, y, cw, ch, 1, s === "skip" ? 0.4 : quiet ? 0.75 : 1);
      let col = { goal: COL.gold, plan: COL.green, cycle: COL.red, fail: COL.red, seen: COL.blue }[s] || TREE_GREY, bw = quiet ? 1 : 2;
      if (e !== null && stack.has(e)) { col = COL.orange; bw = 2; }
      if (e !== null && e === ev.childEid) { col = COL.cyan; bw = 3; }
      if (e !== null && e === ev.nodeEid) {
        col = mixc(COL.orange, [255, 240, 200], pulse * 0.6); bw = 3;
        strokeRR(card.x - 5, card.y - 5, card.w + 10, card.h + 10, 10, css(shade(COL.orange, 0.45)), 2);
      }
      strokeRR(card.x - 1, card.y - 1, card.w + 2, card.h + 2, 8, css(col), bw);
      const ly = y + ch / 2 + 6, a = quiet ? 0.6 : 1;
      if (n.kind === "goal") T("goal", x, ly, { s: 13, b: 1, c: COL.gold, a: "center", al: a });
      else if (n.kind === "loop") T("loop", x, ly, { s: 13, b: 1, c: COL.red, a: "center", al: a });
      else if (n.depth >= t.lim && (n.kind === "or" || n.kind === "open")) {
        const lab = n.kind === "open" ? "…" : `ẩn ${tp.complete ? "" : "≥"}${n.size} nút`;
        T(lab, x, ly, { s: 12, b: 1, c: s === "plan" ? COL.green : s === "fail" ? COL.red : COL.muted, a: "center" });
      } else if (s === "skip") {                  // có con thì ghi bên trái nút OR cho khỏi đè
        const open = n.depth < t.lim && tp.groups[i].length;
        T("không xét", open ? x - TREE.orR - 6 : x, open ? y + ch / 2 + TREE.orDy : ly, { s: 12, c: COL.muted, a: open ? "right" : "center", v: open ? "middle" : "top" });
      }
    }
    ctx.restore();
    const sw = t.w * c.s, sh = t.h * c.s;           // thanh cuộn mảnh khi cây lớn hơn khung
    const bar = (pos, len, view) => { const a = Math.max(0, Math.min(view - 8, pos)); return [a, Math.max(8, Math.min(len, view - a))]; };
    if (sw > V.w + 2) { const [a, l] = bar((-c.x / sw) * V.w, V.w * V.w / sw, V.w); fillRR(V.x + a, V.y + V.h - 5, l, 4, 2, css(COL.panelL)); }
    if (sh > V.h + 2) { const [a, l] = bar((-c.y / sh) * V.h, V.h * V.h / sh, V.h); fillRR(V.x + V.w - 5, V.y + a, 4, l, 2, css(COL.panelL)); }
    this.treeFooter(ev, A, tp);
  },

  /* Dòng dưới khung cây: kết luận của sự kiện đang xem (thay cho khung "nút đang xét" bị che) và chú thích màu. */
  treeFooter(ev, A, tp) {
    const y = A.y + A.h - 26, ne = ev.nodeEid, nodes = this.rec.nodes;
    let x = A.x + 14;
    if (ev.verdict && LOCAL_VERDICT[ev.verdict]) {
      const [msg, col] = LOCAL_VERDICT[ev.verdict], w = tw(msg, 13, true) + 22;
      fillRR(x, y - 2, w, 22, 11, css(shade(col, 0.28))); strokeRR(x, y - 2, w, 22, 11, css(col), 1.5);
      T(msg, x + w / 2, y + 9, { s: 13, b: 1, c: col, a: "center", v: "middle" });
      x += w + 14;
    }
    if (tp && ne !== null && ne !== undefined && nodes[ne].depth > this.treeDepth) {
      T(`state đang xét ở độ sâu ${nodes[ne].depth}, bị ẩn: bấm + để xem`, x, y + 9, { s: 13, b: 1, c: COL.orange, v: "middle" });
      return;
    }
    const hint = "kéo: di chuyển · lăn chuột: phóng to", hx = A.x + A.w - 14 - tw(hint, 12) - 16;
    for (const [lab, col] of [["đang xét", COL.orange], ["kết quả đang xét", COL.cyan], ["có kế hoạch", COL.green], ["failure", COL.red], ["chưa / không xét", TREE_GREY]]) {
      if (x + tw(lab, 12) + 20 > hx) break;
      strokeRR(x, y + 2, 14, 14, 4, css(col), 2); T(lab, x + 20, y + 9, { s: 12, c: COL.muted, v: "middle" }); x += tw(lab, 12) + 34;
    }
    T(hint, A.x + A.w - 14, y + 9, { s: 12, c: COL.muted, a: "right", v: "middle" });
  },

  treePointerDown(m) {
    if (!this.hasTree || !this.showTree || this.view.editor.active || !this.treeCam || !inRect(m, this.treeView())) return false;
    this.treeDrag = { mx: m.x, my: m.y, x: this.treeCam.x, y: this.treeCam.y };
    return true;
  },
});

window.addEventListener("pointermove", e => {
  const d = E.treeDrag;
  if (!d || !E.treeCam) return;
  const m = pointer(e), x = d.x + m.x - d.mx, y = d.y + m.y - d.my;
  E.treeManual = { at: E.evI, x, y }; E.treeCam.x = x; E.treeCam.y = y;
});
window.addEventListener("pointerup", () => { E.treeDrag = null; });
window.addEventListener("wheel", e => {
  if (!(e.target && e.target.id === "c") || !E.events || !E.hasTree || !E.showTree || !E.treeCam) return;
  const m = pointer(e), V = E.treeView();
  if (!inRect(m, V)) return;
  e.preventDefault();
  const c = E.treeCam, z = Math.max(0.4, Math.min(3, E.treeZoom * (e.deltaY < 0 ? 1.12 : 1 / 1.12))), k = z / E.treeZoom;
  const px = m.x - V.x, py = m.y - V.y;                     // giữ nguyên điểm dưới con trỏ khi phóng to
  E.treeZoom = z;
  E.treeManual = { at: E.evI, x: px - (px - c.x) * k, y: py - (py - c.y) * k };
}, { passive: false });
