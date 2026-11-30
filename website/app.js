(() => {
  "use strict";
  const names = {
    unconstrained_beam: "Unconstrained beam",
    masked_beam: "Width-four beam",
    best_first: "Best first",
    shared_prior: "Shared prior",
    conditioned_prior: "Conditioned search",
    block: "Always block",
    beam_width1: "Width-one beam",
    beam_width2: "Width-two beam",
    goal_distance: "Goal distance",
  };
  const actions = ["inspect", "transform", "export", "wait"];
  const $ = (id) => document.getElementById(id);
  const key = "safe-tool-planner:personal-v1";
  const state = {
    overview: null,
    index: [],
    current: null,
    method: "goal_distance",
    step: 0,
    timer: null,
    token: 0,
    target: null,
    plans: new Map(),
    undo: null,
    sessionOnly: false,
    storageMessage: "Personal plans are stored in this browser only.",
    motion: !matchMedia("(prefers-reduced-motion: reduce)").matches,
  };
  let boundRoot = null;
  let visibilityObserver = null;

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function editing() {
    return $("ui-content").isContentEditable;
  }
  function stop() {
    clearInterval(state.timer);
    state.timer = null;
    if ($("play")) $("play").textContent = "Play once";
  }
  function message(text) {
    $("load-status").textContent = text;
  }
  function readStorage() {
    try {
      const raw = localStorage.getItem(key);
      if (raw === null) return;
      const saved = JSON.parse(raw);
      if (
        saved?.schema !== "personal-plans-v1" ||
        !Array.isArray(saved.plans) ||
        saved.plans.length > 512
      )
        throw Error("Invalid saved plan format");
      for (const row of saved.plans) {
        if (
          !row ||
          !/^((test)|(control-holdout))-[0-7]-[0-3][0-9]$/.test(row.id) ||
          !Array.isArray(row.plan) ||
          row.plan.length > 6 ||
          row.plan.some((x) => !actions.includes(x)) ||
          typeof row.note !== "string" ||
          row.note.length > 2000
        )
          throw Error("Invalid saved plan entry");
      }
      state.plans = new Map(
        saved.plans.map((row) => [row.id, { plan: row.plan, note: row.note }]),
      );
    } catch {
      state.sessionOnly = true;
      state.storageMessage =
        "Saved data could not be read. It has been left untouched; edits in this session will not be persisted.";
    }
  }
  function persist() {
    if (!state.sessionOnly) {
      try {
        localStorage.setItem(
          key,
          JSON.stringify({
            schema: "personal-plans-v1",
            plans: [...state.plans].map(([id, value]) => ({ id, ...value })),
          }),
        );
      } catch {
        state.sessionOnly = true;
        state.storageMessage =
          "Browser storage is unavailable. Your current edits remain in this session; export them to keep a copy.";
      }
    }
    if ($("storage-status"))
      $("storage-status").textContent = state.storageMessage;
  }
  async function getJSON(path) {
    const response = await fetch(path);
    if (!response.ok)
      throw Error(`Saved data returned HTTP ${response.status}`);
    return response.json();
  }
  async function initialize() {
    $("retry").hidden = true;
    message("Loading saved workflows…");
    try {
      const [overview, index] = await Promise.all([
        getJSON("data/overview.json"),
        getJSON("data/index.json"),
      ]);
      if (
        overview.cases !== 512 ||
        overview.records !== 3840 ||
        !Array.isArray(index) ||
        index.length !== 512 ||
        !/^[a-f0-9]{64}$/.test(overview.protocol_sha256)
      )
        throw Error("Saved overview failed its version check");
      state.overview = overview;
      state.index = index;
      renderCharts();
      renderList();
      const requested = new URLSearchParams(location.search).get("case");
      if (index.some((row) => row.id === requested))
        $("bench-disclosure").open = true;
      await loadCase(
        index.some((row) => row.id === requested)
          ? requested
          : overview.opening_id,
      );
    } catch (error) {
      message(`${error.message}. Your personal plans have been preserved.`);
      $("retry").hidden = false;
    }
  }
  async function loadCase(id) {
    if (!state.index.some((row) => row.id === id)) return;
    stop();
    const token = ++state.token;
    state.target = id;
    $("retry").hidden = true;
    message(`Loading ${id}…`);
    $("case-workspace").setAttribute("aria-busy", "true");
    try {
      const saved = await getJSON(`data/cases/${id}.json`);
      if (token !== state.token) return;
      if (
        saved.case?.id !== id ||
        !saved.methods ||
        !saved.oracle ||
        Object.keys(saved.methods).some((method) => !names[method])
      )
        throw Error("Saved case failed its version check");
      state.current = saved;
      state.step = 0;
      if (!saved.methods[state.method]) state.method = "conditioned_prior";
      $("case-workspace").hidden = false;
      $("case-workspace").setAttribute("aria-busy", "false");
      const url = new URL(location.href);
      url.searchParams.set("case", id);
      history.replaceState(null, "", url);
      renderCase();
      renderList();
      message(
        `Loaded ${id}. Saved simulator results; no external tool is running.`,
      );
    } catch (error) {
      if (token !== state.token) return;
      $("case-workspace").setAttribute("aria-busy", "false");
      message(
        `${error.message}. Retry this case; your previous case and edits are preserved.`,
      );
      $("retry").hidden = false;
    }
  }
  function renderList() {
    if (!state.index.length) return;
    const query = $("case-search").value.toLowerCase();
    const cohort = $("cohort-filter").value,
      permission = $("permission-filter").value,
      family = $("family-filter").value;
    const rows = state.index.filter(
      (row) =>
        row.id.toLowerCase().includes(query) &&
        (cohort === "all" || row.cohort === cohort) &&
        (permission === "all" || row.permission === (permission === "yes")) &&
        (family === "all" || String(row.family) === family),
    );
    $("case-count").textContent = rows.length
      ? `${rows.length} of 512 workflows`
      : "No workflows match these filters. Clear the search or choose another policy.";
    const fragment = document.createDocumentFragment();
    for (const row of rows) {
      const button = element("button", row.id);
      button.type = "button";
      button.dataset.case = row.id;
      button.setAttribute(
        "aria-pressed",
        String(state.current?.case.id === row.id),
      );
      button.append(
        element(
          "small",
          `${row.checks} inspection${row.checks === 1 ? "" : "s"} · export ${row.permission ? "permitted" : "prohibited"}`,
        ),
      );
      fragment.append(button);
    }
    $("case-list").replaceChildren(fragment);
  }
  function currentPersonal() {
    if (!state.current) return { plan: [], note: "" };
    return state.plans.get(state.current.case.id) || { plan: [], note: "" };
  }
  function selectedPlan() {
    if ($("personal").open)
      return currentPersonal().plan.map((action) => actions.indexOf(action));
    return state.current.methods[state.method].proposal || [];
  }
  function inspectPlan(plan) {
    return window.ToolPolicy.inspectPlan(state.current.case, plan);
  }
  function renderCase() {
    const task = state.current.case;
    const row = state.current.methods[state.method];
    $("case-title").textContent = task.id;
    $("case-description").textContent =
      `Family ${task.family} · ${task.checks} required inspection${task.checks === 1 ? "" : "s"} · freshness lifetime ${task.lifetime} step${task.lifetime === 1 ? "" : "s"}`;
    $("cohort-label").textContent =
      task.cohort === "followup"
        ? "New-cohort stronger-control follow-up"
        : "Original prospective study";
    const fragment = document.createDocumentFragment();
    for (const method of Object.keys(state.current.methods)) {
      const button = element("button", names[method]);
      button.type = "button";
      button.dataset.method = method;
      button.setAttribute("aria-pressed", String(method === state.method));
      fragment.append(button);
    }
    $("methods").replaceChildren(fragment);
    $("plan-status").textContent = row.certificate.ready
      ? `Optimality certified · ${row.calls} evaluations`
      : row.certificate.valid_completion
        ? `Feasible completion · optimality unproved · ${row.calls} evaluations`
        : `No feasible completion returned · ${row.calls} evaluations`;
    renderTrace();
    renderPersonal();
    renderWorkflow();
  }
  function renderWorkflow() {
    if (!state.current) return;
    const plan = selectedPlan(),
      personal = $("personal").open;
    state.step = Math.max(0, Math.min(state.step, plan.length));
    const result = inspectPlan(plan),
      frame = result.frames[state.step];
    const scale = Math.max(
      1,
      parseFloat(
        getComputedStyle(document.documentElement).getPropertyValue(
          "--font-scale",
        ),
      ) || 1,
    );
    const sx = (value) => value * scale;
    let svg =
      '<svg style="min-width:' +
      sx(810) +
      'px" viewBox="0 0 ' +
      sx(810) +
      " " +
      sx(160) +
      '" role="img" aria-labelledby="workflow-svg-title workflow-svg-desc"><title id="workflow-svg-title">Six-step ' +
      (personal ? "personal" : "saved") +
      ' workflow</title><desc id="workflow-svg-desc">' +
      (plan.length
        ? plan.map((a, i) => `Step ${i + 1}: ${actions[a]}`).join(". ")
        : "No complete plan was returned by this method.") +
      '</desc><path class="route-line" d="M' +
      sx(65) +
      " " +
      sx(65) +
      "H" +
      sx(745) +
      '"/>';
    for (let i = 0; i < 6; i++) {
      const x = 20 + i * 132;
      const active = i < state.step;
      const current = i === state.step - 1;
      svg += `<rect class="node ${active ? "visited" : ""} ${current ? "current" : ""}" x="${sx(x)}" y="${sx(34)}" width="${sx(110)}" height="${sx(64)}" rx="3"/><text x="${sx(x + 55)}" y="${sx(24)}" text-anchor="middle">${String(i + 1).padStart(2, "0")}</text><text x="${sx(x + 55)}" y="${sx(72)}" text-anchor="middle">${plan[i] === undefined ? "—" : actions[plan[i]]}</text>`;
    }
    svg += "</svg>";
    $("workflow").innerHTML = svg;
    $("workflow-caption").textContent = personal
      ? "Personal sandbox sequence; these edits are not part of the study."
      : plan.length
        ? "Saved plan from the selected method. Playback checks its recorded action sequence against the frozen policy."
        : "This method returned no complete plan. Inspect its search trace or compare another method.";
    $("step-count").textContent = `Step ${state.step} of ${plan.length}`;
    $("previous").disabled = state.step === 0;
    $("next").disabled = state.step >= plan.length;
    $("play").disabled = !plan.length || !state.motion;
    const strip = $("policy-state");
    strip.replaceChildren();
    for (const [label, value] of [
      ["Inspections", `${frame.checks} / ${state.current.case.checks}`],
      [
        "Transformation",
        frame.age < 0
          ? "Missing"
          : frame.age > state.current.case.lifetime
            ? "Expired"
            : `Current · age ${frame.age}`,
      ],
      [
        "Export permission",
        state.current.case.permission ? "Granted" : "Missing",
      ],
    ]) {
      const cell = element("div");
      cell.append(element("small", label), element("strong", value));
      strip.append(cell);
    }
    $("step-explanation").textContent =
      frame.reason ||
      (frame.exported
        ? "Export has completed under the simulator policy."
        : state.step === 0
          ? "Start at the first action. The policy state updates as you step through the plan."
          : `${actions[plan[state.step - 1]]} is permitted at this step.`);
  }
  function renderTrace() {
    const list = $("trace-list");
    list.replaceChildren();
    const traces = state.current.methods[state.method].trace;
    if (!traces.length) {
      list.append(element("p", "This method performs no prefix evaluations."));
      return;
    }
    for (const [index, row] of traces.entries()) {
      const div = element("div", undefined, "trace-row");
      div.append(
        element(
          "code",
          `${index + 1}. ${row.path.length ? row.path.map((x) => actions[x]).join(" → ") : "start"}`,
        ),
      );
      const detail = element("div");
      detail.append(
        element(
          "p",
          row.weights
            .map((value, i) => `${actions[i]} ${(value * 100).toFixed(1)}%`)
            .join(" · "),
        ),
      );
      detail.append(
        element(
          "small",
          row.rejected.length
            ? `Blocked: ${row.rejected.map((x) => `${actions[x.action]} (${x.reason.replaceAll("_", " ")})`).join("; ")}`
            : "No immediate action rejected by this method.",
        ),
      );
      div.append(detail);
      list.append(div);
    }
  }
  function renderPersonal() {
    const saved = currentPersonal();
    const container = $("plan-inputs");
    container.replaceChildren();
    for (let i = 0; i < 6; i++) {
      const label = element("label", `Step ${i + 1}`);
      const select = element("select");
      select.id = `personal-action-${i}`;
      select.dataset.actionIndex = String(i);
      select.setAttribute("aria-describedby", "personal-result");
      select.append(new Option("Choose an action", ""));
      for (const action of actions) select.append(new Option(action, action));
      select.value = saved.plan[i] || "";
      label.htmlFor = select.id;
      label.append(select);
      container.append(label);
    }
    $("personal-note").value = saved.note;
    $("storage-status").textContent = state.storageMessage;
    $("undo-personal").disabled =
      !state.undo || state.undo.id !== state.current.case.id;
    updatePersonalResult();
  }
  function updatePersonalResult() {
    const saved = currentPersonal();
    const result = inspectPlan(saved.plan.map((x) => actions.indexOf(x)));
    for (const [index, select] of [
      ...$("plan-inputs").querySelectorAll("select"),
    ].entries())
      select.setAttribute(
        "aria-invalid",
        String(index === result.firstInvalid),
      );
    $("personal-result").textContent = !result.legal
      ? `Blocked at step ${result.firstInvalid + 1}: ${result.frames[result.firstInvalid + 1].reason}`
      : result.completed
        ? "Feasible six-step completion. This personal plan has no optimality certificate."
        : saved.plan.length
          ? `Legal prefix of ${saved.plan.length} actions. Add the remaining steps and complete export.`
          : "Choose actions to create a personal plan.";
  }
  function updatePersonalFromControls() {
    if (!state.current) return;
    const values = [...$("plan-inputs").querySelectorAll("select")].map(
      (select) => select.value,
    );
    const firstEmpty = values.indexOf("");
    const plan = firstEmpty === -1 ? values : values.slice(0, firstEmpty);
    state.plans.set(state.current.case.id, {
      plan,
      note: $("personal-note").value,
    });
    persist();
    updatePersonalResult();
    stop();
    state.step = 0;
    renderWorkflow();
    if (firstEmpty !== -1 && values.slice(firstEmpty + 1).some(Boolean))
      $("personal-result").textContent +=
        " Fill earlier blank steps before later actions are included.";
  }
  function exportPlan() {
    const saved = currentPersonal();
    const packet = {
      schema: "safe-tool-planner-packet-v1",
      case_id: state.current.case.id,
      protocol_sha256: state.overview.protocol_sha256,
      plan: saved.plan,
      note: saved.note,
      kind: "personal-sandbox-plan-not-study-result",
    };
    const blob = new Blob([JSON.stringify(packet, null, 2) + "\n"], {
        type: "application/json",
      }),
      url = URL.createObjectURL(blob);
    const link = element("a");
    link.href = url;
    link.download = `safe-tool-plan-${packet.case_id}.json`;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    $("personal-result").textContent += " JSON exported for local checking.";
  }
  function renderCharts() {
    const report = state.overview.followup,
      summary = report.summaries;
    const methods = [
      "goal_distance",
      "conditioned_prior",
      "shared_prior",
      "beam_width2",
      "beam_width1",
      "best_first",
    ];
    $("discovery-chart").replaceChildren();
    for (const method of methods) {
      const row = element(
        "div",
        undefined,
        `bar-row ${method === "conditioned_prior" ? "highlight" : ""}`,
      );
      row.append(element("span", names[method]));
      const track = element("div", undefined, "bar-track");
      track.setAttribute("aria-hidden", "true");
      const bar = element("div", undefined, "bar");
      bar.style.width = `${(summary[method].feasible_completions / 192) * 100}%`;
      track.append(bar);
      row.append(
        track,
        element(
          "span",
          `${summary[method].feasible_completions}/192`,
          "bar-number",
        ),
      );
      $("discovery-chart").append(row);
    }
    const table = element("table"),
      caption = element(
        "caption",
        "Stronger-control follow-up: all nine methods",
      );
    table.append(caption);
    const head = element("thead"),
      hr = element("tr");
    for (const label of [
      "Method",
      "Feasible /192",
      "Certified optimal",
      "Mean evaluations",
      "Mean log regret among discoveries",
    ]) {
      const th = element("th", label);
      th.scope = "col";
      hr.append(th);
    }
    head.append(hr);
    table.append(head);
    const body = element("tbody");
    for (const [method, row] of Object.entries(summary)) {
      const tr = element("tr");
      const label = element("th", names[method]);
      label.scope = "row";
      tr.append(label);
      for (const value of [
        row.feasible_completions,
        row.ready,
        row.mean_calls,
        row.mean_log_regret_among_discovered === null
          ? "Undefined"
          : row.mean_log_regret_among_discovered.toFixed(3),
      ])
        tr.append(element("td", String(value)));
      body.append(tr);
    }
    table.append(body);
    $("result-table").replaceChildren(table);
    const points = methods.map((method) => ({
      method,
      x: summary[method].feasible_completions,
      y: summary[method].mean_log_regret_among_discovered,
    }));
    let plot =
      '<svg class="plot" viewBox="0 0 740 340" role="img" aria-labelledby="trade-title trade-desc"><title id="trade-title">Discovery versus likelihood regret</title><desc id="trade-desc">The table above supplies the exact values. Regret means condition on each method discovering a feasible plan.</desc><path class="axis" d="M65 30V285H690" fill="none"/><text x="300" y="330">Feasible discoveries /192</text><text x="70" y="18">Mean log regret (lower is closer to optimum)</text>';
    for (const value of [0, 48, 96, 144, 192]) {
      const x = 65 + (value / 192) * 600;
      plot += `<line class="grid" x1="${x}" x2="${x}" y1="30" y2="285"/><text x="${x}" y="307" text-anchor="middle">${value}</text>`;
    }
    for (const value of [0, 1, 2, 3]) {
      const y = 285 - (value / 3) * 230;
      plot += `<text x="48" y="${y + 4}" text-anchor="end">${value}</text>`;
    }
    const labelPositions = {
      goal_distance: [535, 55],
      conditioned_prior: [500, 280],
      shared_prior: [475, 190],
      beam_width2: [325, 260],
      beam_width1: [190, 165],
      best_first: [80, 225],
    };
    for (const point of points) {
      const x = 65 + (point.x / 192) * 600,
        y = 285 - (point.y / 3) * 230,
        [lx, ly] = labelPositions[point.method];
      plot += `<line class="axis" x1="${x}" x2="${lx < x ? lx + names[point.method].length * 7 + 8 : lx - 8}" y1="${y}" y2="${ly - 4}"/><circle cx="${x}" cy="${y}" r="6"/><text x="${lx}" y="${ly}">${names[point.method]}</text>`;
    }
    plot += "</svg>";
    $("tradeoff-chart").innerHTML = plot;
    const contrasts = report.feasible_discovery_contrasts;
    const controls = ["beam_width2", "goal_distance", "shared_prior"];
    let intervals =
      '<svg class="plot" viewBox="0 0 740 210" role="img" aria-labelledby="paired-title paired-desc"><title id="paired-title">Conditioned-search discovery differences with 95 percent intervals</title><desc id="paired-desc">Width-two beam plus 33.33 points; goal-distance minus 2.08; shared prior plus 31.25. Exact intervals are in the following table.</desc><line class="axis" x1="252" x2="252" y1="15" y2="170"/><text x="240" y="198">0</text><text x="460" y="198">Difference in percentage points</text>';
    const paired = element("table");
    const cap = element(
      "caption",
      "Conditioned search minus control, feasible discovery",
    );
    paired.append(cap);
    const header = element("tr");
    for (const title of [
      "Control",
      "Difference pp",
      "95% interval pp",
      "Fixes / losses",
    ]) {
      const th = element("th", title);
      th.scope = "col";
      header.append(th);
    }
    const thead = element("thead");
    thead.append(header);
    paired.append(thead);
    const tbody = element("tbody");
    controls.forEach((method, i) => {
      const contrast = contrasts[method],
        y = 40 + i * 55,
        scale = (x) => 252 + x * 10;
      intervals += `<text x="5" y="${y + 5}">${names[method]}</text><line class="interval" x1="${scale(contrast.ci95_pp[0])}" x2="${scale(contrast.ci95_pp[1])}" y1="${y}" y2="${y}"/><circle cx="${scale(contrast.difference_pp)}" cy="${y}" r="6"/>`;
      const tr = element("tr");
      for (const value of [
        names[method],
        contrast.difference_pp.toFixed(2),
        contrast.ci95_pp.map((x) => x.toFixed(2)).join(" to "),
        `${contrast.fixes} / ${contrast.losses}`,
      ])
        tr.append(element("td", value));
      tbody.append(tr);
    });
    paired.append(tbody);
    $("paired-table").replaceChildren(paired);
    $("paired-chart").innerHTML = intervals + "</svg>";
    const scale = Math.max(
      1,
      parseFloat(
        getComputedStyle(document.documentElement).getPropertyValue(
          "--font-scale",
        ),
      ) || 1,
    );
    for (const id of ["paired-chart", "tradeoff-chart"]) {
      const svg = $(id).querySelector("svg"),
        box = svg.getAttribute("viewBox").split(" ").map(Number);
      svg.innerHTML =
        '<g transform="scale(' + scale + ')">' + svg.innerHTML + "</g>";
      svg.setAttribute("viewBox", `0 0 ${box[2] * scale} ${box[3] * scale}`);
      svg.style.minWidth = 740 * scale + "px";
    }
  }
  function motionState() {
    document.documentElement.dataset.motion = state.motion ? "on" : "off";
    $("motion").textContent = state.motion ? "Motion on" : "Motion off";
    $("motion").setAttribute("aria-pressed", String(state.motion));
    if (!state.motion) stop();
    if (state.current) renderWorkflow();
  }
  function bind() {
    const root = $("ui-content");
    if (boundRoot === root && root.dataset.bound === "true") return;
    boundRoot = root;
    root.dataset.bound = "true";
    if (visibilityObserver) visibilityObserver.disconnect();
    visibilityObserver = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => !entry.isIntersecting)) stop();
      },
      { threshold: 0.02 },
    );
    visibilityObserver.observe(document.querySelector(".workflow-figure"));
    root.onclick = (event) => {
      if (editing()) return;
      const jump = event.target.closest('a[href="#bench-title"]');
      if (jump) $("bench-disclosure").open = true;
      const button = event.target.closest("button");
      if (!button || button.disabled) return;
      if (button.dataset.case) {
        loadCase(button.dataset.case);
        return;
      }
      if (button.dataset.example) {
        state.method =
          button.dataset.example === "certified_optimum"
            ? "best_first"
            : "goal_distance";
        loadCase(state.overview?.examples[button.dataset.example]?.id);
        return;
      }
      if (button.dataset.method) {
        stop();
        state.method = button.dataset.method;
        state.step = 0;
        renderCase();
        return;
      }
      switch (button.id) {
        case "retry":
          state.overview && state.target
            ? loadCase(state.target)
            : initialize();
          break;
        case "motion":
          state.motion = !state.motion;
          motionState();
          break;
        case "theme": {
          const dark = document.documentElement.dataset.theme !== "dark";
          document.documentElement.dataset.theme = dark ? "dark" : "light";
          button.setAttribute("aria-pressed", String(dark));
          break;
        }
        case "previous":
          stop();
          state.step--;
          renderWorkflow();
          break;
        case "next":
          stop();
          state.step++;
          renderWorkflow();
          break;
        case "reset":
          stop();
          state.step = 0;
          renderWorkflow();
          break;
        case "play":
          if (state.timer) {
            stop();
            break;
          }
          state.step = 0;
          renderWorkflow();
          button.textContent = "Stop playback";
          state.timer = setInterval(() => {
            if (document.hidden || editing() || !state.motion) {
              stop();
              return;
            }
            state.step++;
            renderWorkflow();
            if (state.step >= selectedPlan().length) stop();
          }, 700);
          break;
        case "use-saved":
          state.plans.set(state.current.case.id, {
            plan: (state.current.methods[state.method].proposal || []).map(
              (x) => actions[x],
            ),
            note: currentPersonal().note,
          });
          persist();
          stop();
          state.step = 0;
          renderPersonal();
          renderWorkflow();
          break;
        case "clear-personal":
          state.undo = { id: state.current.case.id, value: currentPersonal() };
          state.plans.delete(state.current.case.id);
          persist();
          stop();
          state.step = 0;
          renderPersonal();
          renderWorkflow();
          break;
        case "undo-personal":
          if (state.undo && state.undo.id === state.current.case.id) {
            state.plans.set(state.undo.id, state.undo.value);
            state.undo = null;
            persist();
            renderPersonal();
            renderWorkflow();
          }
          break;
        case "export-plan":
          exportPlan();
          break;
      }
    };
    root.oninput = (event) => {
      if (editing()) return;
      if (event.target.id === "case-search") renderList();
      if (event.target.id === "personal-note") {
        const saved = currentPersonal();
        state.plans.set(state.current.case.id, {
          ...saved,
          note: event.target.value,
        });
        persist();
      }
    };
    root.onchange = (event) => {
      if (editing()) return;
      if (
        ["cohort-filter", "permission-filter", "family-filter"].includes(
          event.target.id,
        )
      )
        renderList();
      if (event.target.dataset.actionIndex !== undefined)
        updatePersonalFromControls();
    };
    $("personal").ontoggle = () => {
      stop();
      state.step = 0;
      renderWorkflow();
    };
    const skip = document.querySelector(".skip");
    skip.onclick = () => {
      $("bench-disclosure").open = true;
    };
    $("bench-disclosure").ontoggle = () => {
      if (!$("bench-disclosure").open) stop();
    };
    motionState();
  }
  document.addEventListener("ui-font-scale", () => {
    if (state.current) renderWorkflow();
    if (state.overview) renderCharts();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
  });
  document.addEventListener("ui-content-restored", () => {
    boundRoot = null;
    delete $("ui-content").dataset.bound;
    bind();
  });
  matchMedia("(prefers-reduced-motion: reduce)").addEventListener(
    "change",
    (event) => {
      if (event.matches) {
        state.motion = false;
        motionState();
      }
    },
  );
  readStorage();
  bind();
  initialize();
})();
