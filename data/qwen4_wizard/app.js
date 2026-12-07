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
  const system = byId("system");
  const goal = byId("goal");
  ram.add(new Option(copy.ram_placeholder, ""));
  system.add(new Option(copy.linux_label, "linux"));
  system.add(new Option(copy.windows_label, "windows"));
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
  byId("windows-smaller").href = data.links.smaller_model;
  const sizes = new Intl.NumberFormat("en", {
    minimumFractionDigits: data.file_size_gb.decimal_places,
    maximumFractionDigits: data.file_size_gb.decimal_places,
  });
  const gbNumber = (bytes) => sizes.format(bytes / data.file_size_gb.bytes_per_gb);
  const gb = (bytes) => gbNumber(bytes) + " GB";

  let current = {};
  let notice = "";
  let changing = false;
  let refreshing = false;
  let revision = 0;
  let profile;

  function select() {
    const advice = data.ram[ram.value];
    const windows = system.value === "windows";
    const measured = Number(ram.value) === data.measured_ram_gb;
    profile = windows ? null : advice?.profile === "by-goal"
      ? data.recipes.find((item) => item.goal === goal.value)
      : advice?.profile ? data.starting_profile : null;
    const automatic = Boolean(profile?.backend === "llamacpp" && machine.gpu
      && data.linux_check_supported_ram.includes(ram.value));
    const radeonCheck = automatic && Boolean(profile?.radeon_check);
    const dailyRun = automatic && Boolean(profile?.daily_run);
    const config = data.opencode?.[profile?.id]?.config;
    const ollama = profile?.backend === "ollama";

    text("machine-note", !machine.gpu ? copy.machine_gpu : !advice ? ""
      : format(copy.machine_ok, { gpu: machine.gpu, os: copy.platforms[machine.os] || machine.os, ram: ram.value }));
    show("troubleshooting", !machine.gpu);
    show("select-note", !advice);
    show("result", Boolean(advice) && !windows);
    show("windows-result", Boolean(advice) && windows);
    show("smaller-link", Boolean(advice && !profile));
    show("recipe-link", Boolean(profile));
    show("model-files", Boolean(profile));
    show("discussions", Boolean(profile && (!machine.gpu || !measured)));
    text("discussion-note", !machine.gpu || ram.value === "192"
      ? data.labels.unsupported_gpu : data.labels.discussion_prompt);
    show("download", automatic);
    show("server", radeonCheck || dailyRun);
    show("radeon-run", radeonCheck);
    show("daily-run", dailyRun);
    show("q8-check", automatic && !radeonCheck);
    show("daily", Boolean(profile));
    show("connect", Boolean(config));
    show("ollama-details", ollama);

    if (advice && windows) {
      const smaller = data.windows.smaller_model_ram.includes(ram.value);
      text("windows-advice", smaller ? data.windows.small_text : data.windows.text);
      show("windows-smaller", smaller);
      byId("windows-steps").replaceChildren(...(smaller ? [] : data.windows.steps).map((step) => {
        const item = document.createElement("li");
        item.textContent = step;
        return item;
      }));
    }

    if (advice && !windows) {
      text("evidence", measured ? data.labels.measured : data.labels.starting_point);
      text("advice", [advice.text, goal.value === "code" ? advice.code_note : ""].filter(Boolean).join(" "));
      text("recipe-note", profile?.result_text || "");
      const details = [];
      if (profile) {
        const modelBytes = profile.artifacts.reduce((sum, name) => sum + data.artifacts[name].bytes, 0);
        details.push(fact(copy.model, profile.model), fact(copy.runtime, profile.runtime),
          fact(copy.download_size, gb(modelBytes)),
          fact(copy.disk_plan, format(copy.manual_disk,
            { size: gbNumber(profile.disk_space.manual.total_bytes) })));
        if (measured) details.push(fact(copy.peak_gtt, `${number.format(profile.peak_gtt_gib.value)} GiB`));
        text("workdir", machine.folder);
        text("manual-note", ollama ? copy.manual_ollama : copy.manual_gguf);
        show("runtime-link", !ollama);
        if (!ollama) byId("runtime-link").href = profile.runtime_source;
        byId("preparation").replaceChildren(...(profile.preparation || []).map((step, index) =>
          commandBlock(step, ollama && index === 1 ? [
            fact(copy.manifest, profile.manifest_sha256),
            fact(copy.blob, data.artifacts[profile.text_blob].sha256),
          ] : [])));
        byId("command").replaceChildren(commandBlock({ command: profile.command }));
        byId("first-request").replaceChildren(commandBlock(profile.first_request));
        if (ollama) text("ollama-fallback", format(copy.ollama_fallback, { version: profile.minimum_version }));
        if (automatic) {
          const runtimes = [
            ...(radeonCheck ? [data.self_test_runtime] : []),
            ...(dailyRun ? [data[profile.daily_run.runtime]] : []),
          ];
          const disk = profile.disk_space.helper;
          const bytes = disk.download_bytes;
          text("download-size", format(copy.download_intro, {
            size: gb(bytes), minutes: Math.round(bytes * 8 / 100_000_000 / 60),
          }));
          text("download-models", format(copy.download_models, { size: gb(modelBytes) }));
          byId("download-runtimes").replaceChildren(...runtimes.map((runtime) => {
            const item = document.createElement("li");
            item.textContent = format(copy.runtime_download, { size: gb(runtime.bytes), file: runtime.name });
            return item;
          }));
          text("private-copy", [
            format(copy.helper_disk, { size: gbNumber(disk.total_with_full_copy_bytes) }),
            format(copy.helper_reflink, { size: gbNumber(disk.total_with_reflink_bytes) }),
            copy.private_copy,
          ].join(" "));
        }
      }
      byId("recipe-facts").replaceChildren(...details);
      const files = (profile?.artifacts || []).map((name) => {
        const item = document.createElement("li");
        const directory = profile.artifact_dirs?.[name];
        item.textContent = directory ? `${directory}/${name}` : name;
        return item;
      });
      byId("file-list").replaceChildren(...files);
    }
    renderStatus();
  }

  function renderStatus() {
    const { phase, code, busy, tok_s, file, api_key_file } = current;
    const same = current.profile === profile?.id || !current.profile;
    const waiting = changing || busy === true;
    ram.disabled = waiting;
    goal.disabled = waiting || system.value === "windows";
    system.disabled = waiting;
    byId("download-start").disabled = waiting;
    byId("start").disabled = waiting;
    byId("daily-start").disabled = waiting;
    byId("pause").disabled = changing || !same || !["downloading", "checking"].includes(phase);
    byId("stop").disabled = changing || !same || !["starting", "verifying-start", "running"].includes(phase);
    const error = code === "part-hash" && file ? format(copy.part_hash_file, { file })
      : copy.errors[code] || copy.errors.operation;
    const message = notice || (phase === "error" ? error : format(copy.phases[phase] || "", { tok_s }));
    if (byId("job-status").textContent !== (same ? message : "")) text("job-status", same ? message : "");

    const manualConfig = data.opencode?.[profile?.id]?.config;
    if (manualConfig) {
      const running = same && phase === "running" && api_key_file;
      text("connect-intro", running ? copy.connect_running : copy.connect_not_running);
      show("connect-restart", Boolean(running));
      const config = JSON.parse(JSON.stringify(manualConfig));
      if (running) config.provider.qwen4.options.apiKey = `{file:${api_key_file}}`;
      const contents = JSON.stringify(config, null, 2);
      const block = byId("config").firstElementChild;
      if (block.textContent !== contents) {
        block.textContent = contents;
        text("config-status", "");
      }
    }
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
      if (!state.busy) notice = "";
      if (state.busy && (system.value !== "linux" || ram.value !== state.ram || goal.value !== state.goal)) {
        system.value = "linux";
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
    notice = "";
    revision += 1;
    renderStatus();
    try {
      const result = await fetch(action, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ram: ram.value, goal: goal.value }),
      });
      current = await result.json();
      notice = copy.errors[current.notice] || "";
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

  function commandBlock(step, expected = []) {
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
    if (expected.length) {
      const ids = document.createElement("dl");
      ids.className = "facts";
      ids.append(...expected);
      block.append(ids);
    }
    if (step.source) {
      const link = document.createElement("a");
      link.href = data.links.guide + "#" + step.source.split("#")[1];
      link.textContent = copy.manual_source;
      block.append(link);
    }
    return block;
  }

  text("start", data.labels.check_radeon);
  text("check-hint", data.labels.check_radeon_hint);
  text("builder-lead", data.labels.builder_lead);
  byId("ollama-alternative").addEventListener("click", () => {
    goal.value = data.recipes.find((item) => item.daily_run).goal;
    select();
    goal.focus();
  });
  system.addEventListener("change", select);
  ram.addEventListener("change", select);
  goal.addEventListener("change", select);
  byId("download-start").addEventListener("click", () => act("download"));
  byId("pause").addEventListener("click", () => act("pause"));
  byId("start").addEventListener("click", () => act("start"));
  byId("daily-start").addEventListener("click", () => act("daily"));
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
