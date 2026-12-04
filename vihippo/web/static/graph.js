/* Static force layout of the real, bounded graph returned by the replay API. */
(() => {
  const NS = 'http://www.w3.org/2000/svg';
  const relationNames = {sua_doi: 'sửa đổi', bo_sung: 'bổ sung', thay_the: 'thay thế', bai_bo: 'bãi bỏ', can_cu: 'căn cứ', dan_chieu: 'dẫn chiếu', ban_hanh: 'ban hành'};
  function svgNode(tag, attrs = {}, text) {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs).forEach(([name, value]) => node.setAttribute(name, String(value)));
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function layout(data) {
    const nodes = data.nodes.map((node, index) => ({...node, x: 400 + 225 * Math.cos(index * 2.39996), y: 315 + 225 * Math.sin(index * 2.39996)}));
    const byId = new Map(nodes.map(n => [n.id, n]));
    for (let iteration = 0; iteration < 160; iteration++) {
      const delta = new Map(nodes.map(n => [n.id, {x: 0, y: 0}]));
      for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i], b = nodes[j], dx = a.x - b.x, dy = a.y - b.y;
        const distance2 = Math.max(dx * dx + dy * dy, 80), distance = Math.sqrt(distance2), force = 2400 / distance2;
        delta.get(a.id).x += dx / distance * force; delta.get(a.id).y += dy / distance * force;
        delta.get(b.id).x -= dx / distance * force; delta.get(b.id).y -= dy / distance * force;
      }
      for (const edge of data.edges) {
        const a = byId.get(edge.s), b = byId.get(edge.t); if (!a || !b || a === b) continue;
        const dx = b.x - a.x, dy = b.y - a.y, d = Math.max(Math.hypot(dx, dy), 1), force = (d - 115) * 0.003;
        delta.get(a.id).x += dx / d * force; delta.get(a.id).y += dy / d * force;
        delta.get(b.id).x -= dx / d * force; delta.get(b.id).y -= dy / d * force;
      }
      for (const n of nodes) {
        const d = delta.get(n.id);
        n.x = Math.max(30, Math.min(770, n.x + d.x + (400 - n.x) * 0.002));
        n.y = Math.max(30, Math.min(600, n.y + d.y + (315 - n.y) * 0.002));
      }
    }
    return {nodes, byId};
  }
  window.renderDemoGraph = function (container, data) {
    if (!data.nodes?.length) { container.textContent = 'Không có dữ liệu đồ thị.'; return; }
    const {nodes, byId} = layout(data);
    const figure = document.createElement('figure'); figure.className = 'graph-figure';
    const caption = document.createElement('figcaption'); caption.textContent = `Đồ thị con: ${nodes.length} nút, ${data.edges.length} cạnh. Di chuột lên nút để xem tên đầy đủ.`; figure.append(caption);
    const svg = svgNode('svg', {viewBox: '0 0 800 630', role: 'img', 'aria-label': 'Đồ thị con của câu hỏi; hạt giống có vòng, đoạn kết quả được đánh số từ một đến năm'});
    for (const e of data.edges) {
      const a = byId.get(e.s), b = byId.get(e.t); if (!a || !b || a === b) continue;
      const line = svgNode('line', {x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: relationNames[e.kind] ? 'graph-edge graph-edge--relation' : 'graph-edge', 'stroke-width': Math.max(0.6, Math.min(3, Number(e.w) || 1))});
      line.append(svgNode('title', {}, `${relationNames[e.kind] || e.kind} · trọng số ${e.w}`)); svg.append(line);
      if (relationNames[e.kind]) svg.append(svgNode('text', {x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, class: 'graph-edge-label'}, relationNames[e.kind]));
    }
    for (const n of nodes) {
      const group = svgNode('g', {class: `graph-node graph-node--${n.type === 'văn bản' ? 'document' : n.type === 'đoạn văn' ? 'passage' : 'phrase'}`, tabindex: '0', 'aria-label': `${n.label}${n.seed ? ', hạt giống' : ''}${n.rank ? `, hạng ${n.rank}` : ''}`});
      group.append(svgNode('title', {}, n.label));
      if (n.seed) group.append(svgNode('circle', {cx: n.x, cy: n.y, r: 14, class: 'graph-seed-ring'}));
      group.append(svgNode('circle', {cx: n.x, cy: n.y, r: n.rank ? 10 : 7, class: 'graph-dot'}));
      if (n.rank) group.append(svgNode('text', {x: n.x, y: n.y + 3.5, class: 'graph-rank'}, n.rank));
      if (n.rank || n.seed) group.append(svgNode('text', {x: n.x + 13, y: n.y - 10, class: 'graph-label'}, n.label.length > 28 ? n.label.slice(0, 27) + '…' : n.label));
      svg.append(group);
    }
    figure.append(svg);
    const legend = document.createElement('div'); legend.className = 'graph-legend';
    for (const [cls, label] of [['phrase', 'Cụm từ'], ['passage', 'Đoạn văn'], ['document', 'Văn bản'], ['seed', 'Vòng: hạt giống'], ['rank', 'Số: hạng đoạn']]) {
      const item = document.createElement('span'); item.className = `graph-legend__item graph-legend__item--${cls}`;
      const dot = document.createElement('span'); dot.className = 'graph-legend__dot'; dot.setAttribute('aria-hidden', 'true'); item.append(dot, document.createTextNode(label)); legend.append(item);
    }
    figure.append(legend); container.replaceChildren(figure);
  };
})();
