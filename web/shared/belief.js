"use strict";

/* ============================================================================
   Phần vẽ riêng cho AND-OR Search và Local Beam Search (E.mode = "andor" / "beam").
   Nạp sau local.js, trước view.js. Tệp này CHỈ VẼ; việc ghi lại từng dòng nằm ở tracing/belief_tracer.py.

   Các khung dùng lại chỗ của khung frontier / explored ở thuật toán khác:
     AND-OR  bảng = cây AND-OR theo độ sâu (góc thẻ = hành động dẫn tới) · khung trên = PATH (ngăn xếp OR_SEARCH)
             khung dưới = KẾT QUẢ (các trạng thái mà hành động đang xét có thể dẫn tới, tức states của AND_SEARCH)
             nút "Xem kế hoạch": bảng đổi thành kế hoạch có điều kiện, in theo dòng như notebook
     Beam    bảng = từng vòng: k trạng thái rồi các successors (góc thẻ = VALUE)
             khung trên = STATES (k trạng thái của vòng) · khung dưới = SUCCESSORS (viền xanh lá = k_best đã chọn)
   ============================================================================ */

Object.assign(LOCAL_VERDICT, {
  try: ["Thử hành động này", COL.cyan], cycle: ["Lặp vòng → failure", COL.red],
  and_ok: ["Mọi kết quả có kế hoạch", COL.green], next: ["Thất bại → thử hành động khác", COL.orange],
  or_ok: ["Dùng được → [action, plan]", COL.gold], or_fail: ["Hết hành động → failure", COL.red],
  sub_ok: ["Kết quả này có kế hoạch", COL.green], sub_fail: ["Kết quả này: failure", COL.red],
  and_fail: ["Hành động hỏng → failure", COL.red], plan: ["Đủ kế hoạch cho mọi kết quả", COL.green],
  done_plan: ["Có kế hoạch có điều kiện", COL.gold],
  new: ["Trạng thái mới → thêm", COL.green], same: ["Đã có trong states → bỏ", COL.red],
  b_better: ["Tốt hơn top → cập nhật", COL.green], b_worse: ["Không hơn top → bỏ qua", COL.muted],
  pick: ["Chọn vào best", COL.green], stop: ["Chưa tới đích → dừng", COL.red],
});
for (const v of ["cycle", "next", "or_fail", "sub_fail", "and_fail", "same", "stop"]) LOCAL_REJECTED.add(v);

const PLAN_COL = { do: COL.cyan, if: COL.muted, goal: COL.gold, fail: COL.red };
const OUT_MARK = { ok: ["✓", COL.green], fail: ["✗", COL.red] };

