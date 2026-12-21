/* VissRad — animated VRSmartPlan showcase (decorative; the section copy carries the content).
   Synthetic data only. Respects prefers-reduced-motion. No dependencies. */
(function () {
  'use strict';
  var root = document.querySelector('[data-showcase]');
  if (!root) return;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var steps = [
    { tab: 'VREstimator', cap: 'Takeoff from PDF, CAD or the IFC model, priced from 134,594 public rates.' },
    { tab: 'Schedule Editor', cap: 'Logic, calendars and resources, checked and written out as a P6-ready XER.' },
    { tab: 'VR4D', cap: 'The same schedule played on the model: planned, actual and forecast.' },
    { tab: 'VRPCS', cap: 'Earned value from rules of credit, cost by cost code, progress sent back to the schedule.' },
    { tab: 'Dashboard', cap: 'One board for the weekly meeting, out to Excel, PDF, PowerPoint, Power BI or SharePoint.' }
  ];
  var acts = [
    ['Mobilize and site prep', 0, 10, 0],
    ['Foundations, Area 100', 8, 18, 1],
    ['Pipe rack steel', 22, 20, 1],
    ['Long-lead compressor ROS', 30, 4, 2],
    ['Equipment setting', 34, 16, 1],
    ['Piping fabrication', 18, 30, 0],
    ['Piping installation', 44, 28, 1],
    ['E&I installation', 52, 26, 0],
    ['Mechanical completion', 78, 6, 1],
    ['Commissioning and startup', 84, 14, 1]
  ];
  var SPAN = 100;

  var tabs = steps.map(function (s, i) { return '<span class="sc__tab" data-i="' + i + '">' + s.tab + '</span>'; }).join('');
  var rows = acts.map(function (a) {
    var cls = a[3] === 1 ? ' sc__bar--crit' : a[3] === 2 ? ' sc__bar--ms' : '';
    return '<div class="sc__row"><span class="sc__name">' + a[0].replace('&', '&amp;') + '</span>' +
      '<span class="sc__track"><span class="sc__bar' + cls + '" style="left:' + (a[1] / SPAN * 100) + '%;width:' +
      (Math.max(a[2], 1.2) / SPAN * 100) + '%"></span></span></div>';
  }).join('');
  // S-curve: planned and actual cumulative progress
  function curve(k, stop, f) {
    f = f || 1;
    var p = [];
    for (var x = 0; x <= stop; x += 2) {
      var t = x / 100, y = 1 / (1 + Math.exp(-k * (t - 0.5)));
      var y0 = 1 / (1 + Math.exp(k * 0.5)), y1 = 1 / (1 + Math.exp(-k * 0.5));
      p.push((x * 3) + ',' + (90 - ((y - y0) / (y1 - y0)) * 84 * f).toFixed(1));
    }
    return 'M' + p.join(' L');
  }
  root.innerHTML =
    '<div class="sc__chrome"><span></span><span></span><span></span><b>VRSmartPlan</b></div>' +
    '<div class="sc__tabs">' + tabs + '</div>' +
    '<div class="sc__body">' +
      '<div class="sc__gantt"><div class="sc__dd" aria-hidden="true"><i>Data date</i></div>' + rows + '</div>' +
      '<div class="sc__side">' +
        '<div class="sc__kpis">' +
          '<div class="sc__kpi"><span>SPI</span><b data-n="0.97" data-d="2">0.00</b></div>' +
          '<div class="sc__kpi"><span>CPI</span><b data-n="1.04" data-d="2">0.00</b></div>' +
          '<div class="sc__kpi"><span>Earned</span><b data-n="61.8" data-d="1" data-s="%">0.0%</b></div>' +
          '<div class="sc__kpi sc__kpi--warn"><span>Critical deliveries</span><b data-n="2" data-d="0">0</b></div>' +
        '</div>' +
        '<svg class="sc__curve" viewBox="0 0 300 96" preserveAspectRatio="none" aria-hidden="true">' +
          '<path class="sc__plan" d="' + curve(9, 100) + '"/>' +
          '<path class="sc__act" d="' + curve(9, 62, 0.86) + '"/>' +
        '</svg>' +
        '<p class="sc__legend"><i class="sc__lp"></i>Planned <i class="sc__la"></i>Earned</p>' +
        '<p class="sc__cap" aria-live="off"></p>' +
      '</div>' +
    '</div>';

  var tabEls = root.querySelectorAll('.sc__tab');
  var cap = root.querySelector('.sc__cap');
  var bars = root.querySelectorAll('.sc__bar');
  var kpis = root.querySelectorAll('[data-n]');
  var i = 0, started = false, timer = null;

  function show(n) {
    tabEls.forEach(function (t, k) { t.classList.toggle('is-on', k === n); });
    cap.textContent = steps[n].cap;
    root.setAttribute('data-step', n);
  }
  function count() {
    kpis.forEach(function (el) {
      var to = +el.dataset.n, d = +el.dataset.d, s = el.dataset.s || '', t0 = null;
      if (reduce) { el.textContent = to.toFixed(d) + s; return; }
      function f(ts) {
        if (!t0) t0 = ts;
        var p = Math.min(1, (ts - t0) / 1400), e = 1 - Math.pow(1 - p, 3);
        el.textContent = (to * e).toFixed(d) + s;
        if (p < 1) requestAnimationFrame(f);
      }
      requestAnimationFrame(f);
    });
  }
  function start() {
    if (started) return; started = true;
    root.classList.add('is-live');
    bars.forEach(function (b, k) { b.style.transitionDelay = reduce ? '0ms' : (120 + k * 110) + 'ms'; });
    count();
    show(0);
    if (!reduce) timer = setInterval(function () { i = (i + 1) % steps.length; show(i); }, 3200);
  }
  tabEls.forEach(function (t) {
    t.addEventListener('click', function () { i = +t.dataset.i; show(i); if (timer) { clearInterval(timer); timer = null; } });
  });
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (en) { if (en[0].isIntersecting) { start(); io.disconnect(); } }, { threshold: 0.25 });
    io.observe(root);
  } else { start(); }
})();
