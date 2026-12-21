/* Withdrawn topics: each row is a topic whose notes memory no longer pushes unasked, with the day, the reason and
   how many notes it holds, and one button that brings it back. Below: the topics marked permanent, the last lines
   of the history and any registry line that could not be read. The restore is the only thing here that writes. */
(function () {
  "use strict";

  var P = window.Panel, el = P.el, t = P.texts, fmt = P.fmt;
  var states = new WeakMap();

  function upper(text) { return String(text).toLocaleUpperCase("tr-TR"); }

  /* a registry line without its list dash and backticks */
  function plain(line) { return String(line).replace(/^-\s+/, "").replace(/`/g, ""); }

  function row(s, e) {
    var busy = s.busy === e.path;
    return el("li", { class: "geri-satir" }, [
      el("div", { class: "geri-yazi" }, [
        el("span", { class: "geri-yol mono" }, e.path),
        el("span", { class: "geri-neden" }, e.why),
        el("span", { class: "not" }, [P.fill(t.recall_since, { date: fmt.date(e.day) }), " · ",
          P.fill(t.recall_notes, { n: fmt.number(e.notes) })])
      ]),
      el("button", { type: "button", class: "ikincil", "data-key": "geri-" + e.path, disabled: !!s.busy,
        "aria-label": P.fill(t.recall_restore_label, { path: e.path }),
        onclick: function () { restore(s, e.path); } }, busy ? t.recall_working : t.recall_restore)
    ]);
  }

  function keptRow(e) {
    return el("li", { class: "geri-satir kalici" }, [
      el("div", { class: "geri-yazi" }, [
        el("span", { class: "geri-yol mono" }, e.path),
        el("span", { class: "geri-neden" }, e.why)
      ])
    ]);
  }

  function block(title, lede, body) {
    return el("div", { class: "geri-blok" }, [
      el("h3", { class: "etiket" }, upper(title)), lede ? el("p", { class: "not" }, lede) : null, body]);
  }

  function draw(s) {
    var d = s.data;
    P.rebuild(s.root, function () {
      s.root.appendChild(el("div", { class: "geri-cekilenler" }, [
        el("div", {}, [el("h1", { class: "gosterim buyuk" }, upper(t.recall_title)),
          el("p", { class: "on-cumle" }, t.recall_lede)]),
        el("section", { class: "kart", "aria-label": t.recall_title }, [
          d.withdrawn.length ? el("ul", { class: "geri-liste" }, d.withdrawn.map(function (e) { return row(s, e); }))
            : el("p", { class: "bos" }, t.recall_empty),
          el("p", { class: "cevap" + (s.line && s.line.bad ? " kotu" : ""), role: "status", "aria-live": "polite" },
            s.line ? s.line.text : "")
        ]),
        el("section", { class: "kart", "aria-label": t.recall_kept_title }, [
          block(t.recall_kept_title, t.recall_kept_lede, d.kept.length
            ? el("ul", { class: "geri-liste" }, d.kept.map(keptRow))
            : el("p", { class: "bos" }, t.recall_kept_none))
        ]),
        d.history.length ? el("section", { class: "kart", "aria-label": t.recall_history_title }, [
          block(t.recall_history_title, "", el("ul", { class: "geri-gecmis" },
            d.history.slice().reverse().map(function (h) { return el("li", { class: "mono" }, plain(h)); })))
        ]) : null,
        d.problems.length ? el("section", { class: "kart", "aria-label": t.recall_problems_title }, [
          block(t.recall_problems_title, t.recall_problems_lede, el("ul", { class: "geri-gecmis" },
            d.problems.map(function (h) { return el("li", { class: "mono" }, h); })))
        ]) : null
      ]));
    });
  }

  function restore(s, path) {
    if (s.busy) return;
    s.busy = path;
    s.line = null;
    draw(s);
    P.post("recall/restore", { path: path }).then(function (answer) {
      if (answer.status === 200 && answer.data && answer.data.ok) {
        s.data = { withdrawn: s.data.withdrawn.filter(function (e) { return e.path !== path; }), kept: s.data.kept,
          history: s.data.history, problems: s.data.problems };
        s.line = { text: P.fill(t.recall_done, { path: path }), bad: false };
      } else if (answer.status === 409 && answer.data && answer.data.error === "covered") {
        s.line = { text: P.fill(t.recall_covered, { path: answer.data.parent }), bad: true };
      } else if (answer.status === 400) {
        s.data = { withdrawn: s.data.withdrawn.filter(function (e) { return e.path !== path; }), kept: s.data.kept,
          history: s.data.history, problems: s.data.problems };
        s.line = { text: t.recall_gone, bad: true };
      } else {
        s.line = { text: t.recall_failed, bad: true };
      }
    }, function (error) {
      if (error && error.name === "SignedOut") throw error;
      s.line = { text: t.recall_failed, bad: true };
    }).catch(function () { /* signed out: the page is leaving */ }).then(function () {
      s.busy = null;
      draw(s);
    });
  }

  P.sections.recall = {
    render: function (root, data) {
      var s = { root: root, data: data, busy: null, line: null };
      states.set(root, s);
      draw(s);
    },
    update: function (root, data) {
      var s = states.get(root);
      if (!s) { this.render(root, data); return; }
      if (s.busy) return;  // a restore is on its way: its own answer redraws
      s.data = data;
      draw(s);
    }
  };
})();
