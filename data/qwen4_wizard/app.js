"use strict";

const byId = (id) => document.getElementById(id);
const text = (id, value) => {
  if (byId(id).textContent !== value) byId(id).textContent = value;
};
const show = (id, visible) => { byId(id).hidden = !visible; };
const format = (template, values) => template.replace(/\{(\w+)\}/g, (_, key) => values[key]);
const number = new Intl.NumberFormat("en", { maximumFractionDigits: 2 });
const fileSize = (value) => `${number.format(value)} GB`;
const DOWNLOAD_ERRORS = new Set(["part-hash", "part-size", "missing-part", "download", "download-range",
  "disk", "disk-space", "download-host", "artifact", "partial-link"]);
const WORKING = ["verifying-start", "starting"];

function fact(label, value) {
  const box = document.createElement("div");
  const key = document.createElement("dt");
  const definition = document.createElement("dd");
  key.textContent = label;
  definition.textContent = value;
  box.append(key, definition);
  return box;
}

// Buttons stay focusable while unavailable, so keyboard focus is not lost mid-task.
function enable(id, on) {
  const button = byId(id);
  if (button.getAttribute("aria-disabled") !== String(!on)) button.setAttribute("aria-disabled", String(!on));
}
const usable = (id) => byId(id).getAttribute("aria-disabled") !== "true";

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
  byId("smaller-link").href = data.links.smaller_model;
  byId("help-link").href = data.links.live_setup;
  for (const n of [3, 4]) byId(`help${n}-link`).href = data.links.live_setup;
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
  let view = {};
  let startedDaily = false;
  let copied = "";
  let copyFailed = false;

  function setStep(n, state, line) {
    byId(`step${n}`).dataset.state = state;
    text(`step${n}-badge`, copy.states[state]);
    text(`step${n}-line`, line);
  }

  function select() {
    const advice = data.ram[ram.value];
    const windows = system.value === "windows";
    const measured = Number(ram.value) === data.measured_ram_gb;
    const previousProfile = profile;
    profile = windows ? null : advice?.profile === "by-goal"
      ? data.recipes.find((item) => item.goal === goal.value)
      : advice?.profile ? data.starting_profile : null;
    const automatic = Boolean(profile?.backend === "llamacpp" && machine.gpu
      && data.linux_check_supported_ram.includes(ram.value));
    const radeonCheck = automatic && Boolean(profile?.radeon_check);
    const dailyRun = automatic && Boolean(profile?.daily_run);
    const config = data.opencode?.[profile?.id]?.config;
    const ollama = profile?.backend === "ollama";
    view = { advice, windows, automatic, radeonCheck, dailyRun, config, ollama };

    show("troubleshooting", !machine.gpu);
    show("result", Boolean(advice) && !windows);
    show("windows-result", Boolean(advice) && windows);
    show("smaller-link", Boolean(advice && !profile));
    show("recipe-link", Boolean(profile));
    show("recipe-details", Boolean(profile));
    show("discussions", Boolean(profile && (!machine.gpu || !measured)));
    text("discussion-note", !machine.gpu || ram.value === "192"
      ? data.labels.unsupported_gpu : data.labels.discussion_prompt);
    show("step3-item", Boolean(profile));
    show("step4-item", Boolean(profile));
    show("step5-item", Boolean(config));
    show("download", automatic);
    show("server", radeonCheck || dailyRun);
    show("daily-start", dailyRun);
    show("q8-check", automatic && !radeonCheck);
    show("ollama-details", ollama);
    show("manual-ready", Boolean(profile && !ollama));
    text("manual-summary", dailyRun ? copy.manual_summary : copy.manual_only_summary);
    if (profile !== previousProfile) byId("manual").open = false;
    byId("start").className = dailyRun ? "small" : "primary";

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
        byId("recipe-link").href = data.links.guide + "#" + profile.command_source.split("#")[1];
        const modelBytes = profile.artifacts.reduce((sum, name) => sum + data.artifacts[name].bytes, 0);
        details.push(fact(copy.model, profile.model), fact(copy.runtime, profile.runtime),
          fact(copy.download_size, gb(modelBytes)),
          fact(copy.disk_plan, gb(profile.disk_space.manual.total_bytes)));
        if (measured) details.push(fact(copy.peak_gtt, `${number.format(profile.peak_gtt_gib.value)} GiB`));
        text("workdir", machine.folder);
        text("manual-note", ollama ? copy.manual_ollama : copy.manual_gguf);
        show("runtime-link", !ollama);
        if (!ollama) {
          byId("runtime-link").href = data.daily_runtime.url;
          text("manual-runtime-size", format(copy.runtime_download, {
            size: gb(data.daily_runtime.bytes), file: data.daily_runtime.name,
          }));
        }
        show("manual-runtime-size", !ollama);
        byId("preparation").replaceChildren(...(profile.preparation || []).map((step, index) =>
          commandBlock(step, ollama && index === 1 ? [
            fact(copy.manifest, profile.manifest_sha256),
            fact(copy.blob, data.artifacts[profile.text_blob].sha256),
          ] : [])));
        byId("command").replaceChildren(commandBlock({ command: profile.command }));
        if (ollama) byId("command").append(commandBlock({
          text: copy.ollama_chat, command: profile.chat_command,
        }));
        byId("first-request").replaceChildren(commandBlock(profile.first_request));
        if (ollama) text("ollama-fallback", format(copy.ollama_fallback, { version: profile.minimum_version }));
        if (automatic) {
          const runtimes = [
            ...(radeonCheck ? [data.self_test_runtime] : []),
            ...(dailyRun ? [data[profile.daily_run.runtime]] : []),
          ];
          const disk = profile.disk_space.helper;
          view.downloadIntro = format(copy.download_intro, {
            size: gb(disk.download_bytes), minutes: Math.round(disk.download_bytes * 8 / 100_000_000 / 60),
          });
          text("download-models", format(copy.download_models, { size: gb(modelBytes) }));
          byId("download-runtimes").replaceChildren(...runtimes.map((runtime) => {
            const item = document.createElement("li");
            item.textContent = format(copy.runtime_download, { size: gb(runtime.bytes), file: runtime.name });
            return item;
          }));
          text("helper-disk", format(copy.helper_disk, { size: gbNumber(disk.total_bytes) }));
        }
      }
      byId("recipe-facts").replaceChildren(...details);
      const files = (profile?.artifacts || []).map((name) => {
        const item = document.createElement("li");
        const directory = profile.artifact_dirs?.[name];
        if (directory) {
          const link = document.createElement("a");
          link.href = data.artifacts[name].url;
          link.textContent = `${directory}/${name}`;
          item.append(link);
        } else {
          item.textContent = name;
        }
        return item;
      });
      byId("file-list").replaceChildren(...files);
    }
    renderStatus();
  }

  function errorText() {
    const { code, file } = current;
    if (file && code === "part-hash") return format(copy.part_hash_file, { file });
    if (file && code === "part-size") return format(copy.part_size_file, { file });
    if (file && copy.errors[code]) return format(copy.errors[code], { file });
    return copy.errors[code] || copy.errors.operation;
  }

  function renderStatus() {
    const { phase, code, busy, tok_s, action } = current;
    const same = current.profile === profile?.id || !current.profile;
    const mine = same && Boolean(profile);
    const waiting = changing || busy === true;
    const { advice, windows, automatic, radeonCheck, dailyRun } = view;
    const failed = mine && phase === "error" && code !== "connection";
    const downloadFailed = failed && (action ? action === "download" : DOWNLOAD_ERRORS.has(code));
    const isCheck = action === "start";
    const verified = current.verified_profiles?.includes(profile?.id);
    if (mine && phase === "running") startedDaily = true;
    const ready = (name) => current.ready_actions?.[profile?.id]?.includes(name) === true;

    show("connection", code === "connection");
    text("connection", code === "connection" ? copy.errors.connection : "");

    // Step 1: what the helper found on this machine.
    if (machine.gpu) {
      const values = { gpu: machine.gpu, os: copy.platforms[machine.os] || machine.os, ram: ram.value };
      setStep(1, "done", format(advice ? copy.machine_ok : copy.status.machine_found, values));
    } else if (machine.error === "vulkaninfo-missing") {
      setStep(1, "attention", format(copy.errors[machine.error], { install: copy.ubuntu_vulkan_install }));
    } else {
      setStep(1, "attention", `${copy.machine_gpu} ${copy.status.machine_stop}`);
    }

    // Step 2: the recipe choice.
    setStep(2, advice ? "done" : "todo", advice ? copy.status.pick_done : copy.setup_before);

    // Step 3: download and verify.
    if (profile && !automatic) setStep(3, "todo", copy.status.download_manual);
    else if (mine && ["downloading", "checking"].includes(phase)) setStep(3, "working", copy.phases[phase]);
    else if (mine && phase === "paused") setStep(3, "attention", copy.phases.paused);
    else if (downloadFailed) setStep(3, "attention", errorText());
    else if (verified) setStep(3, "done", copy.status.download_done);
    else if (mine && phase === "passed" && dailyRun && !ready("daily")) {
      setStep(3, "todo", copy.status.check_remaining);
    } else if (profile) setStep(3, "todo", view.downloadIntro || "");

    // Step 4: Start Qwen4, with the smaller Radeon check before the first start.
    const idle = !ready(dailyRun ? "daily" : "start") ? copy.status.start_download
      : dailyRun ? copy.status.start_todo : copy.status.start_check_only;
    if (profile && !automatic) setStep(4, "todo", copy.status.start_manual);
    else if (mine && notice) setStep(4, "attention", notice);
    else if (mine && WORKING.includes(phase)) {
      setStep(4, "working", isCheck && phase === "starting" ? copy.status.check_working : copy.phases[phase]);
    } else if (mine && phase === "running") {
      setStep(4, "done", format(copy.phases.running, { url: current.url || "http://127.0.0.1:8080" }));
    } else if (mine && phase === "passed") {
      const passed = format(copy.phases.passed, { tok_s });
      const next = ready("daily") ? copy.status.check_next : copy.status.start_download;
      setStep(4, dailyRun ? "todo" : "done", dailyRun ? `${passed} ${next}` : passed);
    } else if (mine && phase === "stopped") setStep(4, "todo", copy.phases.stopped);
    else if (failed && !downloadFailed) setStep(4, "attention", errorText());
    else if (profile) setStep(4, "todo", idle);

    // Personal help is offered only where something failed, not while a job is paused or busy.
    show("help3", downloadFailed);
    show("help4", failed && !downloadFailed);

    ram.disabled = waiting;
    goal.disabled = waiting || windows;
    system.disabled = waiting;
    enable("download-start", !waiting);
    enable("start", !waiting && ready("start"));
    enable("daily-start", !waiting && ready("daily"));
    enable("ollama-alternative", !waiting);
    enable("pause", !changing && mine && ["downloading", "checking"].includes(phase));
    enable("stop", !changing && mine && [...WORKING, "running"].includes(phase));
    show("radeon-run", radeonCheck && !(dailyRun && startedDaily));

    // Step 5: OpenCode, with the live key file only while this recipe is running.
    const manualConfig = view.config;
    if (manualConfig) {
      const running = Boolean(mine && phase === "running" && current.api_key_file);
      enable("copy-config", running);
      show("copy-config", dailyRun);
      show("connect-restart", running);
      show("config-details", running);
      show("manual-config-details", !running);
      const manual = JSON.stringify(manualConfig, null, 2);
      const config = JSON.parse(manual);
      if (running) config.provider.qwen4.options.apiKey = `{file:${current.api_key_file}}`;
      const contents = running ? JSON.stringify(config, null, 2) : "";
      const liveBlock = byId("config").firstElementChild;
      const manualBlock = byId("manual-config").firstElementChild;
      if (liveBlock.textContent !== contents || manualBlock.textContent !== manual) copyFailed = false;
      liveBlock.textContent = contents;
      manualBlock.textContent = manual;
      const intro = running ? copy.connect_running : dailyRun ? copy.connect_not_running : "";
      const status = (line) => [intro, line].filter(Boolean).join(" ");
      if (copyFailed) setStep(5, "attention", status(copy.copy_failed));
      else if (copied && copied === (running ? contents : manual)) setStep(5, "done", status(copy.copied));
      else setStep(5, "todo", intro);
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
      if (state.ram && ((!ram.value || state.busy)
          && (system.value !== "linux" || ram.value !== state.ram || goal.value !== state.goal))) {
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
      const state = await result.json();
      current = { ready_actions: current.ready_actions, verified_profiles: current.verified_profiles, ...state };
      notice = copy.errors[current.notice] || "";
    } catch {
      current = { phase: "error", code: "connection" };
    } finally {
      changing = false;
      renderStatus();
    }
  }

  async function writeClipboard(value) {
    try {
      await navigator.clipboard.writeText(value);
      return true;
    } catch {
      return false;
    }
  }

  function commandBlock(step, expected = []) {
    const block = document.createElement("div");
    block.className = "command";
    if (step.text) {
      const instructions = document.createElement("p");
      instructions.textContent = step.text;
      block.append(instructions);
    }
    const pre = document.createElement("pre");
    pre.tabIndex = 0;
    const code = document.createElement("code");
    code.textContent = step.command;
    pre.append(code);
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = copy.copy_command;
    const status = document.createElement("p");
    status.setAttribute("role", "status");
    button.addEventListener("click", async () => {
      status.textContent = await writeClipboard(step.command) ? copy.copied : copy.copy_failed;
    });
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

  const onPress = (id, callback) => byId(id).addEventListener("click",
    () => (usable(id) ? callback() : undefined));

  text("start", data.labels.check_radeon);
  text("check-hint", data.labels.check_radeon_hint);
  text("builder-lead", data.labels.builder_lead);
  onPress("ollama-alternative", () => {
    goal.value = data.recipes.find((item) => item.daily_run).goal;
    select();
    byId("download-start").focus();
  });
  system.addEventListener("change", select);
  ram.addEventListener("change", select);
  goal.addEventListener("change", select);
  onPress("download-start", () => act("download"));
  onPress("pause", () => act("pause"));
  onPress("start", () => act("start"));
  onPress("daily-start", () => act("daily"));
  onPress("stop", () => act("stop"));
  async function copyConfig(block, details) {
    const contents = byId(block).firstElementChild.textContent;
    const done = await writeClipboard(contents);
    copied = done ? contents : "";
    copyFailed = !done;
    if (!done) byId(details).open = true;
    renderStatus();
  }
  onPress("copy-config", () => copyConfig("config", "config-details"));
  onPress("copy-manual-config", () => copyConfig("manual-config", "manual-config-details"));
  select();
  show("setup", true);
  show("lead", true);
  show("load-status", false);
  await refresh();
  setInterval(refresh, 1000);
}

setup().catch(() => {
  byId("load-status").firstElementChild.hidden = true;
  show("load-error", true);
});
