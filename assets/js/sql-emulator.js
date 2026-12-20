(function () {
  'use strict';

  var MAX_ROWS = 200;
  var db = null;
  var ready = false;

  function $(id) { return document.getElementById(id); }

  function b64ToBytes(b64) {
    var bin = atob(b64);
    var out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  function setStatus(text, kind) {
    var el = $('sql-status');
    el.textContent = text;
    el.className = 'sql-status' + (kind ? ' ' + kind : '');
  }

  function fmtValue(v) {
    if (v === null || v === undefined) return null;
    if (typeof v === 'number') {
      if (Number.isInteger(v) && Math.abs(v) >= 10000) return v.toLocaleString('en-US');
      return String(v);
    }
    if (v instanceof Uint8Array) return '<blob ' + v.length + ' bytes>';
    return String(v);
  }

  function renderSet(set, part) {
    var wrap = document.createElement('div');
    wrap.className = 'sql-result';

    var meta = document.createElement('div');
    meta.className = 'sql-result-meta';
    var total = set.values.length;
    meta.textContent = (part ? 'Result set ' + part + ' — ' : '') +
      total.toLocaleString('en-US') + ' row' + (total === 1 ? '' : 's') +
      (total > MAX_ROWS ? ' (showing first ' + MAX_ROWS + ')' : '');
    wrap.appendChild(meta);

    var scroller = document.createElement('div');
    scroller.className = 'sql-table-wrap';
    var table = document.createElement('table');
    table.className = 'sql-table';

    var thead = document.createElement('thead');
    var hrow = document.createElement('tr');
    set.columns.forEach(function (c) {
      var th = document.createElement('th');
      th.textContent = c;
      hrow.appendChild(th);
    });
    thead.appendChild(hrow);
    table.appendChild(thead);

    var tbody = document.createElement('tbody');
    var shown = Math.min(total, MAX_ROWS);
    for (var r = 0; r < shown; r++) {
      var tr = document.createElement('tr');
      var row = set.values[r];
      for (var c = 0; c < row.length; c++) {
        var td = document.createElement('td');
        var text = fmtValue(row[c]);
        if (text === null) {
          td.className = 'sql-null';
          td.textContent = 'NULL';
        } else {
          td.textContent = text;
          if (typeof row[c] === 'number') td.className = 'sql-num';
        }
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    scroller.appendChild(table);
    wrap.appendChild(scroller);
    return wrap;
  }

  function run() {
    if (!ready) return;
    var editor = $('sql-editor');
    var sqlText = editor.value.trim();
    var resultsEl = $('sql-results');
    if (!sqlText) {
      setStatus('Type a query first.', 'err');
      return;
    }
    resultsEl.textContent = '';
    var t0 = performance.now();
    try {
      var sets = db.exec(sqlText);
      var ms = Math.max(1, Math.round(performance.now() - t0));
      if (!sets.length) {
        var changes = db.getRowsModified();
        setStatus('Statement executed in ' + ms + ' ms' +
          (changes ? ' — ' + changes.toLocaleString('en-US') + ' row' + (changes === 1 ? '' : 's') + ' affected' : '') + '.', 'ok');
        return;
      }
      var total = sets.reduce(function (a, s) { return a + s.values.length; }, 0);
      setStatus('Query OK — ' + total.toLocaleString('en-US') + ' row' + (total === 1 ? '' : 's') + ' returned in ' + ms + ' ms.', 'ok');
      sets.forEach(function (set, i) {
        if (!set.columns || !set.columns.length) return;
        resultsEl.appendChild(renderSet(set, sets.length > 1 ? i + 1 : 0));
      });
    } catch (err) {
      setStatus('SQL error: ' + (err && err.message ? err.message : String(err)), 'err');
    }
  }

  function reset() {
    if (!ready) return;
    try {
      db.close();
    } catch (e) { /* already closed */ }
    db = new window.__SQLClass.Database(b64ToBytes(window.SQL_EMULATOR_DATA.db));
    $('sql-results').textContent = '';
    setStatus('Database reset to its original state.', 'ok');
  }

  function boot() {
    var data = window.SQL_EMULATOR_DATA;
    var editor = $('sql-editor');
    var runBtn = $('sql-run');
    var resetBtn = $('sql-reset');
    var exSel = $('sql-examples');
    if (!editor) return;
    if (!data || typeof window.initSqlJs !== 'function') {
      setStatus('The SQL emulator files could not be loaded.', 'err');
      return;
    }

    data.examples.forEach(function (ex, i) {
      var opt = document.createElement('option');
      opt.value = String(i);
      opt.textContent = ex.id + ' — ' + ex.title;
      exSel.appendChild(opt);
    });
    editor.value = data.examples[0].sql;

    exSel.addEventListener('change', function () {
      if (exSel.value !== '') editor.value = data.examples[Number(exSel.value)].sql;
    });
    runBtn.addEventListener('click', run);
    resetBtn.addEventListener('click', reset);
    editor.addEventListener('keydown', function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        run();
      }
    });

    runBtn.disabled = true;
    resetBtn.disabled = true;

    var starting = false;
    function startEngine() {
      if (starting) return;
      starting = true;
      setStatus('Loading SQLite engine and database…', '');
      window.initSqlJs({ wasmBinary: b64ToBytes(data.wasm) }).then(function (SQL) {
        window.__SQLClass = SQL;
        db = new SQL.Database(b64ToBytes(data.db));
        ready = true;
        runBtn.disabled = false;
        resetBtn.disabled = false;
        setStatus('Ready — video_games.db is loaded in your browser. Pick an example or write your own SQL, then press Run.', 'ok');
      }).catch(function (err) {
        starting = false;
        setStatus('Could not start the SQL engine: ' + (err && err.message ? err.message : String(err)), 'err');
      });
    }

    var host = editor.closest('details');
    if (host && !host.open) {
      host.addEventListener('toggle', function () {
        if (host.open) startEngine();
      });
    } else {
      startEngine();
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
