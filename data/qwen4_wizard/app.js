"use strict";

const byId = (id) => document.getElementById(id);
const text = (id, value) => { byId(id).textContent = value; };
const show = (id, visible) => { byId(id).hidden = !visible; };
const format = (template, values) => template.replace(/\{(\w+)\}/g, (_, key) => values[key]);
const number = new Intl.NumberFormat("en", { maximumFractionDigits: 2 });
const fileSize = (value) => `${number.format(value)} GB`;

function fact(label, value) {
  const box = document.createElement("div");
  const key = document.createElement("dt");
  const definition = document.createElement("dd");
  key.textContent = label;
  definition.textContent = value;
  box.append(key, definition);
  return box;
}

async function setup() {
  const response = await fetch("setup", { cache: "no-store" });
  if (!response.ok) throw new Error();
  const { data, copy, machine } = await response.json();
  document.title = copy.title;
  document.querySelectorAll("[data-copy]").forEach((element) => {
    element.textContent = copy[element.dataset.copy];
  });
  const ram = byId("ram");
  const goal = byId("goal");
  ram.add(new Option(copy.ram_placeholder, ""));
  for (const value of Object.keys(data.ram)) ram.add(new Option(fileSize(value), value));
  for (const [key, label] of Object.entries(data.goals)) goal.add(new Option(label, key));
  text("gpu", machine.gpu || copy.unknown_gpu);
  text("ram-visible", `${number.format(machine.ram_gib)} GiB`);
  text("free-disk", fileSize(machine.free_gb));
  byId("troubleshooting").href = data.links.guide + "#troubleshooting";
  byId("recipe-link").href = data.links.guide + "#recommended-strix-halo-recipes";
  byId("smaller-link").href = data.links.smaller_model;
  byId("help-link").href = data.links.setup_rescue;
  byId("guide-link").href = data.links.guide;
  byId("builder-link").href = data.links.config_builder;
  byId("discussion-link").href = data.links.discussions;

  let current = {};
  let changing = false;
  let refreshing = false;
  let revision = 0;
  let profile;

  function select() {
    const advice = data.ram[ram.value];
    const measured = Number(ram.value) === data.measured_ram_gb;
    profile = advice?.profile === "by-goal"
      ? data.recipes.find((item) => item.goal === goal.value)
      : advice?.profile ? data.starting_profile : null;
    const automatic = Boolean(profile?.backend === "llamacpp" && machine.gpu);
    text("machine-note", !machine.gpu ? copy.machine_gpu : !advice ? ""
      : !measured ? (profile ? copy.machine_other : "")
      : machine.os === "ubuntu-24.04" ? copy.machine_ok : copy.machine_os);
    show("troubleshooting", !machine.gpu);
    show("select-note", !advice);
    show("result", Boolean(advice));
    show("smaller-link", Boolean(advice && !profile));
    show("recipe-link", Boolean(profile));
    show("command", Boolean(profile));
    show("model-files", Boolean(profile));
    show("discussions", Boolean(profile && !measured));
    show("copy-command", Boolean(profile));
    show("download", automatic);
    show("server", automatic);
    show("connect", automatic && data.opencode.includes(profile?.id));
    text("copy-status", "");
    text("config-status", "");
    if (advice) {
      text("evidence", measured ? data.labels.measured : data.labels.starting_point);
      text("advice", advice.text + (goal.value === "code" && advice.code_note ? " " + advice.code_note : ""));
      const details = [];
      if (profile) {
        details.push(fact(copy.model, profile.model), fact(copy.runtime, profile.runtime),
          fact(copy.download_size, fileSize(profile.download_gb.value)),
          fact(copy.disk_plan, profile.free_disk_gb.value === null
            ? copy.disk_over : fileSize(profile.free_disk_gb.value)));
        if (measured) details.push(fact(copy.peak_gtt, `${number.format(profile.peak_gtt_gib.value)} GiB`));
      }
      byId("recipe-facts").replaceChildren(...details);
      const files = (profile?.artifacts || []).map((name) => {
        const item = document.createElement("li");
        item.textContent = name;
        return item;
      });
      byId("file-list").replaceChildren(...files);
      text("recipe-note", profile?.backend === "ollama"
        ? [profile.result_text, copy.ollama_manual].join(" ") : (profile?.result_text || ""));
      byId("command").firstElementChild.textContent = profile?.command || "";
      if (automatic) {
        const bytes = profile.artifacts.reduce((sum, name) => sum + data.artifacts[name].bytes, 0);
        text("download-size", format(copy.download_intro, {
          size: fileSize(profile.download_gb.value), minutes: Math.round(bytes * 8 / 100_000_000 / 60),
        }));
        byId("runtime-link").href = profile.runtime_source;
      }
    }
    renderStatus();
  }

  function renderStatus() {
    const { phase, code, busy, opencode, tok_s } = current;
    const same = current.profile === profile?.id || !current.profile;
    const waiting = changing || busy === true;
    const copyable = same && Boolean(opencode);
    ram.disabled = waiting;
    goal.disabled = waiting;
    byId("download-start").disabled = waiting;
    byId("start").disabled = waiting;
    byId("pause").disabled = changing || !same || !["downloading", "checking"].includes(phase);
    byId("stop").disabled = changing || !same || !["starting", "running", "verifying-start"].includes(phase);
    byId("copy-config").disabled = !copyable;
    show("config", copyable);
    byId("config").firstElementChild.textContent = copyable ? JSON.stringify(opencode, null, 2) : "";
    const message = phase === "error" ? (copy.errors[code] || copy.errors.operation)
      : format(copy.phases[phase] || "", { tok_s });
    if (byId("job-status").textContent !== (same ? message : "")) text("job-status", same ? message : "");
  }

  async function refresh() {
    if (changing || refreshing) return;
    refreshing = true;
    const observed = revision;
    try {
      const result = await fetch("state", { cache: "no-store" });
      if (!result.ok) throw new Error();
      const state = await result.json();
      if (observed !== revision) return;
      current = state;
      if (state.busy && (ram.value !== state.ram || goal.value !== state.goal)) {
        ram.value = state.ram;
        goal.value = state.goal;
        select();
      }
    } catch {
      if (observed !== revision) return;
      current = { phase: "error", code: "connection" };
    } finally {
      refreshing = false;
    }
    renderStatus();
  }

  async function act(action) {
    if (changing) return;
    changing = true;
    revision += 1;
    renderStatus();
    try {
      const result = await fetch(action, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ram: ram.value, goal: goal.value }),
      });
      current = await result.json();
    } catch {
      current = { phase: "error", code: "connection" };
    } finally {
      changing = false;
      renderStatus();
    }
  }

  async function copyToClipboard(value, status) {
    try {
      await navigator.clipboard.writeText(value);
      text(status, copy.copied);
    } catch {
      text(status, copy.copy_failed);
    }
  }

  ram.addEventListener("change", select);
  goal.addEventListener("change", select);
  byId("download-start").addEventListener("click", () => act("download"));
  byId("pause").addEventListener("click", () => act("pause"));
  byId("start").addEventListener("click", () => act("start"));
  byId("stop").addEventListener("click", () => act("stop"));
  byId("copy-command").addEventListener("click", () => copyToClipboard(profile.command, "copy-status"));
  byId("copy-config").addEventListener("click", () => copyToClipboard(byId("config").textContent, "config-status"));
  select();
  show("setup", true);
  show("load-status", false);
  await refresh();
  setInterval(refresh, 1000);
}

setup().catch(() => {
  byId("load-status").firstElementChild.hidden = true;
  show("load-error", true);
});
