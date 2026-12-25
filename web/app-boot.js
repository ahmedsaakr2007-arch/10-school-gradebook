/* ClassBook web app, last part: the router for the gate, the teacher/office console and the student/parent portal. */
(function () {
  'use strict';
  function foot(mount) {
    var f = document.createElement('footer');
    f.className = 'appfoot no-print';
    var a = document.createElement('a');
    a.href = '/';
    a.textContent = 'ClassBook';
    f.appendChild(a);
    f.appendChild(document.createTextNode(' \u00B7 ' + new Date().getFullYear()));
    mount.appendChild(f);
    if (window.MutationObserver) {
      new MutationObserver(function () {
        if (f.parentNode === mount && mount.lastChild !== f) mount.appendChild(f);
      }).observe(mount, {childList: true});
    }
  }

  var CB = window.CB, shellMode = '';
  function root() { return document.getElementById('root'); }
  function parts() { return (location.hash || '').replace(/^#\/?/, '').split('/'); }
  function route() {
    var p = parts(), r = root();
    if (p[0] === 'gate' || (!p[0] && !localStorage.getItem('cb_mode'))) { shellMode = ''; CB.gate(r); return; }
    if (!p[0]) { var m = localStorage.getItem('cb_mode'); location.hash = '#/' + (m === 'o' ? 't/dashboard' : m === 't' ? 't/home' : (m || 's') + '/home'); return; }
    var mode = p[0] === 't' ? 't' : p[0] === 'p' ? 'p' : 's';
    if (shellMode !== mode) { shellMode = mode; CB.mode = mode; if (mode === 't') CB.shellT(r); else CB.shellS(r, mode); }
    var mount = document.getElementById('content');
    if (!mount) return;
    K.clear(mount); mount.classList.remove('enter'); void mount.offsetWidth; mount.classList.add('enter');
    var table = mode === 't' ? CB.T : CB.S, name = p[1] || 'home';
    var fn = table[name] || table.home;
    try { fn(mount); } catch (e) { K.fail(e); }
    foot(mount);
    var cur = table[name] ? name : 'home';
    if (mode === 't') CB.markT(cur); else CB.markS(cur);
    window.scrollTo(0, 0);
    if (window.I18N) I18N.apply();
  }
  window.addEventListener('hashchange', route);
  K.refresh = route;
  function start() { if (CB.lookups) CB.lookups().then(function () { /* cached for grade letters */ }); route(); if (window.I18N) I18N.apply(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
