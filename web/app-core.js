/* ClassBook web app, part 1: helpers, the gate, the student/parent portal shell and the staff console shell. */
(function () {
  'use strict';
  var h = K.h;
  var CB = window.CB = {T: {}, S: {}};
  var I = K.registerIcon;
  I('grid', 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z');
  I('chevr', 'M9 6l6 6-6 6');
  I('swap', 'M7 4L3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7');
  I('sheet', 'M4 4h16v16H4zM4 9h16M4 14h16M10 4v16');
  I('flag', 'M5 21V4M5 4h11l-2 4 2 4H5');
  I('mail', 'M3 6h18v12H3zM3 7l9 7 9-7');
  I('award', 'M12 14a6 6 0 100-12 6 6 0 000 12zM8.500 13L7 21l5-3 5 3-1.500-8');
  I('shield', 'M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6z');
  I('megaphone', 'M3 11v3l12 5V6L3 11zM15 8c3 0 5 1.500 5 4s-2 4-5 4');
  I('target', 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 16a4 4 0 100-8 4 4 0 000 8zM12 12h.01');
  I('clipboard', 'M9 4h6v3H9zM7 5H5v16h14V5h-2M9 12h6M9 16h4');

  CB.teacher = function () { return parseInt(localStorage.getItem('cb_teacher') || '1', 10) || 1; };
  CB.student = function () { return parseInt(localStorage.getItem('cb_student') || '1', 10) || 1; };
  function qs(o) { return Object.keys(o).filter(function (k) { return o[k] !== '' && o[k] !== null && o[k] !== undefined && o[k] !== false; }).map(function (k) { return k + '=' + encodeURIComponent(o[k] === true ? 1 : o[k]); }).join('&'); }
  CB.ids = function () { return {teacher: CB.teacher(), student: CB.student()}; };
  CB.get = function (path, params) { return K.api(path + '?' + qs(Object.assign(CB.ids(), params || {}))); };
  CB.post = function (path, body) { return K.api(path + '?' + qs(CB.ids()), body || {}); };
  CB.T_ = function (t) { return window.I18N && I18N.t ? I18N.t(t) : t; };
  CB.arg = function (i) { return decodeURIComponent((location.hash || '').replace(/^#\/?/, '').split('/')[i === undefined ? 2 : i] || ''); };
  CB.go = function (path) { location.hash = '#/' + path; };
  CB.done = function (msg) { if (msg) K.toast(msg); K.refresh(); };
  CB.me = null;
  function dd(s) { return new Date(String(s).length === 10 ? s + 'T00:00:00' : String(s).slice(0, 16)); }
  CB.day = function (s) { try { return dd(s).toLocaleDateString(K.locale(), {weekday: 'short', day: 'numeric', month: 'short'}); } catch (e) { return s; } };
  CB.dayLong = function (s) { try { return dd(s).toLocaleDateString(K.locale(), {weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'}); } catch (e) { return s; } };
  CB.dm = function (s) { try { return dd(s).toLocaleDateString(K.locale(), {day: 'numeric', month: 'short'}); } catch (e) { return s; } };
  CB.stamp = function (s) { try { return dd(s).toLocaleString(K.locale(), {day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit'}); } catch (e) { return s; } };
  CB.n = function (v, d) { return K.num(v === null || v === undefined ? 0 : v, {maximumFractionDigits: d === undefined ? 0 : d}); };
  CB.pct = function (v) { return v === null || v === undefined ? '-' : CB.n(v, 1) + '%'; };
  CB.title = function (t, sub, right) { return h('div', {class: 'page-title'}, h('div', null, h('h2', null, t), sub ? h('p', null, sub) : null), right || null); };
  CB.kpi = function (label, value, note, color, cls) { return h('div', {class: 'kpi', style: {'--kc': color || 'var(--accent)'}}, h('small', null, label), h('b', null, value), note ? h('em', {class: cls || ''}, note) : null); };
  CB.empty = function (icon, title, text) { return h('div', {style: {textAlign: 'center', padding: '30px 16px'}}, h('div', {style: {color: 'var(--muted)'}}, K.icon(icon, 40)), h('h3', null, title), h('p', {class: 'muted'}, text || '')); };
  CB.gp = function (letter, big) { return h('span', {class: 'gp ' + (letter && letter !== '-' ? letter : 'none') + (big ? ' lg' : '')}, letter || '-'); };
  CB.tabs = function (items, value, onPick) {
    var box = h('div', {class: 'tabs'});
    items.forEach(function (it) { var b = h('button', {type: 'button', class: String(it[0]) === String(value) ? 'on' : '', onclick: function () { K.$$('button', box).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); onPick(it[0]); }}, it[1]); box.appendChild(b); });
    return box;
  };
  CB.chips = function (items, value, onPick) {
    var box = h('div', {class: 'chips'});
    items.forEach(function (it) { var b = h('button', {type: 'button', class: 'chip' + (String(it[0]) === String(value) ? ' on' : ''), onclick: function () { K.$$('button', box).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); onPick(it[0]); }}, it[1]); box.appendChild(b); });
    return box;
  };
  CB.barRows = function (rows, color, fmt) {
    var max = Math.max.apply(null, rows.map(function (r) { return r.value; }).concat([1]));
    return h('div', null, rows.map(function (r) { return h('div', {class: 'bar-row'}, h('span', {title: r.label}, r.label), h('div', {class: 'track'}, h('i', {style: {width: (100 * r.value / max) + '%', background: r.color || color || 'var(--accent)'}})), h('b', null, fmt ? fmt(r.value) : CB.n(r.value))); }));
  };
  CB.cbar = function (pct, color) { return h('div', {class: 'cbar', style: {'--cc': color || 'var(--accent)'}}, h('div', {class: 'track'}, h('i', {style: {width: Math.max(0, Math.min(100, pct || 0)) + '%'}})), h('b', null, CB.pct(pct))); };
  CB.letterColor = function (l) { return {A: '#2D9D5B', B: '#0C9ED9', C: '#F4B41D', D: '#F06A32', F: '#CC2256'}[l] || '#8F9FA6'; };
  CB.standing = function (s) { return s.at_risk ? K.badge(CB.T_('At risk'), 'bad') : s.honor ? K.badge(CB.T_(s.honor === 'high' ? 'High honors' : 'Honor roll'), 'ok') : K.badge(CB.T_('On track'), 'info'); };
  CB.attLabel = function (c) { return {P: CB.T_('Present'), A: CB.T_('Absent'), T: CB.T_('Tardy'), E: CB.T_('Excused')}[c] || c; };
  CB.flagLabel = function (f) { return {late: CB.T_('Late'), missing: CB.T_('Missing'), exempt: CB.T_('Exempt'), incomplete: CB.T_('Incomplete'), absent: CB.T_('Absent')}[f] || ''; };
  CB.lookups = function () { return CB.cache ? Promise.resolve(CB.cache) : CB.get('lookups').then(function (l) { CB.cache = l; return l; }); };
  CB.isAdmin = function () { return !!(CB.me && CB.me.role === 'admin'); };

  /* ------------------------------------------------------------ gate */
  /* ------------------------------------------------------- demo sign-in */
  CB.signin = function (root, onOk) {
    var T = (typeof CB.T_ === 'function' ? CB.T_ : function (x) { return x; }), user = 'demo', pass = '', msg = h('div', {class: 'res', hidden: true});
    function submit() {
      K.api('signin', {user: user, pass: pass}).then(function () { onOk(); }).catch(function (e) {
        msg.hidden = false; msg.textContent = (e && e.message) || 'Wrong username or password.';
      });
    }
    var userIn = h('input', {class: 'input', value: user, 'aria-label': 'Username', oninput: function (e) { user = e.target.value; }});
    var passIn = h('input', {class: 'input', type: 'password', 'aria-label': 'Password', oninput: function (e) { pass = e.target.value; }, onkeydown: function (e) { if (e.key === 'Enter') submit(); }});
    K.clear(root);
    root.appendChild(h('div', {class: 'gate'}, h('div', {class: 'gate-in', style: {maxWidth: '420px'}},
      h('div', {class: 'brand'}, h('span', {class: 'logo'}, K.icon('cap', 20)), 'ClassBook'),
      h('h1', {style: {fontSize: '28px'}}, T('Sign in')),
      h('div', {class: 'stack'}, K.field(T('Username'), userIn), K.field(T('Password'), passIn),
        h('button', {class: 'btn primary', type: 'button', onclick: submit}, T('Sign in')), msg),
      h('p', {style: {margin: '14px 0 0', fontSize: '13px', color: 'var(--muted)'}}, 'Demo account: demo \u00b7 demo1234'),
      h('div', {class: 'row', style: {marginTop: '14px'}}, h('a', {class: 'btn ghost', href: '#/gate'}, T('Back'))))));
    if (window.I18N) I18N.apply();
    passIn.focus();
  };

  CB.gate = function (root) {
    K.clear(root);
    function pick(mode) {
      if (["t", "o"].indexOf(mode) >= 0 && sessionStorage.getItem('cb_auth') !== '1') {
        return CB.signin(root, function () { sessionStorage.setItem('cb_auth', '1'); pick(mode); });
      }
 localStorage.setItem('cb_mode', mode); CB.go(mode === 't' ? 't/home' : mode === 'o' ? 't/dashboard' : mode + '/home'); }
    root.appendChild(h('div', {class: 'gate'}, h('div', {class: 'gate-in'},
      h('div', {class: 'brand'}, h('span', {class: 'logo'}, K.icon('cap', 20)), 'ClassBook'),
      h('div', {class: 'strip'}, ['A', 'B', 'C', 'D', 'F'].map(function (l) { return h('span', null, l); })),
      h('h1', null, 'Every grade. ', h('em', null, 'One clear picture.')),
      h('p', {class: 'lead'}, 'A gradebook and student information system: teachers score work in a live spreadsheet, students and parents follow every class, and the school office sees attendance, risk and report cards in one place.'),
      h('div', {class: 'faces'},
        h('button', {class: 'face f1', type: 'button', onclick: function () { pick('t'); }}, K.icon('sheet', 30), h('h2', null, 'I am a teacher'), h('p', null, 'Open the gradebook, enter scores, take attendance, message families.'), h('span', {class: 'go'}, 'Open the teacher console', K.icon('chevr', 18))),
        h('button', {class: 'face f2', type: 'button', onclick: function () { pick('s'); }}, K.icon('cap', 30), h('h2', null, 'I am a student'), h('p', null, 'See grades by class, what is due, attendance and report cards.'), h('span', {class: 'go'}, 'Open the student portal', K.icon('chevr', 18))),
        h('button', {class: 'face f3', type: 'button', onclick: function () { pick('p'); }}, K.icon('users', 30), h('h2', null, 'I am a parent'), h('p', null, 'Follow your child, message teachers, book a conference.'), h('span', {class: 'go'}, 'Open the parent portal', K.icon('chevr', 18))),
        h('button', {class: 'face f4', type: 'button', onclick: function () { pick('o'); }}, K.icon('shield', 30), h('h2', null, 'School office'), h('p', null, 'Principal and registrar: dashboard, enrolment, terms, report cards, reports.'), h('span', {class: 'go'}, 'Open the office', K.icon('chevr', 18)))),
      h('div', {class: 'tools'}, K.langPicker(), K.themeButton()),
      h('p', {class: 'demo-line', style: {margin: '14px 0 0', fontSize: '13px', color: 'var(--muted)'}}, 'Demo account: demo \u00b7 demo1234'))));
    if (window.I18N) I18N.apply();
  };

  /* ------------------------------------------------------------ student / parent portal shell */
  var SNAV = [['home', 'grid', 'Home'], ['classes', 'book', 'Classes'], ['assignments', 'clipboard', 'Assignments'], ['attendance', 'calendar', 'Attendance'], ['cards', 'award', 'Report cards'], ['schedule', 'clock', 'Schedule'], ['messages', 'mail', 'Messages'], ['conferences', 'users', 'Conferences']];
  CB.shellS = function (root, mode) {
    K.clear(root);
    var nav = h('nav', null, SNAV.map(function (n) { return h('a', {href: '#/' + mode + '/' + n[0], 'data-p': n[0]}, K.icon(n[1], 18), n[2]); }));
    var who = h('button', {class: 'whoami', type: 'button', onclick: CB.switchStudent}, K.avatar('?', 30), h('span', {id: 'who-name'}, ''));
    root.appendChild(h('header', {class: 'dhead no-print'}, h('div', {class: 'dhead-in'}, h('a', {class: 'brandrow', href: '#/' + mode + '/home'}, h('span', {class: 'logo'}, K.icon('cap', 18)), 'ClassBook'), nav,
      h('div', {class: 'right'}, K.langPicker(), K.themeButton(), who, h('a', {class: 'icon-btn', href: '#/gate', title: 'Switch side', 'aria-label': 'Switch side', onclick: function () { localStorage.removeItem('cb_mode'); }}, K.icon('swap', 18))))));
    root.appendChild(h('main', {class: 'dmain', id: 'content'}));
    CB.loadWhoS(mode);
  };
  CB.loadWhoS = function (mode) {
    CB.get('home').then(function (p) {
      CB.kid = p.student;
      var n = document.getElementById('who-name'); if (n) n.textContent = (mode === 'p' ? CB.T_('Parent of') + ' ' : '') + p.student.name.split(' ')[0];
      var b = K.$('.dhead .whoami'); if (b && b.firstChild) b.replaceChild(K.avatar(p.student.name, 30), b.firstChild);
    }).catch(function () {});
  };
  CB.switchStudent = function () {
    CB.get('who').then(function (w) {
      var m = K.modal(CB.T_('Which student?'), h('div', {class: 'list', style: {maxHeight: '60vh', overflow: 'auto'}}, w.students.map(function (c) {
        return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { localStorage.setItem('cb_student', c.id); m.close(); K.toast(CB.T_('Switched student')); K.refresh(); CB.loadWhoS(CB.mode); }},
          K.avatar(c.name, 34), h('div', {class: 'grow'}, h('b', null, c.name), h('small', null, c.code + ' \u00B7 ' + CB.T_('Grade') + ' ' + c.grade_level)), c.id === CB.student() ? K.badge(CB.T_('Active'), 'ok') : null); })));
    }).catch(K.fail);
  };
  CB.markS = function (page) { K.$$('.dhead nav a').forEach(function (a) { a.classList.toggle('on', a.getAttribute('data-p') === page); }); };

  /* ------------------------------------------------------------ staff console shell */
  var TNAV = [['home', 'grid', 'Today'], ['classes', 'sheet', 'My classes'], ['assignments', 'clipboard', 'Assignments'], ['attendance', 'calendar', 'Attendance'], ['students', 'users', 'Students'], ['conduct', 'flag', 'Conduct'], ['messages', 'mail', 'Messages'], ['conferences', 'clock', 'Conferences'], ['announce', 'megaphone', 'Announcements']];
  var ONAV = [['dashboard', 'chart', 'School dashboard'], ['enrol', 'plus', 'Enrolment'], ['schedule', 'map', 'Master schedule'], ['terms', 'award', 'Terms and report cards'], ['reports', 'list', 'Reports'], ['honor', 'star', 'Honor roll'], ['settings', 'cog', 'Settings'], ['activity', 'bell', 'Activity log']];
  CB.shellT = function (root) {
    K.clear(root);
    var sb = h('aside', {class: 'osb no-print', id: 'osb'});
    function closeSb() { sb.classList.remove('open'); }
    sb.appendChild(h('div', {class: 'brandrow'}, h('span', {class: 'logo'}, K.icon('cap', 18)), 'ClassBook'));
    sb.appendChild(h('button', {class: 'whoami', type: 'button', onclick: CB.switchTeacher}, K.avatar('?', 34), h('span', null, h('b', {id: 'who-name'}, ''), h('small', {id: 'who-role'}, ''))));
    sb.appendChild(h('h6', null, 'Teaching'));
    TNAV.forEach(function (n) { sb.appendChild(h('a', {class: 'nav', href: '#/t/' + n[0], 'data-p': n[0], onclick: closeSb}, K.icon(n[1], 18), n[2], h('span', {class: 'count', id: 'cnt-' + n[0], hidden: true}))); });
    sb.appendChild(h('h6', {class: 'office-h', hidden: true}, 'School office'));
    ONAV.forEach(function (n) { sb.appendChild(h('a', {class: 'nav office', hidden: true, href: '#/t/' + n[0], 'data-p': n[0], onclick: closeSb}, K.icon(n[1], 18), n[2])); });
    sb.appendChild(h('div', {class: 'sp'}));
    sb.appendChild(h('div', {class: 'sbtools'}, K.langPicker(), K.themeButton(), h('a', {class: 'icon-btn', href: '#/gate', title: 'Switch side', 'aria-label': 'Switch side', onclick: function () { localStorage.removeItem('cb_mode'); }}, K.icon('swap', 18))));
    root.appendChild(h('div', {class: 'obar no-print'}, h('button', {class: 'icon-btn', 'aria-label': 'Menu', type: 'button', onclick: function () { sb.classList.toggle('open'); }}, K.icon('menu', 22)), h('b', null, 'ClassBook')));
    root.appendChild(h('div', {class: 'oapp'}, sb, h('main', {class: 'omain', id: 'content'})));
    CB.loadWhoT();
  };
  CB.loadWhoT = function () {
    return CB.get('who').then(function (w) {
      var me = w.teachers.filter(function (s) { return s.id === CB.teacher(); })[0] || w.teachers[0]; if (!me) return;
      CB.me = me;
      var n = document.getElementById('who-name'); if (n) n.textContent = me.name;
      var r = document.getElementById('who-role'); if (r) r.textContent = me.role === 'admin' ? CB.T_('School office') : CB.T_(me.department);
      var b = K.$('.osb .whoami'); if (b && b.firstChild) b.replaceChild(K.avatar(me.name, 34), b.firstChild);
      K.$$('.osb .office, .osb .office-h').forEach(function (el) { el.hidden = me.role !== 'admin'; });
      return CB.get('teacher/home').then(function (d) { var c = document.getElementById('cnt-messages'); if (c) { c.textContent = d.unread; c.hidden = !d.unread; } var q = document.getElementById('cnt-classes'); if (q) { q.textContent = d.queue.length; q.hidden = !d.queue.length; } });
    }).catch(function () {});
  };
  CB.switchTeacher = function () {
    CB.get('who').then(function (w) {
      var m = K.modal(CB.T_('Who is signed in?'), h('div', {class: 'list', style: {maxHeight: '60vh', overflow: 'auto'}}, w.teachers.map(function (c) {
        return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { localStorage.setItem('cb_teacher', c.id); m.close(); K.toast(CB.T_('Switched person')); CB.loadWhoT(); K.refresh(); }},
          K.avatar(c.name, 34), h('div', {class: 'grow'}, h('b', null, c.name), h('small', null, c.role === 'admin' ? CB.T_('School office') : CB.T_(c.department))), c.id === CB.teacher() ? K.badge(CB.T_('Active'), 'ok') : null); })));
    }).catch(K.fail);
  };
  CB.markT = function (page) { K.$$('#osb a.nav').forEach(function (a) { a.classList.toggle('on', a.getAttribute('data-p') === page); }); };
})();
