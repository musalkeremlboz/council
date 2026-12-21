/* The workshop is a view of the same private memory, never a source of sample events. */
(function () {
  "use strict";
  const P = window.Panel, t = P.texts, el = P.el, svg = P.svg;
  const states = new WeakMap();
  const spin = Math.PI / 180;
  const point = (r, a) => [350 + r * Math.cos(a * spin), 338 + r * Math.sin(a * spin)];
  const arc = (r, a, b) => "M" + point(r, a) + "A" + r + " " + r + " 0 " + (b - a > 180 ? 1 : 0) + " 1 " + point(r, b);
  const short = (s, n) => s.length <= n ? s : s.slice(0, n - 1) + "…";
  const pretty = s => s.replace(/[-_]/g, " ").replace(/\.md$/, "").replace(/^./, c => c.toLocaleUpperCase("tr"));
  const title = path => pretty(path.split("/").pop());
  const badge = a => (a.label.includes(" ") ? a.label.split(/\s+/).slice(0, 2).map(x => x[0]).join("") : a.label.slice(0,2)).toLocaleUpperCase("tr");
  const action = (label, fn, cls = "ws-link") => el("button", {type:"button", class:cls, onclick:fn, "data-key":label}, label);
  const small = text => el("p", {class:"ws-small"}, text);
  const head = text => el("h2", {}, text);
  const section = text => el("h3", {}, text);
  function seats(agents) {
    const n = agents.length, total = agents.reduce((a, b) => a + b.visits, 0);
    const gap = Math.min(6, 70 / n), floor = Math.min(12, 180 / n);
    let a = 45 + gap / 2;
    return agents.map(agent => {
      const span = floor + (270 - n * (floor + gap)) * (agent.visits / total);
      const row = {agent, start:a, end:a + span, mid:a + span / 2};
      a += span + gap;
      return row;
    });
  }
  function selectable(label, fn, children, cls) {
    return svg("g", {role:"button", tabindex:0, "data-key":label, "aria-label":label, class:"ws-tap " + cls, onclick:fn,
      onkeydown:e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fn(); } }}, children);
  }
  function labelAt(label, xy, cls, dy=0) {
    return svg("text", {x:xy[0], y:xy[1] + dy, class:cls, "text-anchor":"middle", "dominant-baseline":"middle"}, label);
  }
  function logo(rows, active) {
    const mark = document.querySelector(".kimlik .amblem-kucuk");
    if (!mark) return;
    const original = mark.querySelector("path.amblem-murekkep");
    original.setAttribute("visibility", rows.length ? "hidden" : "visible");
    mark.querySelectorAll(".ws-pay").forEach(node => node.remove());
    rows.forEach(({agent, start, end}) => mark.appendChild(svg("path", {
      d:arc(168, start, end), transform:"translate(-150 -138)", fill:"none", "stroke-width":28,
      class:"amblem-murekkep ws-pay", opacity:active.size && !active.has(agent.id) ? .25 : 1
    })));
  }
  function wheel(s, pending) {
    const d = s.data, nodes = [], rows = seats(d.agents), active = new Set(d.jobs.map(j=>j.agent));
    const rank = p => d.jobs.some(j=>j.project===p.id) ? 0 : p.closed ? 2 : 1;
    const projects = d.projects.slice().sort((a,b) => rank(a)-rank(b));
    const shown = projects.slice(0, 12);
    const extra = projects.find(p => p.id === s.id);
    if (extra && !shown.includes(extra)) shown[shown.length-1] = extra;
    const at = new Map(), gap = Math.min(70, 320 / Math.max(1, shown.length));
    const go = (type, id) => () => select(s, type, id);
    logo(rows, active);
    nodes.push(svg("path",{class:"ws-wall", d:arc(260,20,340)}));
    shown.forEach((project, i) => {
      const a = 180 + (i - (shown.length - 1) / 2) * gap;
      const r = project.closed ? 293 : 257, pos = point(r, a), span = Math.min(43,gap - 3);
      at.set(project.id, point(203,a));
      const chosen = s.page === "project" && s.id === project.id;
      nodes.push(selectable(project.id, go("project",project.id), [
        svg("path",{d:arc(r,a-span/2,a+span/2), class:"ws-bench"}),
        labelAt(short(pretty(project.id), shown.length > 9 ? 11 : 15), pos,"ws-name"),
        svg("title",{},project.id)
      ], (project.closed?"ws-shelf ":"")+(chosen?"ws-chosen":"")));
    });
    if (!rows.length) nodes.push(svg("path",{class:"ws-empty",d:arc(143,45,315)}));
    rows.forEach(({agent:a, start, end, mid}) => {
      const assigned = [...new Set(d.jobs.filter(j=>j.agent===a.id).map(j=>j.project))];
      const job = assigned.length > 0;
      const alone = assigned.length===1 && !d.jobs.some(j=>j.project===assigned[0] && j.agent!==a.id);
      const tip = alone && at.get(assigned[0]);
      const pos = point(143,mid), btn = tip || pos;
      assigned.filter(id=>at.has(id)).forEach(id=>{
        nodes.push(svg("path",{class:"ws-wire", d:"M"+pos+"L"+at.get(id)}));
      });
      nodes.push(selectable(a.label,go("agent",a.id), [
        svg("path",{class:"ws-seat",d:arc(143,start,end),opacity:active.size && !job ? .25 : 1}),
        svg("circle",{cx:btn[0],cy:btn[1],r:22,class:"ws-dot"}),
        labelAt(badge(a),btn,"ws-initial"),
        job ? svg("g",{transform:"translate("+btn+")"},[svg("path",{d:"M 24 0 A 24 24 0 1 1 0 -24",class:"ws-orbit"})]) : null,
        svg("title",{},a.label)
      ], s.page==="agent" && a.id===s.id ? "ws-chosen":""));
    });
    nodes.push(svg("path",{d:"M 443 338 a 35 35 0 0 1 70 0 a 35 35 0 0 0 70 0 H 652",class:"ws-wave"}));
    nodes.push(selectable(t.ws_members,go("agents"),[svg("circle",{cx:590,cy:338,r:9,class:"ws-port"}),
      labelAt(t.ws_members,[584,383],"ws-caption")],""));
    if (pending.length && at.has(pending[0].project)) {
      nodes.push(svg("path",{class:"ws-wire ws-dashed",d:"M350 338L"+at.get(pending[0].project)}));
    }
    nodes.push(selectable(t.ws_table,go("desk"),[
      svg("circle",{cx:350,cy:338,r:93,class:"ws-core"}),
      labelAt(t.ws_table,[350,338],"ws-desk-label",pending.length ? -20:0),
      pending.length ? svg("path",{d:"M326 342h48v30h-48z M331 348h38 M331 355h25",class:"ws-paper"}):null
    ],pending.length ? "ws-needed":""));
    return svg("svg",{viewBox:"0 0 700 676",role:"group","aria-label":t.ws_title,class:"ws-wheel"},nodes);
  }
  function select(s,page,id) {
    s.page=page; s.id=id; s.error=false; s.note=null; s.request++;
    draw(s);
    const box=s.root.querySelector(".ws-aside");
    if (box) { box.scrollTop=0; if (window.innerWidth<800) box.scrollIntoView({block:"nearest"}); }
  }
  async function send(s, id, command) {
    const req=++s.request;
    try {
      const r=await P.post("workshop/action",{id,action:command});
      if (req!==s.request) return;
      if (r.status!==200) throw new Error();
      if (command==="read") s.note=r.data;
      else {
        const data=await P.get("workshop");
        if (req!==s.request) return;
        s.data=data;
      }
      s.error=false;
    } catch(e) { if (req===s.request) s.error=true; }
    draw(s);
  }
  function note(s, path) {
    return action(path.endsWith("/project.md")?t.ws_link:title(path),()=>{select(s,"note",path); send(s,path,"read");});
  }
  function detail(s) {
    const d=s.data, id=s.id, a=d.agents.find(x=>x.id===id), p=d.projects.find(x=>x.id===id);
    const nav=(page,key)=>()=>select(s,page,key);
    const name=uid=>(d.agents.find(x=>x.id===uid)||{}).label || "";
    const work=j=>el("div",{class:"ws-row"},[small(name(j.agent)+" / "+pretty(j.project)),el("p",{},j.purpose),small(j.area)]);
    const recovery=d.recoverable||[];
    const interrupted=j=>el("article",{class:"ws-row"},[
      small(name(j.agent)+" / "+pretty(j.project)),el("strong",{},t["ws_job_"+j.status]),
      el("p",{},j.purpose),small(j.area),j.checkpoint?small(t.ws_checkpoint+" · "+j.checkpoint):null,
      j.last_write?small((j.last_write.current?t.ws_saved:t.ws_changed)+" · "+j.last_write.path):null]);
    const decision=r=>{
      const waiting=["pending","later"].includes(r.status);
      const access=r.kind==="access", agent=d.agents.find(x=>x.id===r.agent);
      const buttons=[action(access?t.ws_grant:t.ws_approve,()=>send(s,r.id,"approved"),"ws-confirm"),
        r.status==="pending"?action(t.ws_later,()=>send(s,r.id,"later"),"ikincil"):null,
        action(t.ws_reject,()=>send(s,r.id,"declined"),"ikincil")];
      if(r.kind==="skill") {
        const preview=r.preview, expired=r.status==="approved" && r.until*1000<=Date.now();
        return el("article",{class:"ws-row ws-skill"},[
          small(t.ws_skill_request+" · "+name(r.agent)),el("strong",{},r.purpose),
          preview?[small(preview.kind==="lesson"?t.ws_lesson:t.ws_recipe),el("strong",{},preview.name),
            ...["when","steps","pitfalls","learned_from"].filter(k=>preview[k]).map(k=>
              el("p",{},[small(t["ws_field_"+k]),el("span",{},preview[k])]))]:null,
          small(t.ws_evidence),el("p",{},r.why),
          waiting?small(t.ws_once):small(t["ws_"+(expired?"expired":r.status)]),
          waiting?el("div",{class:"ws-actions"},buttons):null,
          r.status==="approved" && !expired?small(new Date(r.until*1000).toLocaleString()):null]);
      }
      if(access) {
        const open=r.status==="approved" && r.until*1000>Date.now(), who=name(r.agent);
        const state=r.status==="approved" && !open?"expired":r.status;
        const change=open?action(t.ws_revoke,()=>send(s,r.id,"revoke"),"ikincil")
          :["declined","revoked"].includes(state)&&!r.issuer?action(t.ws_grant,()=>send(s,r.id,"approved"),"ikincil"):null;
        if(!waiting) return el("article",{class:"ws-row"},[small(t.ws_access+" · "+(agent?.app||"")),
          el("strong",{},who+" / "+pretty(r.project)),small(open&&r.standing?t.ws_standing:t["ws_"+state]),
          open&&!r.standing?small(r.area+" · "+new Date(r.until*1000).toLocaleString()):null,
          change?el("div",{class:"ws-actions"},[change]):null]);
        return el("article",{class:"ws-row"},[small(t.ws_access+" · "+(agent?.app||"")),
          el("strong",{},P.fill(t.ws_access_ask,{a:who,p:pretty(r.project)})),el("p",{},r.purpose),small(t.ws_limit),
          el("div",{class:"ws-actions"},[buttons[0],s.data.open?null:action(t.ws_open_all,()=>send(s,"all","open"),"ikincil"),
            ...buttons.slice(1)]),s.data.open?null:small(t.ws_never_info)]);
      }
      return el("article",{class:"ws-row"},[small(name(r.agent)+" / "+pretty(r.project)),el("strong",{},r.purpose),
        el("p",{},r.why), waiting ? el("div",{class:"ws-actions"},buttons):small(t["ws_"+r.status]),
        waiting?small(t.ws_request):null]);
    };
    if(s.page==="note") {
      if(!s.note) return [small(s.error?t.ws_problem:t.ws_loading)];
      const text=s.note.text.replace(/^- \*\*When:\*\* /gm,t.ws_when+" · ").replace(/^## Steps$/gm,t.ws_steps)
        .replace(/^## Learned from$/gm,t.ws_lesson_source).replace(/^- \*\*(Kind|Status|Source|Revised):\*\* .*\n/gm,"");
      return [head(title(id)),el("div",{class:"ws-prose"},text.replace(/^#{1,6} /gm,"").replace(/\*\*/g,"")),
        small(id),s.note.related.length?section(t.ws_atlas):null,s.note.related.map(x=>note(s,x))];
    }
    if(s.page==="project"&&p) return [head(pretty(id)),p.closed?actionLink():null,
      d.jobs.filter(j=>j.project===id).map(work),recovery.filter(j=>j.project===id).map(interrupted),d.decisions.filter(r=>r.project===id).map(decision),
      section(t.ws_notes),p.notes.length?p.notes.map(x=>note(s,x)):small(t.ws_no_notes),
      small(t.ws_recipes+" · "+p.recipes),p.lessons.length?section(t.ws_linked_lessons):null,p.lessons.map(x=>note(s,x))];
    if(s.page==="agent"&&a) return [head(a.label),small(a.role),d.jobs.filter(j=>j.agent===id).map(work),recovery.filter(j=>j.agent===id).map(interrupted),
      el("p",{},a.separate?t.ws_own:t.ws_shared),["openbot","council"].includes(a.app)?null:
        action(a.separate?t.ws_share:t.ws_separate,()=>send(s,id,a.separate?"share":"separate")),
      d.decisions.filter(r=>r.agent===id).map(decision),d.journal.filter(e=>e.agent===id).reverse().map(e=>el("p",{},e.text))];
    if(s.page==="agents") return [head(t.ws_members),d.agents.length?d.agents.map(x=>action(x.label+" · "+
      (d.jobs.some(j=>j.agent===x.id)?t.ws_working:t.ws_rest),nav("agent",x.id))):small(t.ws_no_agents),
      section(t.ws_records),d.journal.slice().reverse().map(x=>el("p",{},name(x.agent)+" · "+x.text))];
    if(s.page==="projects") return [head(t.ws_benches),d.projects.length?d.projects.map(x=>
      action(pretty(x.id)+(x.closed?" · "+t.ws_archive:""),nav("project",x.id))):small(t.ws_no_projects),actionLink()];
    const recipe=r=>el("div",{class:"ws-row"},[note(s,r.path),small(r.path),
      r.reason?small(P.fill(t["ws_reason_"+r.reason],{n:r.ignored})):null,
      small(P.fill(t.ws_signals,{o:r.opened?new Date(r.opened).toLocaleDateString():t.ws_no_record,
        a:r.applied,h:r.helped}))]);
    if(s.page==="lessons") return [head(t.ws_lessons),d.lessons.length?d.lessons.map(x=>note(s,x)):small(t.ws_no_lessons),
      small(P.fill(t.ws_mute,{n:d.muted})),small(d.reuse.eligible?P.fill(t.ws_stats,{n:d.reuse.eligible,a:d.reuse.applied,h:d.reuse.helped}):t.ws_early),
      small(t.ws_backup+" · "+t["ws_"+d.state_backup]),
      section(t.ws_review),small(t.ws_review_info),
      (d.review||[]).map(recipe),d.review?.length?null:small(t.ws_no_review),
      d.other_recipes?.length?el("details",{},[el("summary",{},t.ws_other_recipes),
        d.other_recipes.map(recipe)]):null];
    const consent=()=>el("article",{class:"ws-row"},[el("p",{},d.open?t.ws_open:t.ws_ask),
      el("div",{class:"ws-actions"},[action(d.open?t.ws_ask_again:t.ws_open_all,()=>send(s,"all",d.open?"ask":"open"),"ikincil")]),
      d.open?small(t.ws_ask_info):null]);
    const now=new Date(), hour=now.getHours(), waiting=d.decisions.filter(r=>r.status==="pending");
    const earlier=d.decisions.filter(r=>r.status==="later"), history=d.decisions.filter(r=>!["pending","later"].includes(r.status));
    return [small(now.toLocaleDateString("tr-TR",{weekday:"long",day:"numeric",month:"long",year:"numeric"})),
      head(hour<12?t.ws_morning:hour<18?t.ws_day:t.ws_evening),el("p",{class:"ws-lead"},waiting.length?t.ws_wait:t.ws_clear),
      waiting.map(decision),recovery.length?section(t.ws_recovery):null,recovery.map(interrupted),
      d.jobs.length?section(t.ws_activity):null,d.jobs.map(work),
      !d.projects.length?small(t.ws_no_projects):null,!d.agents.length?small(t.ws_no_agents):null,
      action(t.ws_lessons,nav("lessons")),action(t.ws_other,nav("projects")),action(t.ws_members,nav("agents")),
      earlier.length?section(t.ws_hold):null,earlier.map(decision),
      d.agents.length?section(t.ws_permissions):null,d.agents.length?consent():null,history.length?section(t.ws_history):null,history.slice().reverse().map(decision)];
  }
  function actionLink(){ return el("a",{href:"#geri-cekilenler",class:"ws-link"},t.ws_undo); }
  function draw(s){
    const pending=s.data.decisions.filter(r=>r.status==="pending");
    P.rebuild(s.root,()=>{
      s.root.appendChild(el("div",{class:"ws"},[el("section",{class:"ws-floor"},[
        el("h1",{},t.ws_title),wheel(s,pending)]),el("section",{class:"ws-aside","data-scroll":"ws-side"},
        [s.page!=="desk"?action("← "+t.ws_back,()=>select(s,"desk"),"ws-return"):null,
         s.error?el("p",{role:"alert"},t.ws_problem):null,detail(s)])]));
    });
  }
  P.sections.workshop={
    render(root,data){const s={root,data,page:"desk",request:0};states.set(root,s);draw(s);},
    update(root,data){const s=states.get(root);if(!s)return this.render(root,data);s.data=data;draw(s);}
  };
})();
