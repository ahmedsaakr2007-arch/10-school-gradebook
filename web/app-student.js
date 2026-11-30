/* ClassBook web app, part 5: the student and parent portal (home, classes, class detail, assignments, attendance, report cards, schedule, messages, conferences). */
(function () {
  'use strict';
  var h = K.h, CB = window.CB, T = function (t) { return CB.T_(t); };
  function base() { return CB.mode === 'p' ? 'p' : 's'; }
  function banner(root, p) { if (CB.mode === 'p') root.appendChild(h('div', {class: 'alert info'}, K.icon('users', 18), T('You are viewing the parent portal for') + ' ' + p.student.name)); }

  CB.S.home = function (root) {
    CB.get('home').then(function (p) {
      var st = p.standing, s = p.student, b = base();
      banner(root, p);
      root.appendChild(h('div', {class: 'hero'}, h('div', null, h('h2', null, (CB.mode === 'p' ? s.name.split(' ')[0] + ': ' : T('Hello') + ', ') + (st.at_risk ? T('let\u2019s get back on track') : st.honor ? T('great work') : T('keep going'))), h('p', null, T('Grade') + ' ' + s.grade_level + ' \u00B7 ' + T('Homeroom') + ' ' + s.homeroom + ' \u00B7 ' + p.term.name), h('div', {class: 'row', style: {marginTop: '12px'}}, h('a', {class: 'btn white', href: '#/' + b + '/classes'}, T('See my classes')), h('a', {class: 'btn line', href: '#/' + b + '/assignments'}, T('What is due')))),
        h('div', {class: 'big'}, h('b', null, CB.n(st.weighted_gpa, 2)), h('small', null, T('Weighted GPA')), h('small', null, T('Rank') + ' ' + p.honor_rank.position + '/' + p.honor_rank.of))));
      st.reasons.forEach(function (r) { root.appendChild(h('div', {class: 'alert bad', style: {marginTop: '10px'}}, K.icon('alert', 18), r)); });
      var left = h('div', {class: 'stack'}, ), right = h('div', {class: 'stack'});
      left.appendChild(K.card(T('My classes'), h('div', {class: 'coursegrid'}, p.courses.map(function (c) { return h('a', {class: 'coursecard', href: '#/' + b + '/class/' + c.section_id, style: {'--cc': c.color}}, h('div', {class: 'top'}, h('div', {class: 'grow'}, h('h3', null, c.course), h('small', null, c.teacher + ' \u00B7 ' + c.period)), CB.gp(c.letter)), CB.cbar(c.pct, c.color), h('div', {class: 'row'}, c.missing ? K.badge(c.missing + ' ' + T('missing'), 'warn') : null, c.late ? K.badge(c.late + ' ' + T('late'), 'info') : null)); }))));
      left.appendChild(K.card(T('Recent scores'), h('div', {class: 'list'}, p.recent.map(function (x) { var pc = x.points !== null ? 100 * x.points / x.possible : null; return h('a', {class: 'item', href: '#/' + b + '/class/' + x.section_id}, h('span', {class: 'dot', style: {background: x.color}}), h('div', {class: 'grow'}, h('b', null, x.title), h('small', null, x.course + (x.comment ? ' \u00B7 ' + x.comment : ''))), x.flag && x.points === null ? K.badge(CB.flagLabel(x.flag), x.flag === 'missing' ? 'bad' : 'info') : h('b', null, CB.n(x.points, 1) + '/' + CB.n(x.possible) + (pc !== null ? ' (' + CB.n(pc) + '%)' : ''))); }))));
      right.appendChild(K.card(T('Due soon'), p.upcoming.length ? h('div', {class: 'list'}, p.upcoming.slice(0, 7).map(function (a) { return h('div', {class: 'item'}, h('span', {class: 'dot', style: {background: a.color}}), h('div', {class: 'grow'}, h('b', null, a.title), h('small', null, a.course + ' \u00B7 ' + a.category + ' \u00B7 ' + a.points + ' ' + T('pts'))), h('b', null, CB.day(a.due_day))); })) : h('p', {class: 'muted'}, T('Nothing is due in the next 10 days.'))));
      right.appendChild(K.card(T('Attendance'), h('div', {class: 'stack'}, h('div', {class: 'sumrow'}, h('span', null, T('Rate')), h('b', null, CB.pct(p.attendance.rate))), h('div', {class: 'sumrow'}, h('span', null, T('Absences')), h('b', null, p.attendance.absent)), h('div', {class: 'sumrow'}, h('span', null, T('Tardies')), h('b', null, p.attendance.tardy)), h('div', {class: 'row'}, p.attendance_log.slice(0, 14).reverse().map(function (x) { return h('span', {class: 'att ' + x.status, title: CB.day(x.day) + ' ' + CB.attLabel(x.status)}, x.status); })))));
      right.appendChild(K.card(T('Announcements'), h('div', {class: 'list'}, p.announcements.map(function (a) { return h('div', {class: 'item'}, K.icon('megaphone', 18), h('div', {class: 'grow'}, h('b', null, a.title), h('small', null, a.body)), h('small', null, a.course || T('Whole school'))); }))));
      root.appendChild(h('div', {class: 'grid cols-main'}, left, right));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.S.classes = function (root) {
    root.appendChild(CB.title(T('Classes'), T('Your grade in each class right now')));
    CB.get('classes').then(function (rows) {
      var b = base();
      root.appendChild(h('div', {class: 'coursegrid'}, rows.map(function (c) { return h('a', {class: 'coursecard', href: '#/' + b + '/class/' + c.section_id, style: {'--cc': c.color}}, h('div', {class: 'top'}, h('div', {class: 'grow'}, h('h3', null, c.course), h('small', null, c.teacher + ' \u00B7 ' + c.period + ' \u00B7 ' + c.room)), CB.gp(c.letter, true)), CB.cbar(c.pct, c.color),
        h('div', {class: 'row'}, K.badge(c.level === 'ap' ? 'AP' : c.level === 'honors' ? T('Honors') : T('Standard'), c.level === 'standard' ? '' : 'info'), c.missing ? K.badge(c.missing + ' ' + T('missing'), 'warn') : null)); })));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.S['class'] = function (root) {
    var id = parseInt(CB.arg(2), 10) || 0, b = base();
    CB.get('class', {id: id}).then(function (c) {
      root.appendChild(CB.title(c.course, c.teacher + ' \u00B7 ' + c.period + ' \u00B7 ' + c.section.term, h('a', {class: 'btn ghost', href: '#/' + b + '/classes'}, K.icon('chevl', 16), T('Classes'))));
      root.appendChild(h('div', {class: 'hero', style: {'--cc': c.color}}, h('div', null, h('h2', null, CB.pct(c.pct) + ' \u00B7 ' + c.letter), h('p', null, c.graded + ' ' + T('scored assignments') + ' \u00B7 ' + c.missing + ' ' + T('missing') + ' \u00B7 ' + c.late + ' ' + T('late') + (c.override !== null ? ' \u00B7 ' + T('Teacher override') + ': ' + c.override_note : ''))), h('div', {class: 'big'}, CB.gp(c.letter, true))));
      var left = h('div', {class: 'stack'}), right = h('div', {class: 'stack'});
      left.appendChild(K.card(T('Assignments and scores'), K.table({pageSize: 12, rows: c.items.map(function (i) { return {title: i.title, category: i.category, due_day: i.due_day, points: i.points, score: i.score, flag: i.flag, pct: i.pct, comment: i.comment, dropped: i.dropped, color: i.color, days_late: i.days_late}; }), cols: [
        {key: 'title', label: T('Assignment'), render: function (r) { return h('span', null, h('span', {class: 'dot', style: {background: r.color}}), r.title, r.dropped ? K.badge(T('Dropped'), 'info') : null); }}, {key: 'category', label: T('Category')}, {key: 'due_day', label: T('Due'), render: function (r) { return CB.dm(r.due_day); }},
        {key: 'score', label: T('Score'), render: function (r) { if (r.score === null && !r.flag) return h('span', {class: 'muted'}, T('Not graded')); if (r.score === null) return K.badge(CB.flagLabel(r.flag), r.flag === 'missing' ? 'bad' : ''); return h('b', null, CB.n(r.score, 1) + '/' + CB.n(r.points) + (r.flag === 'late' ? ' \u00B7 ' + T('late') + ' ' + r.days_late + 'd' : '')); }},
        {key: 'pct', label: '%', render: function (r) { return r.pct === null ? '-' : CB.n(r.pct) + '%'; }}, {key: 'comment', label: T('Comment')}]})));
      right.appendChild(K.card(T('Categories'), h('div', null, c.categories.map(function (x) { return h('div', {style: {marginBottom: '10px'}}, h('div', {class: 'sumrow'}, h('span', null, h('span', {class: 'dot', style: {background: x.color}}), x.name + ' (' + x.weight + '%)'), h('b', null, x.pct === null ? '-' : CB.n(x.earned, 1) + '/' + CB.n(x.possible, 1))), CB.cbar(x.pct, x.color)); }))));
      if (c.standards.length) right.appendChild(K.card(T('Standards'), h('div', {class: 'list'}, c.standards.map(function (s) { return h('div', {class: 'item'}, h('span', {class: 'mastery l' + (s.level || 0)}, s.level || '-'), h('div', {class: 'grow'}, h('b', null, s.code), h('small', null, s.title))); }))));
      right.appendChild(K.card(T('Class announcements'), c.announcements.length ? h('div', {class: 'list'}, c.announcements.map(function (a) { return h('div', {class: 'item'}, K.icon('megaphone', 18), h('div', {class: 'grow'}, h('b', null, a.title), h('small', null, a.body))); })) : h('p', {class: 'muted'}, T('Nothing posted'))));
      root.appendChild(h('div', {class: 'grid cols-main'}, left, right));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.S.assignments = function (root) {
    root.appendChild(CB.title(T('Assignments'), T('What is coming and what was graded')));
    CB.get('assignments').then(function (d) {
      root.appendChild(h('div', {class: 'cols2'}, K.card(T('Upcoming'), d.upcoming.length ? h('div', {class: 'list'}, d.upcoming.map(function (a) { return h('a', {class: 'item', href: '#/' + base() + '/class/' + a.section_id}, h('span', {class: 'dot', style: {background: a.color}}), h('div', {class: 'grow'}, h('b', null, a.title), h('small', null, a.course + ' \u00B7 ' + a.category)), h('b', null, CB.day(a.due_day))); })) : CB.empty('check', T('Nothing due'), T('Enjoy it.'))),
        K.card(T('Recently graded'), h('div', {class: 'list'}, d.recent.slice(0, 14).map(function (x) { return h('div', {class: 'item'}, h('span', {class: 'dot', style: {background: x.color}}), h('div', {class: 'grow'}, h('b', null, x.title), h('small', null, x.course)), x.points === null ? K.badge(CB.flagLabel(x.flag), x.flag === 'missing' ? 'bad' : '') : h('b', null, CB.n(x.points, 1) + '/' + CB.n(x.possible))); })))));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.S.attendance = function (root) {
    root.appendChild(CB.title(T('Attendance'), T('Every school day')));
    CB.get('attendance/mine').then(function (d) {
      root.appendChild(h('div', {class: 'kpis'}, CB.kpi(T('Rate'), CB.pct(d.rate.rate), d.rate.days + ' ' + T('school days'), '#00AE91'), CB.kpi(T('Present'), d.rate.present, '', '#2D9D5B'), CB.kpi(T('Absent'), d.rate.absent, '', '#CC2256'), CB.kpi(T('Tardy'), d.rate.tardy, T('3 tardies = 1 absence'), '#F4B41D'), CB.kpi(T('Excused'), d.rate.excused, '', '#006FB8')));
      root.appendChild(K.card(T('Calendar'), h('div', {class: 'row'}, d.log.slice().reverse().map(function (x) { return h('span', {class: 'att ' + x.status, title: CB.day(x.day) + ' ' + CB.attLabel(x.status) + (x.note ? ' (' + x.note + ')' : ''), style: {width: '44px'}}, x.day.slice(8) + x.status); }))));
      root.appendChild(K.card(T('Log'), K.table({pageSize: 10, rows: d.log, cols: [{key: 'day', label: T('Date'), render: function (r) { return CB.dayLong(r.day); }}, {key: 'status', label: T('Status'), render: function (r) { return h('span', {class: 'att ' + r.status}, CB.attLabel(r.status)); }}, {key: 'note', label: T('Note')}]})));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.S.cards = function (root) {
    root.appendChild(CB.title(T('Report cards'), T('Shown after the school releases them')));
    Promise.all([CB.get('cards'), CB.get('home')]).then(function (r) {
      var cards = r[0], s = r[1].student;
      if (!cards.length) { root.appendChild(K.card('', CB.empty('award', T('No report cards released yet'), T('They appear here when the term is closed and released.')))); return; }
      cards.forEach(function (c) {
        var tbl = h('table', null, h('tr', null, h('th', null, T('Class')), h('th', null, T('Teacher')), h('th', null, T('Grade')), h('th', null, '%')), c.lines.map(function (x) { return h('tr', null, h('td', null, x.course), h('td', null, x.teacher), h('td', null, x.letter), h('td', null, CB.n(x.pct, 1))); }));
        root.appendChild(h('div', {class: 'reportcard', style: {marginBottom: '16px'}}, h('h2', null, s.name), h('p', {class: 'muted'}, c.term + ' \u00B7 ' + T('Grade') + ' ' + s.grade_level), tbl, h('div', {class: 'sumrow'}, h('b', null, 'GPA'), h('b', null, CB.n(c.gpa, 2))), h('div', {class: 'sumrow'}, h('b', null, T('Weighted GPA')), h('b', null, CB.n(c.weighted_gpa, 2))), c.honor ? h('p', null, h('span', {class: 'honor'}, K.icon('star', 14), T(c.honor === 'high' ? 'High honors' : 'Honor roll'))) : null));
      });
      root.appendChild(K.btn(T('Print'), 'soft', function () { window.print(); }, 'printer'));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.S.schedule = function (root) {
    root.appendChild(CB.title(T('Schedule'), T('Your day, period by period')));
    CB.get('schedule').then(function (rows) {
      root.appendChild(h('div', {class: 'sched'}, rows.map(function (p) { return h('a', {class: 'per', href: '#/' + base() + '/class/' + p.id, style: {'--cc': p.color, color: 'var(--ink)', textDecoration: 'none'}}, h('div', {class: 't'}, p.start_time, h('small', null, p.end_time)), h('div', null, h('b', null, p.course), h('small', null, p.teacher + ' \u00B7 ' + (p.room || ''))), h('span', {class: 'tag'}, p.period)); })));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.S.messages = function (root) {
    root.appendChild(CB.title(T('Messages'), T('Write to your teachers')));
    var side = CB.mode === 'p' ? 'guardian' : 'student', box = h('div');
    CB.get('teachers/mine').then(function (ts) {
      var sel = K.select(ts.map(function (t) { return [t.id, t.name + ' \u00B7 ' + T(t.department)]; }), ts[0] && ts[0].id, {onchange: draw});
      root.appendChild(h('div', {class: 'row', style: {marginBottom: '12px'}}, sel)); root.appendChild(box); draw();
      function draw() {
        K.clear(box);
        CB.get('thread', {teacher_id: sel.value}).then(function (ms) {
          var body = h('div', {class: 'thread'}, ms.length ? ms.map(function (m) { return h('div', {class: 'msg' + (m.sender !== 'teacher' ? ' mine' : '')}, m.body, h('small', null, (m.sender === 'teacher' ? T('Teacher') : m.sender === 'student' ? T('Student') : T('Parent')) + ' \u00B7 ' + CB.stamp(m.at))); }) : [h('p', {class: 'muted'}, T('No messages yet. Say hello.'))]);
          var inp = h('textarea', {rows: 2, placeholder: T('Write a message')});
          box.appendChild(K.card('', h('div', null, body, inp, h('div', {class: 'row', style: {marginTop: '8px'}}, K.btn(T('Send'), 'primary', function () { CB.post('message/send', {side: side, teacher_id: parseInt(sel.value, 10), body: inp.value}).then(draw).catch(K.fail); }, 'mail')))));
          body.scrollTop = body.scrollHeight; if (window.I18N) I18N.apply();
        });
      }
    }).catch(K.fail);
  };

  CB.S.conferences = function (root) {
    root.appendChild(CB.title(T('Conferences'), T('Book a 15-minute meeting with a teacher')));
    var mine = h('div'), book = h('div');
    root.appendChild(mine); root.appendChild(book);
    function loadMine() { K.clear(mine); CB.get('conference/mine').then(function (rows) { if (!rows.length) return; mine.appendChild(K.card(T('Your meetings'), h('div', {class: 'list'}, rows.map(function (c) { return h('div', {class: 'item'}, K.icon('clock', 18), h('div', {class: 'grow'}, h('b', null, c.teacher), h('small', null, CB.dayLong(c.day) + ' \u00B7 ' + c.slot)), K.btn(T('Cancel'), 'danger sm', function () { CB.post('conference/cancel', {id: c.id}).then(function () { loadMine(); drawBook(); }).catch(K.fail); })); })))); if (window.I18N) I18N.apply(); }); }
    var tsel, day, slots = h('div', {class: 'slots'}), pick = '';
    function drawSlots() {
      K.clear(slots); pick = '';
      CB.get('conference/slots', {teacher_id: tsel.value, day: day}).then(function (ss) { ss.forEach(function (s) { var b = h('button', {type: 'button', class: 'slot', disabled: !s.free, onclick: function () { K.$$('.slot', slots).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); pick = s.slot; }}, s.slot, h('small', null, s.free ? T('Free') : T('Taken'))); slots.appendChild(b); }); });
    }
    function drawBook() {
      K.clear(book);
      Promise.all([CB.get('teachers/mine'), CB.get('conference/days')]).then(function (r) {
        var ts = r[0], days = r[1]; day = days[0];
        tsel = K.select(ts.map(function (t) { return [t.id, t.name]; }), ts[0] && ts[0].id, {onchange: drawSlots});
        var note = K.input({placeholder: T('What would you like to talk about?')});
        book.appendChild(K.card(T('Book a meeting'), h('div', {class: 'stack'}, K.field(T('Teacher'), tsel), CB.chips(days.map(function (d) { return [d, CB.day(d)]; }), day, function (v) { day = v; drawSlots(); }), slots, K.field(T('Topic'), note),
          K.btn(T('Book'), 'primary', function () { if (!pick) { K.toast(T('Pick a time'), 'error'); return; } CB.post('conference/book', {teacher_id: parseInt(tsel.value, 10), day: day, slot: pick, note: note.value}).then(function () { K.toast(T('Meeting booked')); loadMine(); drawSlots(); }).catch(K.fail); }, 'check'))));
        drawSlots(); if (window.I18N) I18N.apply();
      });
    }
    loadMine(); drawBook();
  };
})();
