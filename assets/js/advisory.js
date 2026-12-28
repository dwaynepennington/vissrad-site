/* Break-even calculator: runs in the page, sends nothing anywhere. */
(function () {
  'use strict';
  var r = document.querySelector('[data-va-calc]'); if (!r) return;
  var q = function (n) { return r.querySelector('[name=' + n + ']'); }, o = function (n) { return r.querySelector('[data-o=' + n + ']'); };
  var usd = function (v) { return '$' + Math.round(v).toLocaleString('en-US'); };
  function run() {
    var pay = +q('salary').value, ben = +q('benefits').value / 100, days = +q('days').value;
    var full = pay / (1 - ben), used = days / 5, perYear = days * 48;
    o('salary').textContent = usd(pay); o('benefits').textContent = (ben * 100).toFixed(1) + '%'; o('days').textContent = days + (days === 1 ? ' day' : ' days');
    o('full').textContent = usd(full); o('idle').textContent = usd(full * (1 - used));
    o('even').textContent = usd(full / perYear); o('dcount').textContent = perYear;
  }
  r.addEventListener('input', run); run();
})();