Object.assign(E, {
  /* AND-OR: kết quả OR_SEARCH của một nút, chỉ tính khi đã tới sự kiện trả về. */
  retOf(n) { return n.ret && n.retAt !== null && n.retAt <= this.evI ? n.ret : null; },

  beliefStatus(e, ev) {
    const s = this.sets, n = this.rec.nodes[e];
    if (this.mode === "andor") {
      if (e === ev.nodeEid) return "current";
      if (s.fr.has(e)) return "stack";
      const r = this.retOf(n);
      if (r === "goal") return "path";
      if (r === "plan") return "best";
      if (r) return "dead";
      if (s.ex.has(e)) return "cand";
      return "other";
    }
    if (e === ev.nodeEid) return "current";
    if (s.path.has(e)) return "path";
    if ((ev.picked || []).includes(e)) return "best";
    if (s.fr.has(e)) return "stack";
    if (s.ex.has(e)) return "cand";
    return "done";
  },
  beliefTableUnder(ev, oy) {
    const TAB = this.view.layout.tab, cw = this.view.layout.cell.w, ch = this.view.layout.cell.h, nodes = this.rec.nodes;
    const at = e => [TAB.x + this.animTab.get(e)[0] + cw / 2, oy + this.animTab.get(e)[1] + ch / 2];
    if (this.mode === "andor") {             // cạnh cây: nút OR → các kết quả của hành động nó đã thử
      for (const e of this.animTab.keys()) {
        const p = nodes[e].parent;
        if (p === null || !this.animTab.has(p)) continue;
        const a = at(p), b = at(e), hot = this.sets.fr.has(e) && this.sets.fr.has(p);
        line(a[0], a[1], b[0], b[1], hot ? css(shade(COL.orange, 0.8)) : css(DIM), hot ? 2 : 1);
      }
      return;
    }
    for (const e of ev.explored) {          // Beam: successors của vòng đang chạy nối về trạng thái sinh ra nó
      const p = nodes[e].parent;
      if (p === null || !this.animTab.has(p) || !this.animTab.has(e)) continue;
      const a = at(p), b = at(e);
      line(a[0], a[1], b[0], b[1], css(shade(COL.cyan, 0.4)), 1);
    }
  },

  drawBelief(ev) {
    if (this.mode === "andor") { this.drawOrStack(ev); this.drawOutcomes(ev); }
    else { this.drawBeamStates(ev); this.drawPool(ev); }
  },

  drawOrStack(ev) {
    const L = this.view.layout, qy = L.qy, st = ev.frontier, { bx, bw, by, ix } = this.topBelt(), nodes = this.rec.nodes;
    const hidden = Math.max(0, st.length - this.qmax()), top = st.length ? st[st.length - 1] : null;
    this.strip(qy, 100, "PATH", this.acc, "OR_SEARCH", `${st.length} trạng thái`, true);
    fillRR(bx, by, bw, 64, 10, "rgb(14,20,34)");
    T("ĐÁY: trạng thái đầu" + (hidden ? `  (+${hidden} ẩn)` : "") + "  ·  góc = hành động dẫn tới", bx + 4, qy + 8, { s: 12, b: 1, c: COL.muted });
    T("ĐỈNH: OR_SEARCH đang chạy", bx + bw - 4, qy + 8, { s: 12, b: 1, c: COL.green, a: "right" });
    ctx.save(); ctx.beginPath(); ctx.rect(bx + 2, by - 8, bw - 4, 80); ctx.clip();
    this.beltCards(this.animQ, L.qcard.w, L.qcard.h, e => (e === top ? [COL.orange, 3] : [COL.blue, 2]), e => nodes[e].action);
    ctx.restore();
    if (!st.length) T(ev.kind === "done" ? "trống: AND_OR_SEARCH đã trả về kết quả" : "trống: chưa gọi OR_SEARCH", bx + bw / 2, by + 32, { s: 14, c: COL.muted, a: "center", v: "middle" });
    const res = this.rec.result, last = ev.kind === "done";
    const head = last ? { plan: ["kế hoạch có điều kiện", COL.gold], empty: ["empty_plan", COL.gold], failure: ["failure", COL.red] }[res] : [`${ev.ors} lời gọi OR_SEARCH`, COL.text];
    this.infoBox(ix, qy + 10, W - 12 - ix - 14, 80, last ? "KẾT QUẢ" : "MÔI TRƯỜNG",
      [[head[0], 18, head[1]], [last && res === "plan" ? 'bấm "Xem kế hoạch" để xem' : this.rec.model || "", 12, COL.muted]]);
  },

  drawOutcomes(ev) {
    const L = this.view.layout, ey = L.ey, nodes = this.rec.nodes, outs = ev.explored, stv = ev.outsSt || [];
    const act = outs.length ? nodes[outs[0]].action : null;
    this.strip(ey, 72, "KẾT QUẢ", COL.cyan, act ? `của «${act}»` : "của hành động", `${outs.length} trạng thái`);
    ctx.save(); ctx.beginPath(); ctx.rect(L.qx - 8, ey + 4, W - L.qx - 12, 64); ctx.clip();
    const idx = new Map(outs.map((e, i) => [e, i]));
    this.beltCards(this.animE, L.ecard.w, L.ecard.h, e => {
      const s = stv[idx.get(e)];
      return s === "ok" ? [COL.green, 3] : s === "fail" ? [COL.red, 3] : e === ev.childEid ? [COL.cyan, 3] : [COL.blue, 2];
    }, e => { const s = stv[idx.get(e)]; return s ? OUT_MARK[s][0] : idx.has(e) ? "?" : null; });
    ctx.restore();
    if (!outs.length) T("chưa gọi AND_SEARCH (chưa thử hành động nào)", L.qx, ey + 36, { s: 13, c: COL.muted, v: "middle" });
    else T("AND: cần kế hoạch cho TẤT CẢ  ·  ✓ có kế hoạch, ✗ failure", W - 26, ey + 10, { s: 12, b: 1, c: COL.muted, a: "right" });
  },

  drawBeamStates(ev) {
    const L = this.view.layout, qy = L.qy, nodes = this.rec.nodes, { bx, bw, by, ix } = this.topBelt(), k = this.rec.k || 3;
    this.strip(qy, 100, "STATES", this.acc, `k = ${k}`, `vòng ${ev.round}`, true);
    fillRR(bx, by, bw, 64, 10, "rgb(14,20,34)");
    T("k trạng thái đang giữ  ·  góc = VALUE", bx + 4, qy + 8, { s: 12, b: 1, c: COL.muted });
    T("viền cam = state đang xét", bx + bw - 4, qy + 8, { s: 12, c: COL.muted, a: "right" });
    ctx.save(); ctx.beginPath(); ctx.rect(bx + 2, by - 8, bw - 4, 80); ctx.clip();
    this.beltCards(this.animQ, L.qcard.w, L.qcard.h, e => (e === ev.nodeEid ? [COL.orange, 3] : this.sets.path.has(e) ? [COL.gold, 3] : [COL.blue, 2]), e => nodes[e].value);
    ctx.restore();
    if (!ev.frontier.length) T("chưa có: đang sinh trạng thái ngẫu nhiên", bx + 12, by + 32, { s: 14, c: COL.muted, v: "middle" });
    const done = ev.kind === "done";
    this.infoBox(ix, qy + 10, W - 12 - ix - 14, 80, done ? "KẾT QUẢ" : "VÒNG LẶP",
      done ? [[this.rec.found ? `tới đích ở vòng ${ev.round}` : "chưa tới đích", 16, this.rec.found ? COL.gold : COL.red], [`seed ${this.rec.seed}`, 12, COL.muted]]
        : [[`loops = ${ev.round}`, 18, COL.text], [`tối đa max_loops = 50 · seed ${this.rec.seed}`, 12, COL.muted]]);
  },

  drawPool(ev) {
    const L = this.view.layout, ey = L.ey, nodes = this.rec.nodes, pool = ev.explored, picked = ev.picked || [];
    this.strip(ey, 72, "SUCCESSORS", COL.cyan, "all_successors", `${pool.length} trạng thái`);
    ctx.save(); ctx.beginPath(); ctx.rect(L.qx - 8, ey + 4, W - L.qx - 12, 64); ctx.clip();
    this.beltCards(this.animE, L.ecard.w, L.ecard.h, e => (picked.includes(e) ? [COL.green, 3] : e === ev.childEid ? [COL.cyan, 3] : e === ev.nodeEid ? [COL.orange, 3] : [COL.blue, 2]), e => nodes[e].value);
    ctx.restore();
    if (!pool.length) T("chưa gom hàng xóm", L.qx, ey + 36, { s: 13, c: COL.muted, v: "middle" });
    else T(`k_best: đã chọn ${picked.length}/${this.rec.k || 3} (viền xanh lá)`, W - 26, ey + 10, { s: 12, b: 1, c: COL.green, a: "right" });
  },

  /* Kế hoạch có điều kiện của AND-OR, in theo dòng như hàm in_ke_hoach của notebook (thay cho bảng). */
  drawPlan() {
    const TAB = this.view.layout.tab, lines = this.rec.planLines || [];
    panel(TAB, "kế hoạch có điều kiện  (in như notebook)", COL.gold);
    // vừa một cột thì in to; không vừa thì chia thành nhiều cột cạnh nhau (mỗi cột chạy từ trên xuống)
    const room = TAB.h - 76, one = room / Math.max(1, lines.length) >= 15;
    const lh = one ? Math.min(22, room / Math.max(1, lines.length)) : 15, fs = one ? Math.max(12, Math.min(15, lh - 4)) : 11;
    const rows = Math.max(1, Math.floor(room / lh)), cols = Math.ceil(lines.length / rows), colW = (TAB.w - 24) / cols, step = one ? 16 : 11;
    for (let c = 1; c < cols; c++) line(TAB.x + 12 + c * colW - 6, TAB.y + 40, TAB.x + 12 + c * colW - 6, TAB.y + 40 + rows * lh, css(COL.panelL));
    lines.forEach(([ind, kind, text], i) => {
      const x = TAB.x + 22 + Math.floor(i / rows) * colW + ind * step, y = TAB.y + 44 + (i % rows) * lh;
      if (ind) line(x - step + 7, y - 2, x - step + 7, y + lh - 4, css(DIM));
      T(text, x, y, { s: fs, f: "m", b: kind === "do" ? 1 : 0, c: PLAN_COL[kind] });
    });
    T(`môi trường: ${this.rec.model || ""}`, TAB.x + 18, TAB.y + TAB.h - 26, { s: 12, c: COL.muted });
  },
});
