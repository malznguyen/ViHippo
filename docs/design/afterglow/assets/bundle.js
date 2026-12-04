/* Afterglow — vanilla helpers. Needs window.lucide (components/lib/lucide.js). No React. */
(function () {
  var SVGNS = 'http://www.w3.org/2000/svg';

  // Node kinds: accent class, Lucide icon, header label.
  var KINDS = {
    trigger: { icon: 'zap', label: 'Trigger Action' },
    wait: { icon: 'circle-dashed', label: 'Wait Until' },
    branch: { icon: 'git-branch', label: 'True/False Branch' },
    email: { icon: 'mail', label: 'Send Email' },
    update: { icon: 'refresh-cw', label: 'Update Subscription' },
    webhook: { icon: 'webhook', label: 'Send Webhook' },
    delay: { icon: 'timer', label: 'Time Delay' },
    enroll: { icon: 'user-plus', label: 'Enroll in Automation' }
  };

  function cssVar(el, name) {
    return getComputedStyle(el).getPropertyValue(name).trim();
  }

  // Swap every <i data-lucide="…"> under root for an SVG at stroke 1.5.
  function icons(root) {
    if (!window.lucide) return;
    window.lucide.createIcons({ attrs: { 'stroke-width': 1.5 }, root: root || document });
  }

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; });
  }

  // Markup for one node. spec: {id, kind, title, desc, x, y, chip, hasIn, hasOut}
  function nodeHTML(spec) {
    var k = KINDS[spec.kind] || KINDS.trigger;
    return '<div class="ag-node ag-accent-' + spec.kind + '" data-node="' + esc(spec.id || '') + '" style="--node-x:' + (spec.x || 0) + 'px;--node-y:' + (spec.y || 0) + 'px">' +
      '<div class="ag-node__shell"><span class="ag-node__ping"></span>' +
        '<div class="ag-node__head">' +
          '<span class="ag-node__icon"><i data-lucide="' + k.icon + '"></i></span>' +
          '<span class="ag-node__kind">' + esc(spec.label || k.label) + '</span>' +
          '<span class="ag-grip"><i data-lucide="grip-vertical"></i></span>' +
          (spec.chip ? '<span class="ag-pill ag-pill--if">' + esc(spec.chip) + '</span>' : '') +
        '</div>' +
        '<div class="ag-node__body"><span class="ag-node__title">' + esc(spec.title) + '</span><span class="ag-node__desc">' + esc(spec.desc) + '</span></div>' +
      '</div>' +
      (spec.hasIn ? '<span class="ag-handle ag-handle--in" aria-hidden="true"></span>' : '') +
      (spec.hasOut === false ? '' : '<span class="ag-handle ag-handle--out" role="presentation"></span>') +
    '</div>';
  }

  // Orthogonal route with rounded corners (radius r), the way the source draws branch stubs.
  // Straight line when x1 === x2.
  function route(x1, y1, x2, y2, r, drop) {
    if (Math.abs(x1 - x2) < 0.5) return 'M' + x1 + ' ' + y1 + ' L' + x2 + ' ' + y2;
    r = r == null ? 8 : r;
    var ym = y1 + (drop == null ? (y2 - y1) / 2 : drop);
    var dir = x2 > x1 ? 1 : -1;
    var s1 = dir > 0 ? 0 : 1, s2 = dir > 0 ? 1 : 0;
    return 'M' + x1 + ' ' + y1 +
      ' L' + x1 + ' ' + (ym - r) +
      ' A' + r + ' ' + r + ' 0 0 ' + s1 + ' ' + (x1 + dir * r) + ' ' + ym +
      ' L' + (x2 - dir * r) + ' ' + ym +
      ' A' + r + ' ' + r + ' 0 0 ' + s2 + ' ' + x2 + ' ' + (ym + r) +
      ' L' + x2 + ' ' + y2;
  }

  function el(tag, attrs) {
    var n = document.createElementNS(SVGNS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    return n;
  }

  // A gradient that runs in USER SPACE from the source handle to the target handle,
  // so each line fades from the colour of the card it leaves to the colour of the card it enters.
  function gradient(defs, id, x1, y1, x2, y2, from, to) {
    var g = el('linearGradient', { id: id, gradientUnits: 'userSpaceOnUse', x1: x1, y1: y1, x2: x2, y2: y2 });
    g.appendChild(el('stop', { 'stop-color': from }));
    g.appendChild(el('stop', { offset: '1', 'stop-color': to }));
    defs.appendChild(g);
  }

  // Build a workflow inside a .ag-world element.
  // spec: {nodes:[nodeSpec], edges:[{from,to}], branches:[{from, true:{x}, false:{x}}]}
  function workflow(world, spec) {
    var uid = 'wf' + Math.random().toString(36).slice(2, 7);
    var svg = el('svg', { class: 'ag-edges', 'aria-hidden': 'true', width: 1, height: 1 });
    world.innerHTML = '';
    world.appendChild(svg);
    var incoming = {};
    (spec.edges || []).forEach(function (e) { incoming[e.to] = true; });
    spec.nodes.forEach(function (n) {
      n.hasIn = n.hasIn != null ? n.hasIn : !!incoming[n.id];
      world.insertAdjacentHTML('beforeend', nodeHTML(n));
    });
    icons(world);

    var byId = {};
    spec.nodes.forEach(function (n) {
      var node = world.querySelector('[data-node="' + n.id + '"]');
      byId[n.id] = { spec: n, el: node };
    });
    function geom(id) {
      var b = byId[id], n = b.spec;
      var w = b.el.offsetWidth, h = b.el.offsetHeight;
      return { x: n.x || 0, y: n.y || 0, w: w, h: h, cx: (n.x || 0) + w / 2, bottom: (n.y || 0) + h, color: cssVar(b.el, '--accent') };
    }

    var edgeEls = [];
    (spec.edges || []).forEach(function (e, i) {
      var a = geom(e.from), b = geom(e.to);
      var d = route(a.cx, a.bottom, b.cx, b.y, 8);
      var g = el('g', { class: 'ag-edge' });
      var defs = el('defs', {});
      var gid = uid + '-e' + i;
      gradient(defs, gid, a.cx, a.bottom, b.cx, b.y, a.color, b.color);
      g.appendChild(defs);
      g.appendChild(el('path', { d: d, class: 'ag-edge__line', stroke: 'url(#' + gid + ')' }));
      g.appendChild(el('path', { d: d, class: 'ag-edge__hit' }));
      svg.appendChild(g);
      edgeEls.push({ g: g, d: d, from: e.from, to: e.to });
    });

    // Branch stubs: down 32, round the corner (r=8), run sideways, round again, drop to an open endpoint.
    (spec.branches || []).forEach(function (br, i) {
      var a = geom(br.from);
      ['true', 'false'].forEach(function (side) {
        var tx = side === 'true' ? a.x : a.x + a.w;
        var ty = a.bottom + 87;
        var d = route(a.cx, a.bottom, tx, ty, 8, 40);
        var defs = el('defs', {});
        var gid = uid + '-b' + i + side;
        gradient(defs, gid, a.cx, a.bottom, tx, ty, a.color, '#ffffff');
        svg.appendChild(defs);
        svg.appendChild(el('path', { d: d, class: 'ag-stub', stroke: 'url(#' + gid + ')' }));
        var lx = a.cx + (tx - a.cx) * 0.53, ly = a.bottom + 40;
        world.insertAdjacentHTML('beforeend',
          '<span class="ag-point ag-pill ag-accent-branch" style="--point-x:' + lx + 'px;--point-y:' + ly + 'px;pointer-events:none">' + side.toUpperCase() + '</span>' +
          '<span class="ag-point ag-endpoint" role="presentation" style="--point-x:' + tx + 'px;--point-y:' + ty + 'px"><i data-lucide="plus"></i></span>');
      });
    });
    icons(world);

    var timers = [];
    function reset() {
      timers.forEach(clearTimeout); timers = [];
      Object.keys(byId).forEach(function (id) { byId[id].el.removeAttribute('data-run'); });
      edgeEls.forEach(function (e) {
        e.g.removeAttribute('data-done');
        var f = e.g.querySelector('.ag-edge__flow'); if (f) f.remove();
      });
    }

    // Run: node active (ring pings) → done → white dashes stream down the edge → edge stays lit → next node.
    function run(opts) {
      opts = opts || {};
      var ACTIVE = opts.active || 600, FLOW = opts.flow || 450;
      reset();
      var order = [spec.nodes[0].id];
      var t = 0;
      return new Promise(function (resolve) {
        function step(id) {
          var node = byId[id].el;
          timers.push(setTimeout(function () { node.setAttribute('data-run', 'active'); }, t));
          t += ACTIVE;
          timers.push(setTimeout(function () { node.setAttribute('data-run', 'done'); }, t));
          var out = edgeEls.filter(function (e) { return e.from === id; })[0];
          if (!out) { timers.push(setTimeout(resolve, t)); return; }
          timers.push(setTimeout(function () {
            out.g.insertBefore(el('path', { d: out.d, class: 'ag-edge__flow' }), out.g.lastChild);
          }, t));
          t += FLOW;
          timers.push(setTimeout(function () {
            var f = out.g.querySelector('.ag-edge__flow'); if (f) f.remove();
            out.g.setAttribute('data-done', '');
          }, t));
          step(out.to);
        }
        step(order[0]);
      });
    }

    return { run: run, reset: reset, nodes: byId, edges: edgeEls };
  }

  // Slide the rail indicator to the item that carries aria-current="page".
  function nav(list) {
    var items = Array.prototype.slice.call(list.querySelectorAll('.ag-nav__item'));
    items.forEach(function (b, i) {
      b.addEventListener('click', function () {
        items.forEach(function (x) { x.removeAttribute('aria-current'); });
        b.setAttribute('aria-current', 'page');
        list.style.setProperty('--nav-index', i);
      });
    });
  }

  // Segmented tabs: aria-selected drives the pressed layer.
  function tabs(list) {
    var t = Array.prototype.slice.call(list.querySelectorAll('[role="tab"]'));
    t.forEach(function (b) {
      b.addEventListener('click', function () {
        t.forEach(function (x) { x.setAttribute('aria-selected', 'false'); x.tabIndex = -1; });
        b.setAttribute('aria-selected', 'true'); b.tabIndex = 0;
      });
    });
  }

  window.Afterglow = { KINDS: KINDS, icons: icons, nodeHTML: nodeHTML, route: route, workflow: workflow, nav: nav, tabs: tabs };
})();
