/* ClassBook web app, part 4: the school office (dashboard, enrolment, master schedule, terms, reports, honor roll, settings, activity). */
(function () {
  'use strict';
  var h = K.h, CB = window.CB, T = function (t) { return CB.T_(t); };
  var PAL = ['#006FB8', '#00B6EF', '#00AE91', '#73C26F', '#F4B41D', '#F06A32', '#CC2256', '#8952A1'];

  CB.T.dashboard = function (root) {
    CB.get('dashboard').then(function (d) {
      root.appendChild(CB.title(T('School dashboard'), CB.dayLong(K.today()) + ' \u00B7 ' + d.term.name + ' \u00B7 ' + d.term_days_left + ' ' + T('days left'), h('div', {class: 'row'}, h('a', {class: 'btn primary', href: '#/t/terms'}, K.icon('award', 16), T('Terms and report cards')), h('a', {class: 'btn ghost', href: '#/t/reports'}, K.icon('list', 16), T('Reports')))));
      var a = d.attendance, tot = a.present + a.absent + a.tardy + a.excused;
      root.appendChild(h('div', {class: 'kpis'}, CB.kpi(T('Active students'), d.students, d.by_grade.length + ' ' + T('grades'), '#006FB8'), CB.kpi(T('Teachers'), d.teachers, d.sections + ' ' + T('classes this term'), '#00B6EF'), CB.kpi(T('Average GPA'), CB.n(d.avg_gpa, 2), T('weighted'), '#00AE91'),
        CB.kpi(T('At risk'), d.at_risk_total, T('students'), '#CC2256', d.at_risk_total ? 'down' : ''), CB.kpi(T('Honor roll'), d.honor_total, '', '#F4B41D'), CB.kpi(T('Present on') + ' ' + CB.dm(a.day), tot ? CB.n(100 * (a.present + a.tardy + a.excused) / tot, 1) + '%' : '-', a.absent + ' ' + T('absent') + ', ' + a.unmarked + ' ' + T('unmarked'), '#8952A1')));
      var left = h('div', {class: 'stack'}), right = h('div', {class: 'stack'});
      left.appendChild(K.card(T('Attendance rate, last two weeks'), K.line(d.attendance_trend.filter(function (x) { return x.rate !== null; }).map(function (x) { return {label: x.day.slice(8), value: x.rate}; }))));
      left.appendChild(K.card(T('Grade distribution (all classes)'), CB.barRows(d.distribution.map(function (x) { return {label: x.letter, value: x.n, color: CB.letterColor(x.letter)}; }))));
      left.appendChild(K.card(T('Students at risk'), d.at_risk.length ? K.table({pageSize: 8, rows: d.at_risk.map(function (s) { return {id: s.id, name: s.name, grade_level: s.grade_level, gpa: s.standing.weighted_gpa, reason: s.standing.reasons[0] || ''}; }), onRow: function (r) { CB.go('t/student/' + r.id); }, cols: [{key: 'name', label: T('Student')}, {key: 'grade_level', label: T('Grade')}, {key: 'gpa', label: T('GPA'), render: function (r) { return CB.n(r.gpa, 2); }}, {key: 'reason', label: T('Why'), render: function (r) { return r.reason; }}]}) : h('p', {class: 'muted'}, T('Nobody is at risk')), h('a', {class: 'btn soft sm', href: '#/t/students'}, T('Open students'))));
      right.appendChild(K.card(T('Students by grade'), K.donut(d.by_grade.map(function (x, i) { return {label: T('Grade') + ' ' + x.grade, value: x.n, color: PAL[i % PAL.length]}; }), {center: d.students}), K.legend(d.by_grade.map(function (x, i) { return {label: T('Grade') + ' ' + x.grade, value: x.n, color: PAL[i % PAL.length]}; }))));
      right.appendChild(K.card(T('Announcements'), h('div', {class: 'list'}, d.announcements.map(function (x) { return h('div', {class: 'item'}, K.icon('megaphone', 18), h('div', {class: 'grow'}, h('b', null, x.title), h('small', null, x.author + ' \u00B7 ' + CB.dm(x.at)))); }))));
      right.appendChild(K.card(T('Recent conduct'), h('div', {class: 'list'}, d.incidents.map(function (i) { return h('div', {class: 'item'}, K.badge(T(i.kind), i.kind === 'praise' ? 'ok' : i.kind === 'major' ? 'bad' : 'warn'), h('div', {class: 'grow'}, h('b', null, i.student), h('small', null, i.title))); }))));
      root.appendChild(h('div', {class: 'grid cols-main'}, left, right));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.T.enrol = function (root) {
    root.appendChild(CB.title(T('Enrolment'), T('Put a student into a class. Full classes and period clashes are blocked.')));
    var box = h('div'), sel;
    CB.get('students', {status: 'active'}).then(function (all) {
      sel = K.select(all.map(function (s) { return [s.id, s.name + ' \u00B7 ' + T('Grade') + ' ' + s.grade_level]; }), all[0].id, {onchange: draw});
      root.appendChild(h('div', {class: 'row', style: {marginBottom: '12px'}}, sel)); root.appendChild(box); draw();
    });
    function draw() {
      K.clear(box);
      CB.get('open-sections', {student_id: sel.value}).then(function (rows) {
        box.appendChild(K.card(T('Classes this term near this grade'), K.table({pageSize: 12, rows: rows.map(function (s) { return {id: s.id, course: s.course, name: s.name.split(' - ').pop(), teacher: s.teacher, period: s.period, seats: s.seats, enrolled: s.enrolled}; }), cols: [
          {key: 'course', label: T('Class')}, {key: 'name', label: T('Section')}, {key: 'teacher', label: T('Teacher')}, {key: 'period', label: T('Period')}, {key: 'seats', label: T('Open seats'), render: function (r) { return r.seats > 0 ? r.seats : K.badge(T('Full'), 'bad'); }},
          {key: 'enrolled', label: '', render: function (r) { return r.enrolled ? K.btn(T('Drop'), 'danger sm', function () { CB.post('drop', {student_id: parseInt(sel.value, 10), section_id: r.id}).then(function () { CB.done(T('Dropped')); }).catch(K.fail); }) : K.btn(T('Enrol'), 'primary sm', function () { CB.post('enroll', {student_id: parseInt(sel.value, 10), section_id: r.id}).then(function () { CB.done(T('Enrolled')); }).catch(K.fail); }); }}]})));
        if (window.I18N) I18N.apply();
      }).catch(K.fail);
    }
  };

  CB.T.schedule = function (root) {
    root.appendChild(CB.title(T('Master schedule'), T('Every class by period')));
    CB.get('schedule/master').then(function (m) {
      var by = {}; m.sections.forEach(function (s) { (by[s.period_id] = by[s.period_id] || []).push(s); });
      m.periods.forEach(function (p) { var list = by[p.id] || [];
        root.appendChild(K.card(p.name + ' \u00B7 ' + p.start_time + '-' + p.end_time, h('div', {class: 'coursegrid'}, list.map(function (s) { return h('a', {class: 'coursecard', href: '#/t/gradebook/' + s.id, style: {'--cc': s.color}}, h('h3', null, s.course), h('small', null, s.teacher + ' \u00B7 ' + (s.room || '') + ' \u00B7 ' + s.students + '/' + s.capacity), CB.cbar(s.average, s.color)); })))); });
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.T.terms = function (root) {
    root.appendChild(CB.title(T('Terms and report cards'), T('Close a term to freeze its grades and build report cards. Release them when you are ready.')));
    CB.get('terms').then(function (rows) {
      rows.forEach(function (t) {
        var acts = h('div', {class: 'row'});
        if (!t.closed) acts.appendChild(K.btn(T('Close term and build report cards'), 'primary', function () { K.confirm(T('Close') + ' ' + t.name + '?', T('Grades of this term can no longer change.'), T('Close term'), function () { CB.post('term/close', {id: t.id}).then(function (r) { CB.done(r.cards + ' ' + T('report cards built')); }).catch(K.fail); }, true); }, 'check'));
        else {
          acts.appendChild(K.btn(T('Rebuild cards'), 'ghost', function () { CB.post('cards/build', {id: t.id}).then(function (n) { CB.done(n + ' ' + T('report cards built')); }).catch(K.fail); }));
          if (t.released < t.cards) acts.appendChild(K.btn(T('Release to students and parents'), 'primary', function () { CB.post('term/release', {id: t.id}).then(function (n) { CB.done(n + ' ' + T('report cards released')); }).catch(K.fail); }, 'mail'));
        }
        root.appendChild(K.card(t.name, h('div', {class: 'stack'}, h('div', {class: 'row'}, K.badge(t.closed ? T('Closed') : T('Open'), t.closed ? 'ok' : 'info'), h('span', {class: 'muted'}, CB.dm(t.start_day) + ' \u2192 ' + CB.dm(t.end_day))), h('div', {class: 'sumrow'}, h('span', null, T('Classes')), h('b', null, t.sections)), h('div', {class: 'sumrow'}, h('span', null, T('Report cards')), h('b', null, t.cards + ' (' + t.released + ' ' + T('released') + ')')), acts)));
      });
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.T.reports = function (root) {
    root.appendChild(CB.title(T('Reports'), T('Where grades and attendance stand this term')));
    CB.get('reports').then(function (r) {
      root.appendChild(h('div', {class: 'cols2'},
        K.card(T('Average by subject'), CB.barRows(r.subjects.map(function (x, i) { return {label: T(x.name), value: x.average, color: PAL[i % PAL.length]}; }), null, function (v) { return CB.n(v, 1) + '%'; })),
        K.card(T('Weighted GPA by grade'), K.bars(r.gpa_by_grade.map(function (x) { return {label: String(x.grade), value: x.gpa, color: 'var(--accent)'}; }))),
        K.card(T('Average by teacher'), CB.barRows(r.teachers.map(function (x, i) { return {label: x.name, value: x.average, color: PAL[i % PAL.length]}; }).slice(0, 14), null, function (v) { return CB.n(v, 1) + '%'; })),
        K.card(T('Most absences'), K.table({pageSize: 8, rows: r.absences, onRow: function (x) { CB.go('t/student/' + x.id); }, cols: [{key: 'name', label: T('Student')}, {key: 'grade_level', label: T('Grade')}, {key: 'absent', label: T('Absent')}, {key: 'tardy', label: T('Tardy')}]}))));
      root.appendChild(K.card(T('Every class'), K.table({pageSize: 12, search: true, rows: r.courses, onRow: function (x) { CB.go('t/gradebook/' + x.section_id); }, cols: [{key: 'course', label: T('Class')}, {key: 'teacher', label: T('Teacher')}, {key: 'period', label: T('Period')}, {key: 'students', label: T('Students')}, {key: 'average', label: T('Average'), render: function (x) { return CB.pct(x.average); }}, {key: 'failing', label: T('Failing')}]}),
        K.btn(T('Export'), 'soft sm', function () { K.csv('classes.csv', [{key: 'course', label: 'Class'}, {key: 'teacher', label: 'Teacher'}, {key: 'period', label: 'Period'}, {key: 'students', label: 'Students'}, {key: 'average', label: 'Average'}, {key: 'failing', label: 'Failing'}], r.courses); }, 'download')));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.T.honor = function (root) {
    root.appendChild(CB.title(T('Honor roll'), T('GPA 3.5 or more with no grade below C. High honors from 3.8.')));
    CB.get('honor').then(function (rows) {
      root.appendChild(K.card(rows.length + ' ' + T('students'), rows.length ? K.table({pageSize: 15, search: true, rows: rows, onRow: function (x) { CB.go('t/student/' + x.id); }, cols: [{key: 'name', label: T('Student')}, {key: 'grade_level', label: T('Grade')}, {key: 'gpa', label: 'GPA', render: function (x) { return CB.n(x.gpa, 2); }}, {key: 'weighted_gpa', label: T('Weighted GPA'), render: function (x) { return CB.n(x.weighted_gpa, 2); }}, {key: 'honor', label: '', render: function (x) { return h('span', {class: 'honor'}, K.icon('star', 14), T(x.honor === 'high' ? 'High honors' : 'Honor roll')); }}]}) : CB.empty('star', T('No honor roll yet'), T('Close a term to build report cards.'))));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.T.settings = function (root) {
    root.appendChild(CB.title(T('Settings'), T('School name and the grade scale')));
    CB.get('settings').then(function (d) {
      var s = d.settings, name = K.input({value: s.school_name}), pen = K.input({type: 'number', value: s.default_late_penalty}), cap = K.input({type: 'number', value: s.default_late_cap}), risk = K.input({type: 'number', value: s.at_risk_pct});
      root.appendChild(K.card(T('School'), h('div', {class: 'form-grid'}, K.field(T('School name'), name), K.field(T('Default late penalty per day %'), pen), K.field(T('Late penalty cap %'), cap), K.field(T('At risk below %'), risk), K.btn(T('Save'), 'primary', function () { CB.post('settings/save', {school_name: name.value, default_late_penalty: pen.value, default_late_cap: cap.value, at_risk_pct: risk.value}).then(function () { CB.cache = null; CB.done(T('Saved')); }).catch(K.fail); }))));
      var ins = d.scale.map(function (x) { return {letter: x.letter, el: K.input({type: 'number', value: x.min_pct, style: {width: '90px'}})}; });
      root.appendChild(K.card(T('Grade scale'), h('div', {class: 'stack'}, h('div', {class: 'scalebar'}, d.scale.slice().reverse().map(function (x) { return h('span', {style: {flex: String(Math.max(100 - x.min_pct, 8)), background: CB.letterColor(x.letter), color: x.letter === 'C' ? '#2A1D00' : '#FFFFFF'}}, x.letter); })),
        h('div', {class: 'row'}, ins.map(function (i) { return K.field(i.letter + ' \u2265 %', i.el); })), K.btn(T('Save scale'), 'primary', function () { CB.post('scale/save', {rows: ins.map(function (i) { return {letter: i.letter, min_pct: parseFloat(i.el.value)}; })}).then(function () { CB.cache = null; CB.done(T('Saved')); }).catch(K.fail); }))));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.T.activity = function (root) {
    root.appendChild(CB.title(T('Activity log'), T('Who changed what')));
    CB.get('activity').then(function (rows) { root.appendChild(K.card('', K.table({pageSize: 15, search: true, rows: rows, cols: [{key: 'at', label: T('When'), render: function (r) { return CB.stamp(r.at); }}, {key: 'actor', label: T('Who')}, {key: 'action', label: T('Action')}, {key: 'detail', label: T('Detail')}]}))); if (window.I18N) I18N.apply(); }).catch(K.fail);
  };
})();
