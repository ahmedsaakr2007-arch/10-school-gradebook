/* ClassBook web app, part 2: the teacher console (today, classes, the scoresheet, assignments, mastery). */
(function () {
  'use strict';
  var h = K.h, CB = window.CB, T = function (t) { return CB.T_(t); };

  /* ---------------------------------------------------------- today */
  CB.T.home = function (root) {
    CB.get('teacher/home').then(function (d) {
      var secs = d.sections, students = secs.reduce(function (a, s) { return a + s.students; }, 0), togo = d.togo_total;
      root.appendChild(CB.title(T('Good day') + ', ' + d.teacher.name.split(' ').slice(-1)[0], CB.dayLong(K.today()) + ' \u00B7 ' + d.term.name, h('div', {class: 'row'}, h('a', {class: 'btn primary', href: '#/t/classes'}, K.icon('sheet', 16), T('Open gradebook')), h('a', {class: 'btn ghost', href: '#/t/attendance'}, K.icon('calendar', 16), T('Take attendance')))));
      root.appendChild(h('div', {class: 'kpis'}, CB.kpi(T('My classes'), secs.length, d.term.name, '#006FB8'), CB.kpi(T('Students'), students, '', '#00B6EF'), CB.kpi(T('Scores to enter'), togo, d.queue_total + ' ' + T('assignments waiting'), '#F06A32', togo ? 'down' : ''), CB.kpi(T('Need attention'), d.risk.map(function (r) { return r.student_id; }).filter(function (v, i, arr) { return arr.indexOf(v) === i; }).length, T('Below 70% or missing work'), '#CC2256'), CB.kpi(T('Unread messages'), d.unread, '', '#8952A1')));
      var left = h('div', {class: 'stack'}), right = h('div', {class: 'stack'});
      left.appendChild(K.card(T('To grade'), d.queue.length ? h('div', {class: 'list'}, d.queue.map(function (q) {
        return h('a', {class: 'item', href: '#/t/gradebook/' + q.section_id}, h('span', {class: 'dot', style: {background: q.color}}), h('div', {class: 'grow'}, h('b', null, q.title), h('small', null, q.course + ' \u00B7 ' + T('due') + ' ' + CB.dm(q.due_day))), CB.cbar(100 * q.graded / q.total, q.color), K.badge(q.graded + '/' + q.total, q.graded ? 'info' : 'warn')); })) : CB.empty('check', T('All caught up'), T('Every due assignment has scores.'))));
      left.appendChild(K.card(T('Students who need attention'), d.risk.length ? K.table({pageSize: 6, rows: d.risk, onRow: function (r) { CB.go('t/student/' + r.student_id); }, cols: [{key: 'student', label: T('Student')}, {key: 'course', label: T('Class')}, {key: 'pct', label: T('Grade'), render: function (r) { return h('span', {class: 'row'}, CB.gp(r.letter), CB.pct(r.pct)); }}, {key: 'missing', label: T('Missing')}]}) : h('p', {class: 'muted'}, T('Nobody is below 70% right now.'))));
      right.appendChild(K.card(T('Today\u2019s schedule'), h('div', {class: 'sched'}, d.schedule.map(function (p) {
        return h('a', {class: 'per', href: '#/t/gradebook/' + p.id, style: {'--cc': p.color, color: 'var(--ink)', textDecoration: 'none'}}, h('div', {class: 't'}, p.period.replace('Period ', 'P'), h('small', null, p.start_time)), h('div', null, h('b', null, p.course), h('small', null, p.room || '')), K.icon('chevr', 16)); }))));
      right.appendChild(K.card(T('Messages'), d.inbox.length ? h('div', {class: 'list'}, d.inbox.map(function (m) { return h('a', {class: 'item', href: '#/t/messages/' + m.student_id}, K.avatar(m.student, 32), h('div', {class: 'grow'}, h('b', null, m.student), h('small', null, m.last.slice(0, 60))), m.unread ? K.badge(m.unread, 'bad') : null); })) : h('p', {class: 'muted'}, T('No messages'))));
      right.appendChild(K.card(T('Conferences'), d.conferences.length ? h('div', {class: 'list'}, d.conferences.map(function (c) { return h('div', {class: 'item'}, K.icon('clock', 18), h('div', {class: 'grow'}, h('b', null, c.student), h('small', null, CB.day(c.day) + ' \u00B7 ' + c.slot)), K.badge(T('Booked'), 'info')); })) : h('p', {class: 'muted'}, T('No conferences booked'))));
      root.appendChild(h('div', {class: 'grid cols-main'}, left, right));
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- my classes */
  CB.T.classes = function (root) {
    var all = false, term = 0;
    root.appendChild(CB.title(T('My classes'), T('Pick a class to open its scoresheet')));
    var box = h('div');
    CB.lookups().then(function (l) {
      var bar = h('div', {class: 'row', style: {marginBottom: '14px'}}, CB.chips(l.terms.map(function (t) { return [t.id, t.name + (t.closed ? ' (' + T('closed') + ')' : '')]; }), l.current_term.id, function (v) { term = v; draw(); }));
      term = l.current_term.id;
      if (CB.isAdmin()) bar.appendChild(h('label', {class: 'row'}, h('input', {type: 'checkbox', onchange: function (e) { all = e.target.checked; draw(); }}), T('Show every teacher')));
      root.appendChild(bar); root.appendChild(box); draw();
    });
    function draw() {
      K.clear(box);
      CB.get('sections', {all: all ? 1 : '', term_id: term}).then(function (rows) {
        if (!rows.length) { box.appendChild(CB.empty('book', T('No classes'), T('Nothing is scheduled in this term.'))); return; }
        box.appendChild(h('div', {class: 'coursegrid'}, rows.map(function (s) {
          return h('a', {class: 'coursecard', href: '#/t/gradebook/' + s.id, style: {'--cc': s.color}},
            h('div', {class: 'top'}, h('div', {class: 'grow'}, h('h3', null, s.course), h('small', null, s.name.split(' - ').pop() + ' \u00B7 ' + s.period + ' \u00B7 ' + (s.room || '') + (all ? ' \u00B7 ' + s.teacher : ''))), CB.gp(CB.cacheLetter(s.average))),
            h('div', {class: 'sumrow'}, h('span', null, T('Class average')), h('b', null, CB.pct(s.average))),
            h('div', {class: 'sumrow'}, h('span', null, T('Students')), h('b', null, s.students)),
            s.failing ? h('div', {class: 'sumrow'}, h('span', null, T('Failing')), K.badge(s.failing, 'bad')) : null,
            s.to_grade ? h('div', {class: 'sumrow'}, h('span', null, T('Scores to enter')), K.badge(s.to_grade, 'warn')) : null); })));
        if (window.I18N) I18N.apply();
      }).catch(K.fail);
    }
  };
  CB.cacheLetter = function (p) { if (p === null || p === undefined) return '-'; var sc = (CB.cache && CB.cache.scale) || []; for (var i = 0; i < sc.length; i++) if (p + 1e-9 >= sc[i].min_pct) return sc[i].letter; return 'F'; };

  /* ---------------------------------------------------------- the scoresheet */
  function parseEntry(txt, a) {
    var t = txt.trim().toLowerCase();
    if (t === '') return {clear: true};
    if (t === 'm') return {flag: 'missing'};
    if (t === 'x') return {flag: 'exempt'};
    if (t === 'i') return {flag: 'incomplete'};
    if (t === 'a') return {flag: 'absent'};
    var late = t.match(/^(\d+(\.\d+)?)\s*l(\d+)$/);
    if (late) return {points: parseFloat(late[1]), flag: 'late', days_late: parseInt(late[3], 10)};
    if (/^\d+(\.\d+)?%$/.test(t)) return {points: Math.round(a.points * parseFloat(t) / 100 * 100) / 100};
    if (/^\d+(\.\d+)?$/.test(t)) return {points: parseFloat(t)};
    return null;
  }
  CB.T.gradebook = function (root) {
    var sid = parseInt(CB.arg(2), 10) || 0;
    if (!sid) { CB.go('t/classes'); return; }
    CB.get('gradebook', {id: sid}).then(function (g) {
      var sec = g.section, asg = g.assignments, rows = g.rows, stat = {};
      g.stats.forEach(function (s) { stat[s.id] = s; });
      var avg = rows.filter(function (r) { return r.pct !== null; }), mean = avg.length ? avg.reduce(function (a, r) { return a + r.pct; }, 0) / avg.length : null;
      var closed = !!sec.term_closed;
      root.appendChild(CB.title(sec.course, sec.name.split(' - ').pop() + ' \u00B7 ' + sec.period + ' \u00B7 ' + (sec.room || '') + ' \u00B7 ' + sec.term + ' \u00B7 ' + sec.teacher,
        h('div', {class: 'row'}, h('a', {class: 'btn ghost', href: '#/t/classes'}, K.icon('chevl', 16), T('Classes')),
          closed ? K.badge(T('Term closed: read only'), 'warn') : K.btn(T('New assignment'), 'primary', function () { CB.assignmentModal(sec, g.categories, null); }, 'plus'),
          K.btn(T('Grade setup'), 'ghost', function () { CB.gradeSetupModal(sec, closed); }, 'cog'),
          h('a', {class: 'btn ghost', href: '#/t/mastery/' + sid}, K.icon('target', 16), T('Mastery')),
          K.btn(T('Export'), 'ghost', function () { var cols = [{key: 'name', label: T('Student')}].concat(asg.map(function (a) { return {key: 'a' + a.id, label: a.title}; })).concat([{key: 'pct', label: T('Grade')}]); K.csv('gradebook.csv', cols, rows.map(function (r) { var o = {name: r.student.name, pct: r.pct}; asg.forEach(function (a) { var c = r.cells[a.id]; o['a' + a.id] = c ? (c.f && c.p === null ? c.f : c.p) : ''; }); return o; })); }, 'download'))));
      if (!g.weights_total || Math.abs(g.weights_total - 100) > 0.01) root.appendChild(h('div', {class: 'alert warn'}, K.icon('alert', 18), T('Category weights add up to') + ' ' + g.weights_total + '%. ' + T('They should add up to 100.')));
      root.appendChild(h('div', {class: 'kpis'}, CB.kpi(T('Class average'), CB.pct(mean), CB.cacheLetter(mean), CB.letterColor(CB.cacheLetter(mean))), CB.kpi(T('Students'), rows.length, '', '#006FB8'), CB.kpi(T('Assignments'), asg.length, asg.filter(function (a) { return !a.published; }).length + ' ' + T('unpublished'), '#8952A1'),
        CB.kpi(T('Failing'), rows.filter(function (r) { return r.pct !== null && r.pct < 60; }).length, '', '#CC2256'), CB.kpi(T('Missing work'), rows.reduce(function (a, r) { return a + r.missing; }, 0), '', '#F06A32')));
      root.appendChild(h('div', {class: 'legend-row', style: {marginBottom: '8px'}}, h('span', null, T('Click a cell and type a score. Shortcuts:') + ' m = ' + T('missing') + ', x = ' + T('exempt') + ', i = ' + T('incomplete') + ', 8l2 = 8 ' + T('points, 2 days late') + ', 85% = ' + T('percent')),
        h('span', null, h('i', {style: {background: '#FFD76A'}}), T('Late')), h('span', null, h('i', {style: {background: '#F59AB5'}}), T('Missing')), h('span', null, h('i', {style: {background: '#C5CED6'}}), T('Exempt'))));
      var table = h('table', {class: 'sheet'}), head = h('tr', null, h('th', {class: 'stu'}, T('Student')), h('th', {class: 'fin'}, T('Grade')));
      asg.forEach(function (a) {
        var st = stat[a.id];
        head.appendChild(h('th', {style: {'--cc': a.color}, title: a.category}, h('button', {type: 'button', onclick: function () { CB.assignmentMenu(sec, g.categories, a, st, closed); }}, a.title.length > 22 ? a.title.slice(0, 21) + '\u2026' : a.title),
          h('small', null, CB.dm(a.due_day) + ' \u00B7 ' + a.points + ' ' + T('pts') + (a.extra_credit ? ' +EC' : '')), h('small', null, a.category), h('small', null, st && st.average !== null ? T('avg') + ' ' + CB.n(st.average) + '%' : '\u2014'), a.published ? null : K.badge(T('Draft'), 'warn')));
      });
      table.appendChild(h('thead', null, head));
      var body = h('tbody');
      rows.forEach(function (r, ri) {
        var fin = h('td', {class: 'fin'}, CB.gp(r.letter), ' ', CB.pct(r.pct));
        var tr = h('tr', null, h('td', {class: 'stu'}, h('a', {href: '#/t/student/' + r.student.id, style: {color: 'var(--ink)', textDecoration: 'none'}}, r.student.name), h('a', {href: '#/t/report/' + sid + '/' + r.student.id, class: 'rep', title: T('Report'), 'aria-label': T('Report'), style: {marginLeft: '7px', color: 'var(--mute)'}}, K.icon('sheet', 14))), fin);
        fin.style.cursor = 'pointer'; fin.onclick = function () { CB.overrideModal(sec, r.student, closed); };
        asg.forEach(function (a) {
          var cell = h('td', {class: 'sc'});
          function paint(c) {
            cell.className = 'sc'; K.clear(cell);
            if (!c) { cell.classList.add('empty'); cell.textContent = ''; return; }
            if (c.f) cell.classList.add('f-' + c.f);
            var txt = c.p !== null && c.p !== undefined ? CB.n(c.p, 2) : CB.flagLabel(c.f);
            if (c.f === 'late' && c.d) txt += ' \u00B7 ' + c.d + 'd';
            cell.textContent = txt; if (c.p !== null && c.p !== undefined && c.p / a.points < 0.6 && !a.extra_credit) cell.classList.add('low');
            if (c.c) cell.title = c.c;
          }
          r.cells[a.id] = r.cells[a.id] || null; paint(r.cells[a.id]);
          cell.onclick = function () {
            if (closed || cell.querySelector('input')) return;
            var c = r.cells[a.id], cur = c ? (c.p !== null && c.p !== undefined ? String(c.p) + (c.f === 'late' ? 'l' + c.d : '') : (c.f === 'missing' ? 'm' : c.f === 'exempt' ? 'x' : c.f === 'incomplete' ? 'i' : '')) : '';
            var inp = h('input', {type: 'text', value: cur, 'aria-label': r.student.name + ' ' + a.title}); K.clear(cell); cell.appendChild(inp); inp.focus(); inp.select();
            var done = false;
            function commit(moveDown) {
              if (done) return; done = true;
              var e = parseEntry(inp.value, a);
              if (e === null) { K.toast(T('Type a number, m, x, i, or 8l2'), 'error'); paint(c); return; }
              if (e.clear && !c) { paint(c); if (moveDown) next(); return; }
              var body = e.clear ? {assignment_id: a.id, student_id: r.student.id, points: null, flag: ''} : {assignment_id: a.id, student_id: r.student.id, points: e.points === undefined ? null : e.points, flag: e.flag || '', days_late: e.days_late || 0};
              if (c && c.c && !e.clear) body.comment = c.c;
              CB.post('score', body).then(function (res) {
                r.cells[a.id] = e.clear ? null : {p: body.points, f: body.flag, d: body.days_late || 0, c: body.comment || ''}; paint(r.cells[a.id]);
                r.pct = res.grade.pct; r.letter = res.grade.letter; K.clear(fin); fin.appendChild(CB.gp(r.letter)); fin.appendChild(document.createTextNode(' ' + CB.pct(r.pct)));
                if (moveDown) next();
              }).catch(function (err) { K.fail(err); paint(c); });
            }
            function next() { var nr = body.children[ri + 1]; if (nr) { var cells = nr.querySelectorAll('td.sc'); var idx = asg.indexOf(a); if (cells[idx]) cells[idx].click(); } }
            inp.onkeydown = function (ev) { if (ev.key === 'Enter') { ev.preventDefault(); commit(true); } else if (ev.key === 'Escape') { done = true; paint(c); } else if (ev.key === 'Tab') { ev.preventDefault(); commit(false); var nx = cell.nextElementSibling; if (nx && nx.classList.contains('sc')) nx.click(); } };
            inp.onblur = function () { commit(false); };
          };
          tr.appendChild(cell);
        });
        body.appendChild(tr);
      });
      table.appendChild(body);
      root.appendChild(h('div', {class: 'sheet-wrap'}, table));
      root.appendChild(h('div', {class: 'cols2', style: {marginTop: '16px'}},
        K.card(T('Category breakdown'), h('div', null, g.categories.map(function (c) { var vals = rows.map(function (r) { return r.cats[c.id]; }).filter(function (v) { return v !== null && v !== undefined; }); var m = vals.length ? vals.reduce(function (a, b) { return a + b; }, 0) / vals.length : null; return h('div', {class: 'sumrow'}, h('span', null, h('span', {class: 'dot', style: {background: c.color}}), c.name + ' (' + c.weight + '%' + (c.drop_lowest ? ', ' + T('drop lowest') + ' ' + c.drop_lowest : '') + ')'), h('b', null, CB.pct(m))); }))),
        K.card(T('Grade scale'), h('div', null, h('div', {class: 'scalebar'}, g.scale.slice().reverse().map(function (s) { return h('span', {style: {flex: String(Math.max(100 - s.min_pct, 14)), minWidth: '58px', whiteSpace: 'nowrap', background: CB.letterColor(s.letter), color: s.letter === 'C' ? '#2A1D00' : '#FFFFFF'}}, s.letter + ' \u2265 ' + s.min_pct); })), h('p', {class: 'muted'}, T('Late work loses') + ' ' + sec.late_penalty + '% ' + T('per day, up to') + ' ' + sec.late_cap + '%.')))));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

  CB.assignmentModal = function (sec, cats, a) {
    var title = K.input({value: a ? a.title : ''}), cat = K.select(cats.map(function (c) { return [c.id, c.name + ' (' + c.weight + '%)']; }), a ? a.category_id : cats[0] && cats[0].id), due = K.input({type: 'date', value: a ? a.due_day : K.today()}), pts = K.input({type: 'number', value: a ? a.points : 10, min: 1}), desc = h('textarea', {rows: 3}, a ? a.description : ''), ec = h('input', {type: 'checkbox'}), pub = h('input', {type: 'checkbox'});
    if (a && a.extra_credit) ec.checked = true; if (!a || a.published) pub.checked = true;
    var m = K.modal(a ? T('Edit assignment') : T('New assignment'), h('div', {class: 'form-grid'}, K.field(T('Title'), title), K.field(T('Category'), cat), K.field(T('Due date'), due), K.field(T('Points possible'), pts), K.field(T('Description'), desc), h('label', {class: 'row'}, ec, T('Extra credit (adds points, not points possible)')), h('label', {class: 'row'}, pub, T('Published (students and parents can see it)'))),
      [K.btn(T('Cancel'), 'ghost', function () { m.close(); }), K.btn(T('Save'), 'primary', function () {
        CB.post('assignment/save', {id: a ? a.id : 0, section_id: sec.id, title: title.value, category_id: parseInt(cat.value, 10), due_day: due.value, points: parseFloat(pts.value), description: desc.value, extra_credit: ec.checked, published: pub.checked ? 1 : 0}).then(function () { m.close(); CB.done(T('Saved')); }).catch(K.fail);
      })], {wide: true});
  };
  CB.assignmentMenu = function (sec, cats, a, st, closed) {
    var acts = [K.btn(T('Close'), 'ghost', function () { m.close(); })];
    if (!closed) {
      acts.unshift(K.btn(T('Edit'), 'soft', function () { m.close(); CB.assignmentModal(sec, cats, a); }, 'edit'));
      acts.unshift(K.btn(a.published ? T('Unpublish') : T('Publish'), 'soft', function () { CB.post('assignment/publish', {id: a.id, on: !a.published}).then(function () { m.close(); CB.done(T('Saved')); }).catch(K.fail); }));
      acts.unshift(K.btn(T('Delete'), 'danger', function () { K.confirm(T('Delete assignment?'), T('All its scores are deleted too.'), T('Delete'), function () { CB.post('assignment/delete', {id: a.id}).then(function () { m.close(); CB.done(T('Deleted')); }).catch(K.fail); }, true); }, 'trash'));
    }
    var bulk = closed ? null : h('div', {class: 'row'}, K.btn(T('Empty cells: missing'), 'ghost', function () { CB.post('bulk', {assignment_id: a.id, action: 'missing'}).then(function (n) { m.close(); CB.done(n + ' ' + T('scores set')); }).catch(K.fail); }),
      K.btn(T('Empty cells: full marks'), 'ghost', function () { CB.post('bulk', {assignment_id: a.id, action: 'full'}).then(function (n) { m.close(); CB.done(n + ' ' + T('scores set')); }).catch(K.fail); }),
      K.btn(T('Empty cells: exempt'), 'ghost', function () { CB.post('bulk', {assignment_id: a.id, action: 'exempt'}).then(function (n) { m.close(); CB.done(n + ' ' + T('scores set')); }).catch(K.fail); }));
    var m = K.modal(a.title, h('div', {class: 'stack'}, h('div', {class: 'row'}, K.badge(a.category, 'info'), K.badge(a.points + ' ' + T('points'), ''), a.extra_credit ? K.badge(T('Extra credit'), 'ok') : null, K.badge(a.published ? T('Published') : T('Draft'), a.published ? 'ok' : 'warn')),
      h('div', {class: 'sumrow'}, h('span', null, T('Due')), h('b', null, CB.dayLong(a.due_day))), h('div', {class: 'sumrow'}, h('span', null, T('Scored')), h('b', null, st ? st.graded : 0)), h('div', {class: 'sumrow'}, h('span', null, T('Average')), h('b', null, st && st.average !== null ? CB.n(st.average, 1) + '%' : '-')),
      h('div', {class: 'sumrow'}, h('span', null, T('Lowest and highest')), h('b', null, st && st.low !== null ? CB.n(st.low) + '% / ' + CB.n(st.high) + '%' : '-')), a.description ? h('p', {class: 'muted'}, a.description) : null, bulk), acts, {wide: true});
  };
  CB.categoriesModal = function (sec, cats, total, closed) {
    var box = h('div', {class: 'stack'});
    cats.forEach(function (c) {
      var w = K.input({type: 'number', value: c.weight, style: {width: '90px'}}), d = K.input({type: 'number', value: c.drop_lowest, min: 0, max: 5, style: {width: '70px'}});
      box.appendChild(h('div', {class: 'row'}, h('span', {class: 'dot', style: {background: c.color}}), h('b', {style: {minWidth: '120px'}}, c.name), K.field(T('Weight %'), w), K.field(T('Drop lowest'), d), closed ? null : K.btn(T('Save'), 'soft', function () { CB.post('category/save', {id: c.id, section_id: sec.id, name: c.name, weight: parseFloat(w.value), drop_lowest: parseInt(d.value, 10), color: c.color}).then(function () { m.close(); CB.done(T('Saved')); }).catch(K.fail); })));
    });
    if (!closed) {
      var nn = K.input({placeholder: T('New category name')}), nw = K.input({type: 'number', value: 10, style: {width: '90px'}});
      box.appendChild(h('div', {class: 'row'}, nn, nw, K.btn(T('Add category'), 'primary', function () { CB.post('category/save', {section_id: sec.id, name: nn.value, weight: parseFloat(nw.value), drop_lowest: 0}).then(function () { m.close(); CB.done(T('Saved')); }).catch(K.fail); }, 'plus')));
    }
    box.appendChild(h('div', {class: 'alert ' + (Math.abs(total - 100) < 0.01 ? 'ok' : 'warn')}, T('Total weight') + ': ' + total + '%'));
    var m = K.modal(T('Category weights'), box, [K.btn(T('Close'), 'ghost', function () { m.close(); })], {wide: true});
  };
  CB.overrideModal = function (sec, st, closed) {
    CB.get('student/class', {student_id: st.id, id: sec.id}).then(function (c) {
      var pct = K.input({type: 'number', step: '0.1', value: c.override === null ? '' : c.override, placeholder: c.calculated === null ? '' : String(c.calculated)}), note = K.input({value: c.override_note || '', placeholder: T('Why is the grade changed?')});
      var rows = c.categories.map(function (x) { return h('div', {class: 'sumrow'}, h('span', null, h('span', {class: 'dot', style: {background: x.color}}), x.name + ' (' + x.weight + '%)'), h('b', null, x.pct === null ? '-' : CB.n(x.pct, 1) + '% \u00B7 ' + CB.n(x.earned, 1) + '/' + CB.n(x.possible, 1))); });
      var m = K.modal(st.name, h('div', {class: 'stack'}, h('div', {class: 'row'}, CB.gp(c.letter, true), h('div', {class: 'pct'}, CB.pct(c.pct), h('small', null, ' ' + T('calculated') + ' ' + CB.pct(c.calculated)))), h('div', null, rows),
        h('div', {class: 'sumrow'}, h('span', null, T('Missing')), h('b', null, c.missing)), h('div', {class: 'sumrow'}, h('span', null, T('Late')), h('b', null, c.late)),
        closed ? null : h('div', {class: 'form-grid'}, K.field(T('Override grade %'), pct, T('Leave empty to use the calculated grade')), K.field(T('Reason'), note))),
        [K.btn(T('Close'), 'ghost', function () { m.close(); }), h('a', {class: 'btn soft', href: '#/t/student/' + st.id, onclick: function () { m.close(); }}, T('Open student file')), closed ? null : K.btn(T('Save override'), 'primary', function () { CB.post('override', {student_id: st.id, section_id: sec.id, pct: pct.value, note: note.value}).then(function () { m.close(); CB.done(T('Saved')); }).catch(K.fail); })], {wide: true});
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- assignments across classes */
  CB.T.assignments = function (root) {
    root.appendChild(CB.title(T('Assignments'), T('Everything you have given, by class')));
    var box = h('div');
    CB.get('sections', {term_id: ''}).then(function (secs) {
      var cur = secs.filter(function (s) { return !s.term_closed; });
      var sel = K.select(cur.map(function (s) { return [s.id, s.course + ' \u00B7 ' + s.name.split(' - ').pop()]; }), cur[0] && cur[0].id, {onchange: function () { draw(); }});
      root.appendChild(h('div', {class: 'row', style: {marginBottom: '12px'}}, sel)); root.appendChild(box);
      function draw() {
        K.clear(box);
        CB.get('gradebook', {id: sel.value}).then(function (g) {
          var st = {}; g.stats.forEach(function (x) { st[x.id] = x; });
          box.appendChild(K.card(T('Assignments'), K.table({pageSize: 12, rows: g.assignments.slice().reverse().map(function (a) { return {id: a.id, title: a.title, category: a.category, due_day: a.due_day, points: a.points, avg: st[a.id].average, graded: st[a.id].graded + '/' + g.rows.length, published: a.published, a: a}; }), onRow: function (r) { CB.assignmentMenu(g.section, g.categories, r.a, st[r.id], false); }, cols: [
            {key: 'title', label: T('Title')}, {key: 'category', label: T('Category')}, {key: 'due_day', label: T('Due'), render: function (r) { return h('span', {style: {whiteSpace: 'nowrap'}}, CB.day(r.due_day)); }}, {key: 'points', label: T('Points')}, {key: 'avg', label: T('Average'), render: function (r) { return CB.pct(r.avg); }}, {key: 'graded', label: T('Scored')}, {key: 'published', label: T('Status'), render: function (r) { return K.badge(r.published ? T('Published') : T('Draft'), r.published ? 'ok' : 'warn'); }}]}),
            K.btn(T('New assignment'), 'primary', function () { CB.assignmentModal(g.section, g.categories, null); }, 'plus')));
          if (window.I18N) I18N.apply();
        }).catch(K.fail);
      }
      draw();
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- standards mastery */
  CB.T.mastery = function (root) {
    var sid = parseInt(CB.arg(2), 10) || 0;
    CB.get('mastery', {id: sid}).then(function (g) {
      root.appendChild(CB.title(T('Standards mastery'), g.section.course + ' \u00B7 ' + g.section.name.split(' - ').pop(), h('a', {class: 'btn ghost', href: '#/t/gradebook/' + sid}, K.icon('chevl', 16), T('Scoresheet'))));
      if (!g.standards.length) { root.appendChild(K.card('', CB.empty('target', T('No standards for this course'), T('Mastery levels are tracked for Mathematics and English.')))); return; }
      root.appendChild(h('div', {class: 'legend-row', style: {marginBottom: '8px'}}, h('span', null, '1 ' + T('Beginning')), h('span', null, '2 ' + T('Developing')), h('span', null, '3 ' + T('Proficient')), h('span', null, '4 ' + T('Advanced')), h('span', null, T('Click a level to change it'))));
      var table = h('table', {class: 'sheet'}), head = h('tr', null, h('th', {class: 'stu'}, T('Student')));
      g.standards.forEach(function (s) { head.appendChild(h('th', {title: s.title}, s.code, h('small', null, s.title.slice(0, 26)))); });
      table.appendChild(h('thead', null, head));
      var body = h('tbody');
      g.rows.forEach(function (r) {
        var tr = h('tr', null, h('td', {class: 'stu'}, r.student.name));
        g.standards.forEach(function (s) {
          var lv = r.levels[s.id], td = h('td', {class: 'sc'});
          function paint() { K.clear(td); td.appendChild(h('button', {type: 'button', class: 'mastery l' + (lv || 0), onclick: function () { var next = (lv || 0) % 4 + 1; CB.post('mastery/set', {student_id: r.student.id, standard_id: s.id, level: next}).then(function () { lv = next; paint(); }).catch(K.fail); }}, lv || '-')); }
          paint(); tr.appendChild(td);
        });
        body.appendChild(tr);
      });
      table.appendChild(body); root.appendChild(h('div', {class: 'sheet-wrap'}, table));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };
  /* ---------------------------------------------------------- grade setup: the one place the formula lives */
  CB.gradeSetupModal = function (sec, closed) {
    CB.get('grade/setup', {id: sec.id}).then(function (s) {
      var formula = K.select([['weighted', T('Weighted by category')], ['points', T('Total points')]], s.formula);
      var miss = K.select([['0', T('Counts as zero')], ['50', T('Counts as half')], ['-1', T('Left out of the total')]], String(s.missing_floor));
      var pen = K.input({type: 'number', value: s.late_penalty, min: 0, max: 100, style: {width: '90px'}});
      var cap = K.input({type: 'number', value: s.late_cap, min: 0, max: 100, style: {width: '90px'}});
      var box = h('div', {class: 'stack'},
        h('p', {class: 'muted'}, T('The formula and the two rules below set every grade in this class.')),
        h('div', {class: 'form-grid'},
          K.field(T('Final grade formula'), formula, T('Weighted by category uses the weights below. Total points adds every score.')),
          K.field(T('Missing work'), miss, T('How a cell marked missing affects the grade.')),
          K.field(T('Late work loses, % per day'), pen),
          K.field(T('Late penalty cap, %'), cap)),
        h('div', null,
          h('div', {class: 'sumrow'}, h('b', null, T('Categories and weights')), h('span', {class: 'muted'}, T('Total') + ' ' + s.weights_total + '%')),
          s.categories.map(function (c) { return h('div', {class: 'sumrow'}, h('span', null, h('span', {class: 'dot', style: {background: c.color}}), c.name), h('b', null, c.weight + '%' + (c.drop_lowest ? ' \u00B7 ' + T('drop lowest') + ' ' + c.drop_lowest : ''))); })),
        closed ? null : K.btn(T('Edit categories and weights'), 'soft', function () { m.close(); CB.categoriesModal(sec, s.categories, s.weights_total, closed); }, 'cog'));
      var m = K.modal(T('Grade setup'), box, [K.btn(T('Close'), 'ghost', function () { m.close(); }), closed ? null : K.btn(T('Save'), 'primary', function () {
        CB.post('grade/setup/save', {section_id: sec.id, formula: formula.value, missing_floor: parseFloat(miss.value), late_penalty: parseFloat(pen.value), late_cap: parseFloat(cap.value)}).then(function () { m.close(); CB.done(T('Saved')); }).catch(K.fail);
      })], {wide: true});
    }).catch(K.fail);
  };

  /* ---------------------------------------------------------- the per-student report */
  CB.T.report = function (root) {
    var sid = parseInt(CB.arg(2), 10) || 0, stu = parseInt(CB.arg(3), 10) || 0;
    if (!sid || !stu) { CB.go('t/classes'); return; }
    CB.get('report', {id: sid, student_id: stu}).then(function (r) {
      var sec = r.section, s = r.student, over = r.override !== null && r.override !== undefined;
      root.appendChild(CB.title(s.name, sec.course + ' \u00B7 ' + sec.name.split(' - ').pop() + ' \u00B7 ' + sec.period + ' \u00B7 ' + sec.term + ' \u00B7 ' + sec.teacher,
        h('div', {class: 'row'}, h('a', {class: 'btn ghost', href: '#/t/gradebook/' + sid}, K.icon('chevl', 16), T('Scoresheet')), h('a', {class: 'btn ghost', href: '#/t/student/' + s.id}, K.icon('user', 16), T('Student file')), K.btn(T('Print'), 'soft', function () { window.print(); }, 'download'))));
      root.appendChild(h('div', {class: 'kpis'},
        CB.kpi(T('Final grade'), CB.pct(r.pct), r.letter, CB.letterColor(r.letter)),
        CB.kpi(T('Calculated'), CB.pct(r.calculated), over ? T('overridden') : T('as calculated'), '#00B6EF'),
        CB.kpi(T('Missing'), r.missing, '', '#F06A32'), CB.kpi(T('Late'), r.late, '', '#F4B41D'),
        CB.kpi(T('Scored'), r.graded, r.items.length + ' ' + T('assignments'), '#8952A1')));
      if (over && r.override_note) root.appendChild(h('div', {class: 'alert warn'}, K.icon('alert', 18), T('Grade overridden by the teacher') + ': ' + r.override_note));
      var cats = h('div', null, r.categories.map(function (c) {
        return h('div', {class: 'sumrow'}, h('span', null, h('span', {class: 'dot', style: {background: c.color}}), c.name + ' (' + c.weight + '%)'), h('b', null, c.pct === null ? T('no scores yet') : CB.n(c.pct, 1) + '% \u00B7 ' + CB.n(c.earned, 1) + '/' + CB.n(c.possible, 1)));
      }));
      var rows = r.items.map(function (i) {
        return {id: i.id, title: i.title, category: i.category, color: i.color, due_day: i.due_day, points: i.points, score: i.score, flag: i.flag, days_late: i.days_late, pct: i.pct, dropped: i.dropped, published: i.published};
      });
      var left = h('div', {class: 'stack'},
        K.card(T('Assignments'), K.table({pageSize: 40, rows: rows, empty: T('Nothing graded yet'), cols: [
          {key: 'title', label: T('Assignment'), render: function (x) { return h('span', null, h('span', {class: 'dot', style: {background: x.color}}), x.title, x.published ? null : K.badge(T('Draft'), 'warn')); }},
          {key: 'category', label: T('Category')},
          {key: 'due_day', label: T('Due'), render: function (x) { return h('span', {style: {whiteSpace: 'nowrap'}}, CB.dm(x.due_day)); }},
          {key: 'score', label: T('Score'), render: function (x) { if (x.flag === 'missing') return CB.flagLabel('missing'); if (x.flag === 'exempt') return CB.flagLabel('exempt'); if (x.score === null || x.score === undefined) return h('span', {class: 'muted'}, '\u2014'); return CB.n(x.score, 2) + ' / ' + CB.n(x.points, 2) + (x.flag === 'late' && x.days_late ? ' \u00B7 ' + x.days_late + 'd ' + T('late') : ''); }},
          {key: 'pct', label: T('%'), render: function (x) { return x.pct === null || x.pct === undefined ? '\u2014' : CB.n(x.pct, 1) + '%'; }},
          {key: 'dropped', label: '', render: function (x) { return x.dropped ? K.badge(T('dropped'), 'warn') : null; }}]})));
      var right = h('div', {class: 'stack'},
        K.card(T('Category averages'), cats),
        K.card(T('How this grade was worked out'), h('div', null,
          h('div', {class: 'sumrow'}, h('span', null, T('Formula')), h('b', null, r.formula === 'points' ? T('Total points') : T('Weighted by category'))),
          h('div', {class: 'sumrow'}, h('span', null, T('Missing work')), h('b', null, r.setup.missing_floor < 0 ? T('left out of the total') : T('counts as') + ' ' + r.setup.missing_floor + '%')),
          h('div', {class: 'sumrow'}, h('span', null, T('Late work')), h('b', null, '\u2212' + r.setup.late_penalty + '% ' + T('per day, up to') + ' ' + r.setup.late_cap + '%')),
          h('div', {class: 'sumrow'}, h('span', null, T('Calculated grade')), h('b', null, CB.pct(r.calculated))),
          h('div', {class: 'sumrow'}, h('span', null, T('Final grade')), h('b', null, CB.pct(r.pct) + ' \u00B7 ' + r.letter)))));
      root.appendChild(h('div', {class: 'grid cols-main'}, left, right));
      if (window.I18N) I18N.apply();
    }).catch(K.fail);
  };

})();
