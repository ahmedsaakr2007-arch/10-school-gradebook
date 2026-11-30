/* ClassBook web app, part 3: students, the student file, attendance, conduct, messages, conferences and announcements. */
(function () {
  'use strict';
  var h = K.h, CB = window.CB, T = function (t) { return CB.T_(t); };

  /* ---------------------------------------------------------- students directory */
  CB.T.students = function (root) {
    var state = {q: '', grade_level: '', risk: ''};
    root.appendChild(CB.title(T('Students'), T('Find any student, open the file'), CB.isAdmin() ? K.btn(T('Register student'), 'primary', function () { CB.studentModal(); }, 'plus') : null));
    var q = K.input({type: 'search', placeholder: T('Search name, ID or homeroom'), oninput: function () { state.q = q.value; clearTimeout(CB.tm); CB.tm = setTimeout(draw, 250); }});
    var gl = K.select([['', T('All grades')]].concat([6, 7, 8, 9, 10, 11, 12].map(function (g) { return [g, T('Grade') + ' ' + g]; })), '', {onchange: function () { state.grade_level = gl.value; draw(); }});
    var rk = K.select([['', T('Everyone')], ['1', T('At risk only')]], '', {onchange: function () { state.risk = rk.value; draw(); }});
    root.appendChild(h('div', {class: 'row', style: {marginBottom: '12px'}}, q, gl, rk));
    var box = h('div'); root.appendChild(box);
    function draw() {
      K.clear(box);
      CB.get('students', state).then(function (rows) {
        box.appendChild(K.card(rows.length + ' ' + T('students'), K.table({pageSize: 14, rows: rows.map(function (s) { return {id: s.id, name: s.name, code: s.code, grade_level: s.grade_level, homeroom: s.homeroom, gpa: s.standing.weighted_gpa, att: s.standing.attendance, missing: s.standing.missing, s: s.standing}; }), onRow: function (r) { CB.go('t/student/' + r.id); }, cols: [
          {key: 'name', label: T('Student'), render: function (r) { return h('span', {class: 'row'}, K.avatar(r.name, 28), r.name); }}, {key: 'code', label: T('ID')}, {key: 'grade_level', label: T('Grade')}, {key: 'homeroom', label: T('Homeroom')},
          {key: 'gpa', label: T('GPA'), render: function (r) { return CB.n(r.gpa, 2); }}, {key: 'att', label: T('Attendance'), render: function (r) { return CB.pct(r.att); }}, {key: 'missing', label: T('Missing')}, {key: 's', label: T('Standing'), render: function (r) { return CB.standing(r.s); }}]})));
        if (window.I18N) I18N.apply();
      }).catch(K.fail);
    }
    draw();
  };
  CB.studentModal = function () {
    var f = {name: K.input(), birth: K.input({type: 'date', value: '2012-09-01'}), gl: K.select([6, 7, 8, 9, 10, 11, 12], 9), sex: K.select([['F', T('Female')], ['M', T('Male')]], 'F'), email: K.input({type: 'email'}), gn: K.input(), ge: K.input({type: 'email'}), gp: K.input()};
    var m = K.modal(T('Register student'), h('div', {class: 'form-grid'}, K.field(T('Full name'), f.name), K.field(T('Date of birth'), f.birth), K.field(T('Grade'), f.gl), K.field(T('Sex'), f.sex), K.field(T('Student email'), f.email), K.field(T('Guardian name'), f.gn), K.field(T('Guardian email'), f.ge), K.field(T('Guardian phone'), f.gp)),
      [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Register'), 'primary', function () { CB.post('student/save', {name: f.name.value, birth: f.birth.value, grade_level: parseInt(f.gl.value, 10), sex: f.sex.value, email: f.email.value, guardian_name: f.gn.value, guardian_email: f.ge.value, guardian_phone: f.gp.value}).then(function (id) { m.close(); K.toast(T('Student registered')); CB.go('t/student/' + id); }).catch(K.fail); })], {wide: true});
  };

  /* ---------------------------------------------------------- student file */
  CB.T.student = function (root) {
    var id = parseInt(CB.arg(2), 10) || 0;
    CB.get('student', {id: id}).then(function (p) {
      var s = p.student, st = p.standing;
      root.appendChild(CB.title(s.name, T('Grade') + ' ' + s.grade_level + ' \u00B7 ' + s.code + ' \u00B7 ' + T('Homeroom') + ' ' + s.homeroom, h('div', {class: 'row'}, CB.standing(st), h('a', {class: 'btn ghost', href: '#/t/students'}, K.icon('chevl', 16), T('Students')))));
      if (st.at_risk) st.reasons.forEach(function (r) { root.appendChild(h('div', {class: 'alert bad'}, K.icon('alert', 18), T(r.replace(/\d+/g, '#')) === r.replace(/\d+/g, '#') ? r : T(r))); });
      root.appendChild(h('div', {class: 'kpis'}, CB.kpi(T('GPA'), CB.n(st.gpa, 2), T('weighted') + ' ' + CB.n(st.weighted_gpa, 2), '#006FB8'), CB.kpi(T('Attendance'), CB.pct(p.attendance.rate), p.attendance.absent + ' ' + T('absences') + ', ' + p.attendance.tardy + ' ' + T('tardies'), '#00AE91'), CB.kpi(T('Missing work'), st.missing, '', '#F06A32'), CB.kpi(T('Courses'), st.courses, '', '#8952A1'), CB.kpi(T('Age'), s.age, s.advisor ? T('Advisor') + ': ' + s.advisor : '', '#F4B41D')));
      var left = h('div', {class: 'stack'}), right = h('div', {class: 'stack'});
      left.appendChild(K.card(T('Classes this term'), h('div', {class: 'coursegrid'}, p.courses.map(function (c) { return h('a', {class: 'coursecard', href: '#/t/gradebook/' + c.section_id, style: {'--cc': c.color}}, h('div', {class: 'top'}, h('div', {class: 'grow'}, h('h3', null, c.course), h('small', null, c.teacher + ' \u00B7 ' + c.period)), CB.gp(c.letter)), CB.cbar(c.pct, c.color), c.missing ? K.badge(c.missing + ' ' + T('missing'), 'warn') : null); }))));
      if (p.history.length) left.appendChild(K.card(T('GPA by term'), K.bars(p.history.map(function (x) { return {label: x.term.replace('Quarter ', 'Q'), value: x.weighted_gpa, color: 'var(--accent)'}; }))));
      left.appendChild(K.card(T('Conduct'), p.incidents.length ? h('div', {class: 'list'}, p.incidents.slice(0, 6).map(function (i) { return h('div', {class: 'item'}, K.badge(T(i.kind), i.kind === 'praise' ? 'ok' : i.kind === 'major' ? 'bad' : 'warn'), h('div', {class: 'grow'}, h('b', null, i.title), h('small', null, CB.day(i.day) + ' \u00B7 ' + (i.teacher || ''))), h('b', null, (i.points > 0 ? '+' : '') + i.points)); })) : h('p', {class: 'muted'}, T('Nothing recorded')), K.btn(T('Add note'), 'soft', function () { CB.incidentModal(s.id); }, 'plus')));
      right.appendChild(K.card(T('Student details'), h('div', null, [[T('Email'), s.email], [T('Phone'), s.phone], [T('Address'), s.address], [T('Status'), T(s.status)]].map(function (x) { return h('div', {class: 'sumrow'}, h('span', null, x[0]), h('b', null, x[1])); }))));
      right.appendChild(K.card(T('Parents and guardians'), h('div', {class: 'list'}, s.guardians.map(function (g) { return h('div', {class: 'item'}, K.avatar(g.name, 32), h('div', {class: 'grow'}, h('b', null, g.name), h('small', null, T(g.relation) + ' \u00B7 ' + g.email + ' \u00B7 ' + g.phone)), g.primary_contact ? K.badge(T('Primary'), 'info') : null); }))));
      right.appendChild(K.card(T('Due soon'), p.upcoming.length ? h('div', {class: 'list'}, p.upcoming.slice(0, 5).map(function (a) { return h('div', {class: 'item'}, h('span', {class: 'dot', style: {background: a.color}}), h('div', {class: 'grow'}, h('b', null, a.title), h('small', null, a.course)), h('small', null, CB.dm(a.due_day))); })) : h('p', {class: 'muted'}, T('Nothing due in the next 10 days'))));
      right.appendChild(K.card(T('Report cards'), p.cards.length ? h('div', {class: 'list'}, p.cards.map(function (c) { return h('div', {class: 'item'}, K.icon('award', 18), h('div', {class: 'grow'}, h('b', null, c.term), h('small', null, 'GPA ' + CB.n(c.weighted_gpa, 2))), c.honor ? h('span', {class: 'honor'}, T(c.honor === 'high' ? 'High honors' : 'Honor roll')) : null, K.btn(T('Open'), 'soft sm', function () { CB.cardModal(s, c); })); })) : h('p', {class: 'muted'}, T('No report cards yet'))));
      root.appendChild(h('div', {class: 'grid cols-main'}, left, right));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };
  CB.incidentModal = function (sid) {
    var kind = K.select([['praise', T('Praise')], ['minor', T('Minor concern')], ['major', T('Major concern')]], 'praise'), title = K.input(), detail = h('textarea', {rows: 3});
    var m = K.modal(T('Add conduct note'), h('div', {class: 'form-grid'}, K.field(T('Type'), kind), K.field(T('Short title'), title), K.field(T('Details'), detail)), [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Save'), 'primary', function () { CB.post('incident/add', {student_id: sid, kind: kind.value, title: title.value, detail: detail.value}).then(function () { m.close(); CB.done(T('Saved')); }).catch(K.fail); })]);
  };
  CB.cardModal = function (s, c) {
    var tbl = h('table', null, h('tr', null, h('th', null, T('Class')), h('th', null, T('Teacher')), h('th', null, T('Grade')), h('th', null, '%')), c.lines.map(function (x) { return h('tr', null, h('td', null, x.course), h('td', null, x.teacher), h('td', null, x.letter), h('td', null, CB.n(x.pct, 1))); }));
    var m = K.modal(T('Report card'), h('div', {class: 'reportcard'}, h('h2', null, s.name), h('p', {class: 'muted'}, c.term + ' \u00B7 ' + T('Grade') + ' ' + s.grade_level), tbl, h('div', {class: 'sumrow'}, h('b', null, 'GPA'), h('b', null, CB.n(c.gpa, 2))), h('div', {class: 'sumrow'}, h('b', null, T('Weighted GPA')), h('b', null, CB.n(c.weighted_gpa, 2))), c.honor ? h('p', null, h('span', {class: 'honor'}, T(c.honor === 'high' ? 'High honors' : 'Honor roll'))) : null),
      [K.btn(T('Print'), 'soft', function () { window.print(); }, 'printer'), K.btn(T('Close'), 'ghost', function () { m.close(); })], {wide: true});
  };

  /* ---------------------------------------------------------- attendance */
  CB.T.attendance = function (root) {
    var day = K.today(), gl = '';
    root.appendChild(CB.title(T('Attendance'), T('P present, T tardy, A absent, E excused. Three tardies count as one absence.')));
    var box = h('div');
    var dayIn = K.input({type: 'date', value: day, max: K.today(), onchange: function () { day = dayIn.value; draw(); }});
    var glSel = K.select([['', T('All grades')]].concat([6, 7, 8, 9, 10, 11, 12].map(function (g) { return [g, T('Grade') + ' ' + g]; })), '', {onchange: function () { gl = glSel.value; draw(); }});
    root.appendChild(h('div', {class: 'row', style: {marginBottom: '12px'}}, dayIn, glSel, K.btn(T('Mark everyone unmarked as present'), 'soft', function () { CB.post('attendance/markall', {day: day, grade_level: gl ? parseInt(gl, 10) : 0, status: 'P'}).then(function (n) { CB.done(n + ' ' + T('students marked')); }).catch(K.fail); }, 'check')));
    root.appendChild(box);
    function draw() {
      K.clear(box);
      Promise.all([CB.get('roster', {day: day, grade_level: gl}), CB.get('attendance/summary', {day: day})]).then(function (res) {
        var rows = res[0], sm = res[1];
        box.appendChild(h('div', {class: 'kpis'}, CB.kpi(T('Present'), sm.present, '', '#2D9D5B'), CB.kpi(T('Absent'), sm.absent, '', '#CC2256'), CB.kpi(T('Tardy'), sm.tardy, '', '#F4B41D'), CB.kpi(T('Excused'), sm.excused, '', '#006FB8'), CB.kpi(T('Unmarked'), sm.unmarked, '', '#8F9FA6')));
        box.appendChild(K.card(rows.length + ' ' + T('students'), h('div', {class: 'list'}, rows.map(function (r) {
          var bs = h('div', {class: 'row'});
          ['P', 'T', 'A', 'E'].forEach(function (c) { var b = h('button', {type: 'button', class: 'att ' + c + (r.status === c ? ' sel' : ''), title: CB.attLabel(c), onclick: function () { CB.post('attendance/mark', {student_id: r.id, day: day, status: c}).then(function () { r.status = c; K.$$('button', bs).forEach(function (x) { x.classList.remove('sel'); }); b.classList.add('sel'); }).catch(K.fail); }}, c); bs.appendChild(b); });
          return h('div', {class: 'item'}, K.avatar(r.name, 30), h('div', {class: 'grow'}, h('b', null, r.name), h('small', null, T('Grade') + ' ' + r.grade_level + ' \u00B7 ' + r.homeroom)), bs); }))));
        if (window.I18N) I18N.apply();
      }).catch(K.fail);
    }
    CB.get('attendance/summary').then(function (sm) { day = sm.day; dayIn.value = day; draw(); });
  };

  /* ---------------------------------------------------------- conduct */
  CB.T.conduct = function (root) {
    root.appendChild(CB.title(T('Conduct'), T('Praise and concerns across the school'), K.btn(T('Add note'), 'primary', function () { CB.get('students', {}).then(function (all) { var sel = K.select(all.map(function (s) { return [s.id, s.name + ' (' + s.grade_level + ')']; }), all[0].id); var m = K.modal(T('Who is this about?'), K.field(T('Student'), sel), [K.btn(T('Next'), 'primary', function () { m.close(); CB.incidentModal(parseInt(sel.value, 10)); })]); }); }, 'plus')));
    var kind = '', box = h('div');
    root.appendChild(CB.chips([['', T('All')], ['praise', T('Praise')], ['minor', T('Minor')], ['major', T('Major')]], '', function (v) { kind = v; draw(); })); root.appendChild(box);
    function draw() { K.clear(box); CB.get('incidents', {kind: kind}).then(function (rows) { box.appendChild(K.card('', K.table({pageSize: 12, rows: rows, onRow: function (r) { CB.go('t/student/' + r.student_id); }, cols: [{key: 'day', label: T('Date'), render: function (r) { return CB.day(r.day); }}, {key: 'student', label: T('Student')}, {key: 'kind', label: T('Type'), render: function (r) { return K.badge(T(r.kind), r.kind === 'praise' ? 'ok' : r.kind === 'major' ? 'bad' : 'warn'); }}, {key: 'title', label: T('Note')}, {key: 'teacher', label: T('Teacher')}, {key: 'points', label: T('Points')}]}))); if (window.I18N) I18N.apply(); }).catch(K.fail); }
    draw();
  };

  /* ---------------------------------------------------------- messages */
  CB.T.messages = function (root) {
    var open = parseInt(CB.arg(2), 10) || 0;
    root.appendChild(CB.title(T('Messages'), T('Talk with students and their families')));
    var wrap = h('div', {class: 'cols2'}), list = h('div'), pane = h('div'); wrap.appendChild(list); wrap.appendChild(pane); root.appendChild(wrap);
    function loadList() { K.clear(list); CB.get('inbox').then(function (rows) { list.appendChild(K.card(T('Conversations'), rows.length ? h('div', {class: 'list'}, rows.map(function (m) { return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { show(m.student_id, m.student); }}, K.avatar(m.student, 32), h('div', {class: 'grow'}, h('b', null, m.student), h('small', null, m.last.slice(0, 70))), m.unread ? K.badge(m.unread, 'bad') : null); })) : h('p', {class: 'muted'}, T('No messages yet'))));
      if (open && !pane.firstChild) { var f = rows.filter(function (x) { return x.student_id === open; })[0]; if (f) show(f.student_id, f.student); } if (window.I18N) I18N.apply(); }).catch(K.fail); }
    function show(sid, name) {
      K.clear(pane);
      CB.get('thread/teacher', {student_id: sid}).then(function (ms) {
        var body = h('div', {class: 'thread'}, ms.map(function (m) { return h('div', {class: 'msg' + (m.sender === 'teacher' ? ' mine' : '')}, m.body, h('small', null, (m.sender === 'teacher' ? T('You') : m.sender === 'student' ? T('Student') : T('Parent')) + ' \u00B7 ' + CB.stamp(m.at))); }));
        var inp = h('textarea', {rows: 2, placeholder: T('Write a message')});
        pane.appendChild(K.card(name, h('div', null, body, inp, h('div', {class: 'row', style: {marginTop: '8px'}}, K.btn(T('Send'), 'primary', function () { CB.post('message/send', {side: 'teacher', student_id: sid, body: inp.value}).then(function () { show(sid, name); loadList(); }).catch(K.fail); }, 'mail'), h('a', {class: 'btn ghost', href: '#/t/student/' + sid}, T('Open student file')))), null));
        body.scrollTop = body.scrollHeight; if (window.I18N) I18N.apply();
      });
    }
    loadList();
  };

  /* ---------------------------------------------------------- conferences */
  CB.T.conferences = function (root) {
    root.appendChild(CB.title(T('Conferences'), T('Parent-teacher meetings booked with you')));
    CB.get('conference/teacher').then(function (rows) {
      root.appendChild(K.card(T('Upcoming'), rows.length ? K.table({pageSize: 10, rows: rows, cols: [{key: 'day', label: T('Day'), render: function (r) { return CB.dayLong(r.day); }}, {key: 'slot', label: T('Time')}, {key: 'student', label: T('Student')}, {key: 'note', label: T('Topic')}]}) : CB.empty('clock', T('No conferences booked'), T('Families can book a 15-minute slot from the parent portal.'))));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- announcements */
  CB.T.announce = function (root) {
    root.appendChild(CB.title(T('Announcements'), T('Post to a class or to the whole school')));
    var box = h('div');
    CB.get('sections', {term_id: ''}).then(function (secs) {
      var cur = secs.filter(function (s) { return !s.term_closed; }), sel = K.select([[0, T('Whole school')]].concat(cur.map(function (s) { return [s.id, s.course + ' ' + s.name.split(' - ').pop()]; })), 0), t = K.input(), b = h('textarea', {rows: 3});
      root.appendChild(K.card(T('New announcement'), h('div', {class: 'form-grid'}, K.field(T('To'), sel), K.field(T('Title'), t), K.field(T('Message'), b), K.btn(T('Post'), 'primary', function () { CB.post('announce', {section_id: parseInt(sel.value, 10), title: t.value, body: b.value}).then(function () { CB.done(T('Posted')); }).catch(K.fail); }, 'megaphone'))));
      root.appendChild(box);
      CB.get('announcements/all').then(function (rows) { box.appendChild(K.card(T('Recent'), h('div', {class: 'list'}, rows.map(function (a) { return h('div', {class: 'item'}, K.icon('megaphone', 18), h('div', {class: 'grow'}, h('b', null, a.title), h('small', null, a.body)), h('small', null, (a.course || T('Whole school')) + ' \u00B7 ' + CB.dm(a.at))); })))); if (window.I18N) I18N.apply(); });
    });
  };
})();
