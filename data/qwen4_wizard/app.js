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
    show("model-files", Boolean(profile));
    show("discussions", Boolean(profile && !measured));
    show("download", automatic);
    const radeonCheck = automatic && Boolean(profile?.radeon_check);
    const config = data.opencode?.[profile?.id]?.config;
    show("server", radeonCheck);
    show("download-runtime", radeonCheck);
    show("q8-check", automatic && !radeonCheck);
    show("daily", Boolean(profile));
    show("connect", Boolean(config));
    text("config-status", "");
    if (config) byId("config").firstElementChild.textContent = JSON.stringify(config, null, 2);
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
        const directory = profile.artifact_dirs?.[name];
        item.textContent = directory ? `${directory}/${name}` : name;
        return item;
      });
      byId("file-list").replaceChildren(...files);
      text("recipe-note", profile?.result_text || "");
      if (profile) {
        const gguf = profile.backend === "llamacpp";
        text("workdir", machine.folder);
        text("manual-note", gguf ? copy.manual_gguf : copy.manual_ollama);
        show("runtime-link", gguf);
        if (gguf) byId("runtime-link").href = profile.runtime_source;
        byId("preparation").replaceChildren(...(profile.preparation || []).map(commandBlock));
        byId("command").replaceChildren(commandBlock({ command: profile.command }));
        byId("first-request").replaceChildren(commandBlock(profile.first_request));
      }
      if (automatic) {
        let bytes = profile.artifacts.reduce((sum, name) => sum + data.artifacts[name].bytes, 0);
        if (radeonCheck) bytes += data.self_test_runtime.bytes;
        text("download-size", format(copy.download_intro, {
          size: fileSize(bytes / 1e9), minutes: Math.round(bytes * 8 / 100_000_000 / 60),
        }));
      }
    }
    renderStatus();
  }

  function renderStatus() {
    const { phase, code, busy, tok_s } = current;
    const same = current.profile === profile?.id || !current.profile;
    const waiting = changing || busy === true;
    ram.disabled = waiting;
    goal.disabled = waiting;
    byId("download-start").disabled = waiting;
    byId("start").disabled = waiting;
    byId("pause").disabled = changing || !same || !["downloading", "checking"].includes(phase);
    byId("stop").disabled = changing || !same || !["starting", "verifying-start"].includes(phase);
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
      status.textContent = copy.copied;
    } catch {
      status.textContent = copy.copy_failed;
    }
  }

  function commandBlock(step) {
    const block = document.createElement("div");
    if (step.text) {
      const instructions = document.createElement("p");
      instructions.textContent = step.text;
      block.append(instructions);
    }
    const pre = document.createElement("pre");
    const code = document.createElement("code");
    code.textContent = step.command;
    pre.append(code);
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = copy.copy_command;
    const status = document.createElement("p");
    status.setAttribute("role", "status");
    button.addEventListener("click", () => copyToClipboard(step.command, status));
    block.append(pre, button, status);
    if (step.source) {
      const link = document.createElement("a");
      link.href = data.links.guide + "#" + step.source.split("#")[1];
      link.textContent = copy.manual_source;
      block.append(link);
    }
    return block;
  }

  ram.addEventListener("change", select);
  goal.addEventListener("change", select);
  byId("download-start").addEventListener("click", () => act("download"));
  byId("pause").addEventListener("click", () => act("pause"));
  byId("start").addEventListener("click", () => act("start"));
  byId("stop").addEventListener("click", () => act("stop"));
  byId("copy-config").addEventListener("click", () => copyToClipboard(
    byId("config").textContent, byId("config-status")));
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
