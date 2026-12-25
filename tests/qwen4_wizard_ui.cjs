"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const assets = "data/qwen4_wizard";
const data = JSON.parse(fs.readFileSync("data/qwen4_recipes.json"));
const copy = JSON.parse(fs.readFileSync(assets + "/copy.json"));
const html = fs.readFileSync(assets + "/index.html", "utf8");
const css = fs.readFileSync(assets + "/style.css", "utf8");
const script = fs.readFileSync(assets + "/app.js", "utf8");

// The page is served under a strict CSP: no inline code or style, nothing remote.
assert.doesNotMatch(html, /<script(?![^>]*\bsrc="app\.js")/);
assert.doesNotMatch(html, /\sstyle=|\son[a-z]+=/i);
assert.doesNotMatch(html + css, /https?:\/\//);
assert.doesNotMatch(css, /@import|url\(/);
assert.doesNotMatch(script, /innerHTML|insertAdjacentHTML|eval\(|new Function/);
for (const [, key] of html.matchAll(/data-copy="([^"]+)"/g)) assert.equal(typeof copy[key], "string", key);
for (const state of ["todo", "working", "done", "attention"]) assert.equal(typeof copy.states[state], "string");
assert.equal(copy.lead, "Choose your setup. On our 128 GB Ubuntu PC with a Radeon 8060S, the helper can download and start the documents and coding recipes.");
assert.equal(copy.server_title, "Start Qwen4");
assert.equal(copy.daily_button, "Start Qwen4");
assert.equal(copy.server_stop, "Stop Qwen4");
assert.equal(copy.manual_summary, "Prefer to run it yourself? Show the commands.");
assert.deepEqual(Object.values(copy.states), ["Not started", "Working…", "Done", "Needs attention"]);
for (let n = 1; n <= 5; n += 1) {
  assert.match(html, new RegExp(`id="step${n}-status" role="status" aria-atomic="true"`));
  assert.match(html, new RegExp(`aria-labelledby="step${n}-title"`));
}

class Element {
  constructor() {
    this.value = "";
    this.textContent = "";
    this.children = [];
    this.events = {};
    this.attributes = {};
    this.dataset = {};
  }
  add(option) {
    if (!this.options) this.value = option.value;
    this.options = [...(this.options || []), option.value];
  }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  addEventListener(event, callback) { this.events[event] = callback; }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return this.attributes[name] ?? null; }
  focus() { focused = this; }
  get content() { return this.textContent + this.children.map((element) => element.content).join(" "); }
}
let focused;

async function setup(machine, result = { state: {} }) {
  const elements = Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)]
    .map(([, id]) => [id, new Element()]));
  elements.config.firstElementChild = new Element();
  elements["manual-config"].firstElementChild = new Element();
  elements["copy-config"].textContent = copy.connect_copy;
  elements["load-status"].firstElementChild = new Element();
  elements.posts = [];
  elements.clipboard = [];
  await vm.runInNewContext(script, {
    document: {
      getElementById: (id) => elements[id],
      createElement: () => new Element(),
      querySelectorAll: () => [],
    },
    navigator: { clipboard: { writeText: async (value) => {
      if (result.clipboardFails) throw new Error("denied");
      elements.clipboard.push(value);
    } } },
    Option: class { constructor(label, value) { this.value = value; } },
    fetch: async (route, options = {}) => {
      if (options.method === "POST") {
        elements.posts.push([route, JSON.parse(options.body)]);
        const [status, body] = result.post?.(route) || [202, result.state];
        return { ok: status < 400, status, json: async () => body };
      }
      return { ok: true, status: 200, json: async () => route === "setup" ? { data, copy, machine } : result.state };
    },
    setInterval(callback) { elements.poll = callback; },
  });
  assert.equal(elements["load-error"].hidden, undefined);
  return elements;
}

const state = (page, n) => page[`step${n}`].dataset.state;
const line = (page, n) => page[`step${n}-line`].textContent;
const badge = (page, n) => page[`step${n}-badge`].textContent;
const off = (page, id) => page[id].getAttribute("aria-disabled") === "true";
const press = async (page, id) => { await page[id].events.click(); };

(async () => {
  const machine = { gpu: "Radeon 8060S fixture", os: "ubuntu-24.04", ram_gib: 124, free_gb: 99, folder: "/fixture" };
  const result = { state: {} };
  const page = await setup(machine, result);

  // Empty: the machine is found, nothing is chosen yet, later steps stay out of the way.
  assert.equal(page.lead.hidden, false);
  assert.equal(state(page, 1), "done");
  assert.equal(line(page, 1), "Found: Radeon 8060S fixture on Ubuntu 24.04.");
  assert.equal(state(page, 2), "todo");
  assert.equal(badge(page, 2), "Not started");
  assert.equal(line(page, 2), copy.setup_before);
  assert.equal(page["step3-item"].hidden, true);
  assert.equal(page["step4-item"].hidden, true);
  assert.equal(page["step5-item"].hidden, true);

  // Personal help appears only in the step that failed, and the link says where the visitor came from.
  const offered = (target) => [1, 3, 4].filter((n) => target[`help${n}`]?.hidden === false);
  assert.match(data.links.live_setup, /^https:\/\/strixhaloguide\.com\/services\/\?from=launcher#live-setup$/);
  for (const n of [3, 4]) assert.equal(page[`help${n}-link`].href, data.links.live_setup);
  assert.deepEqual(offered(page), []);
  assert.deepEqual(offered(await setup({ ...machine, gpu: null })), []);
  for (const [phase, code, expected] of [["error", "part-hash", [3]], ["error", "runtime", [4]], ["paused", undefined, []], ["downloading", undefined, []], ["error", "connection", []]]) {
    const failing = { state: {} };
    const target = await setup(machine, failing);
    target.ram.value = "128";
    target.goal.value = "documents";
    target.ram.events.change();
    failing.state = { phase, code, profile: data.recipes.find((item) => item.goal === "documents").id };
    await target.poll();
    assert.deepEqual(offered(target), expected, `${phase} ${code}`);
  }

  // Ollama: the terminal commands stay folded and a downloadable alternative is available.
  page.ram.value = "128";
  page.goal.value = "chat";
  page.ram.events.change();
  assert.equal(line(page, 1), "Found: Radeon 8060S fixture on Ubuntu 24.04. You chose 128 GB of RAM.");
  assert.equal(state(page, 2), "done");
  assert.match(page["ollama-fallback"].content, /Install or update Ollama/);
  const ollama = data.recipes[0];
  const chatCommand = page.command.children[1];
  assert.equal(chatCommand.children[1].content, ollama.chat_command);
  await chatCommand.children[2].events.click();
  assert.equal(page.clipboard.pop(), ollama.chat_command);
  assert.equal(page.download.hidden, true);
  assert.equal(page.server.hidden, true);
  assert.equal(line(page, 3), copy.status.download_manual);
  assert.equal(line(page, 4), copy.status.start_manual);
  assert.equal(page.manual.open, false);
  assert.equal(page["manual-summary"].textContent, copy.manual_only_summary);
  assert.equal(page["step5-item"].hidden, true);
  const inspection = page.preparation.children[1].content;
  assert.ok(inspection.includes(ollama.manifest_sha256));
  assert.ok(inspection.includes(data.artifacts[ollama.text_blob].sha256));
  await press(page, "ollama-alternative");
  assert.equal(page.goal.value, "documents");
  assert.equal(focused, page["download-start"]);

  // Documents recipe chosen: one main button per step, commands folded away.
  assert.equal(page.manual.open, false);
  assert.equal(page["manual-summary"].textContent, copy.manual_summary);
  assert.match(page["download-models"].content, /34[.]90 GB/);
  assert.match(page["recipe-facts"].content, /34[.]90 GB/);
  const docs = data.recipes.find((recipe) => recipe.id === "llama-long-docs");
  const size = (route) => (route.total_bytes / 1e9).toFixed(2);
  assert.ok(page["recipe-facts"].content.includes(`${copy.disk_plan} ${size(docs.disk_space.manual)} GB`));
  assert.equal(page["helper-disk"].content, copy.helper_disk.replace("{size}", size(docs.disk_space.helper)));
  assert.equal(page["download-runtimes"].children.length, 2);
  assert.ok(page["download-runtimes"].children.every((item) => item.content.includes("0.04 GB")));
  assert.equal(state(page, 3), "todo");
  assert.match(line(page, 3), /^34[.]98 GB to download[.] About \d+ minutes at 100 Mbit\/s[.]$/);
  assert.equal(page["daily-start"].hidden, false);
  assert.equal(page["radeon-run"].hidden, false);
  assert.equal(page.start.content, data.labels.check_radeon);
  assert.equal(page.start.className, "small");
  assert.equal(line(page, 4), copy.status.start_download);
  assert.equal(off(page, "daily-start"), true);
  assert.equal(off(page, "start"), true);
  assert.equal(off(page, "stop"), true);
  assert.equal(off(page, "pause"), true);
  assert.match(page["recipe-note"].content, /30[.]7 seconds[.] Our baseline took 46[.]0 seconds/);
  assert.equal(page["step5-item"].hidden, false);
  assert.equal(line(page, 5), copy.connect_not_running);
  assert.equal(page["copy-config"].textContent, copy.connect_copy);
  assert.equal(off(page, "copy-config"), true);
  assert.equal(page["config-details"].hidden, true);
  await press(page, "copy-config");
  assert.equal(page.clipboard.length, 0);
  await press(page, "copy-manual-config");
  assert.equal(JSON.parse(page.clipboard.at(-1)).provider.qwen4.options.apiKey, undefined);
  assert.equal(page["manual-ready"].hidden, false);
  assert.match(page["manual-runtime-size"].content, /Runtime archive: 0[.]04 GB/);
  assert.equal(page["file-list"].children[0].children[0].href, data.artifacts[docs.artifacts[0]].url);

  // Download: working, checking, paused, verified.
  const target = "llama-long-docs";
  const job = { profile: target, ram: "128", goal: "documents" };
  const allReady = { ready_actions: { [target]: ["start", "daily"] }, verified_profiles: [target] };
  result.state = { ...job, action: "download", phase: "downloading", busy: true };
  await press(page, "download-start");
  assert.deepEqual(page.posts.at(-1), ["download", { ram: "128", goal: "documents" }]);
  assert.equal(state(page, 3), "working");
  assert.equal(badge(page, 3), "Working…");
  assert.equal(line(page, 3), copy.phases.downloading);
  assert.equal(off(page, "pause"), false);
  assert.equal(off(page, "download-start"), true);
  assert.equal(off(page, "daily-start"), true);
  assert.equal(page.ram.disabled, true);
  page.posts.length = 0;
  await press(page, "daily-start");
  assert.equal(page.posts.length, 0, "an unavailable button must not post");
  result.state = { ...job, action: "download", phase: "checking", busy: true };
  await page.poll();
  assert.equal(line(page, 3), copy.phases.checking);
  const downloadTab = await setup(machine, result);
  assert.equal(downloadTab.ram.value, "128");
  assert.equal(downloadTab.goal.value, "documents");
  assert.equal(line(downloadTab, 3), copy.phases.checking);
  result.state = { profile: target, phase: "paused", busy: false };
  await press(page, "pause");
  assert.equal(state(page, 3), "attention");
  assert.equal(line(page, 3), copy.phases.paused);
  result.state = { ...job, ...allReady, action: "download", phase: "verified", busy: false };
  await page.poll();
  assert.equal(state(page, 3), "done");
  assert.equal(line(page, 3), copy.status.download_done);
  assert.equal(page.ram.disabled, false);

  // Radeon check before the first start.
  result.state = { ...job, ...allReady, action: "start", phase: "verifying-start", busy: true };
  await press(page, "start");
  assert.deepEqual(page.posts.at(-1)[0], "start");
  assert.equal(state(page, 4), "working");
  assert.equal(line(page, 4), copy.phases["verifying-start"]);
  result.state = { ...job, ...allReady, action: "start", phase: "starting", busy: true };
  await page.poll();
  assert.equal(line(page, 4), copy.status.check_working);
  const checkTab = await setup(machine, result);
  assert.equal(line(checkTab, 4), copy.status.check_working);
  assert.equal(line(checkTab, 3), copy.status.download_done);
  assert.equal(off(page, "stop"), false);
  result.state = { ...job, ...allReady, action: "start", phase: "passed", busy: false, tok_s: 50.43 };
  await page.poll();
  assert.equal(state(page, 4), "todo");
  assert.match(line(page, 4), /50[.]43 tok\/s median .* Next: Start Qwen4[.]$/);
  assert.equal(state(page, 3), "done");
  const partialCheck = await setup(machine, { state: {
    ...job, action: "start", phase: "passed", busy: false, tok_s: 50.43,
    ready_actions: { [target]: ["start"] }, verified_profiles: [],
  } });
  assert.equal(state(partialCheck, 3), "todo");
  assert.equal(line(partialCheck, 3), copy.status.check_remaining);
  assert.ok(line(partialCheck, 4).endsWith(copy.status.start_download));
  assert.equal(off(partialCheck, "daily-start"), true);

  // Start Qwen4: starting, running with the live key file, then stopped.
  result.state = { ...job, ...allReady, action: "daily", phase: "verifying-start", busy: true };
  await press(page, "daily-start");
  assert.deepEqual(page.posts.at(-1)[0], "daily");
  result.state = { ...job, ...allReady, action: "daily", phase: "starting", busy: true };
  await page.poll();
  assert.equal(line(page, 4), copy.phases.starting);
  result.state = {
    ...job, ...allReady, action: "daily", phase: "running", busy: true, url: "http://127.0.0.1:8080", port: 8080,
    api_key_file: "/test folder/api-key",
  };
  await page.poll();
  assert.equal(state(page, 4), "done");
  assert.equal(line(page, 4),
    "Qwen4 is running at http://127.0.0.1:8080. Stop it with the button below or Ctrl+C in the terminal.");
  assert.equal(off(page, "stop"), false);
  assert.equal(off(page, "daily-start"), true);
  assert.equal(page["radeon-run"].hidden, true, "the Radeon check is only offered before the first start");
  assert.equal(line(page, 5), copy.connect_running);
  assert.equal(page["copy-config"].textContent, copy.connect_copy);
  assert.equal(page["connect-restart"].hidden, false);
  let config = JSON.parse(page.config.firstElementChild.textContent);
  assert.equal(config.provider.qwen4.options.apiKey, "{file:/test folder/api-key}");
  await press(page, "copy-config");
  assert.equal(page.clipboard.at(-1), page.config.firstElementChild.textContent);
  assert.equal(state(page, 5), "done");
  assert.equal(line(page, 5), `${copy.connect_running} ${copy.copied}`);

  // A second start returns 409 with the busy notice and keeps Stop available.
  result.post = () => [409, { ...result.state, notice: "daily-busy" }];
  page["daily-start"].setAttribute("aria-disabled", "false");
  await press(page, "daily-start");
  assert.equal(state(page, 4), "attention");
  assert.equal(line(page, 4), copy.errors["daily-busy"]);
  assert.equal(off(page, "stop"), false);
  result.post = undefined;

  result.state = { ...job, ...allReady, action: "daily", phase: "stopped", busy: false };
  await press(page, "stop");
  assert.equal(state(page, 4), "todo");
  assert.equal(line(page, 4), copy.phases.stopped);
  assert.equal(line(page, 5), copy.connect_not_running);
  assert.equal(off(page, "copy-config"), true);
  assert.equal(page.config.firstElementChild.textContent, "");
  assert.equal(line(await setup(machine, result), 3), copy.status.download_done);
  assert.equal(page["connect-restart"].hidden, true);
  assert.equal(state(page, 5), "todo");

  // Failures land on the step they belong to, with the one thing to do next.
  result.state = { ...job, action: "download", phase: "downloading", busy: true };
  await press(page, "download-start");
  result.state = { ...job, action: "download", phase: "error", code: "part-hash", file: "fixture.gguf.part", busy: false };
  await page.poll();
  assert.equal(state(page, 3), "attention");
  assert.equal(badge(page, 3), "Needs attention");
  assert.equal(line(page, 3), "`fixture.gguf.part` does not match its pinned SHA-256, so it was not used. Delete it and download again.");
  assert.equal(state(page, 4), "todo");
  result.state = { ...job, action: "download", phase: "error", code: "part-size", file: "fixture.gguf.part", busy: false };
  await page.poll();
  assert.equal(line(page, 3), "`fixture.gguf.part` has the wrong size, so it was not used. Delete it and download again.");
  result.state = { ...job, phase: "idle", ready_actions: { [target]: ["start", "daily"] } };
  await page.poll();
  assert.equal(off(page, "daily-start"), false, "pre-existing complete files can be used without redownloading");
  result.state = { ...job, ...allReady, action: "daily", phase: "verifying-start", busy: true };
  await press(page, "daily-start");
  result.state = { ...job, action: "daily", phase: "error", code: "daily-port", busy: false };
  await page.poll();
  assert.equal(state(page, 4), "attention");
  assert.equal(line(page, 4), copy.errors["daily-port"]);
  assert.equal(state(page, 3), "todo");
  result.state = { ...job, action: "daily", phase: "error", code: "daily-exit", busy: false };
  await page.poll();
  assert.equal(line(page, 4), copy.errors["daily-exit"]);

  // Lost connection: one alert at the top of the page.
  const fetchState = result.state;
  result.state = undefined;
  page.connection.hidden = true;
  const failing = await setup(machine, { get state() { throw new Error("offline"); } });
  await failing.poll();
  assert.equal(failing.connection.hidden, false);
  assert.equal(failing.connection.textContent, copy.errors.connection);
  result.state = fetchState;

  // Clipboard refused: the config opens so it can be selected by hand.
  const blocked = await setup(machine, { state: {}, clipboardFails: true });
  blocked.ram.value = "128";
  blocked.goal.value = "code";
  blocked.ram.events.change();
  await press(blocked, "copy-manual-config");
  assert.equal(state(blocked, 5), "attention");
  assert.equal(blocked["manual-config-details"].open, true);

  // Q8_0 code recipe: Start Qwen4 without the Q4 Radeon check.
  page.goal.value = "code";
  page.goal.events.change();
  assert.equal(page["daily-start"].hidden, false);
  assert.equal(page["radeon-run"].hidden, true);
  assert.equal(page["q8-check"].hidden, false);
  assert.equal(page["helper-disk"].content, copy.helper_disk.replace("{size}", size(data.recipes[2].disk_space.helper)));
  assert.equal(page["download-runtimes"].children.length, 1);

  // 64 GB: the helper checks the Q4 start, daily use stays manual.
  page.ram.value = "64";
  page.goal.value = "code";
  page.ram.events.change();
  assert.equal(page.advice.content, data.ram["64"].text + " " + data.ram["64"].code_note);
  assert.equal(page["recipe-link"].href, data.links.guide + "#start-a-manual-2k-trial");
  assert.equal(page["runtime-link"].href, data.daily_runtime.url);
  assert.match(page["first-request"].content, /Send this request from a second terminal/);
  assert.equal(page["daily-start"].hidden, true);
  assert.equal(page["radeon-run"].hidden, false);
  assert.equal(page.start.className, "primary");
  assert.equal(line(page, 4), copy.status.start_download);
  assert.equal(page["manual-summary"].textContent, copy.manual_only_summary);
  assert.equal(page["step5-item"].hidden, true);

  // Windows: the LM Studio steps replace the helper steps.
  page.system.value = "windows";
  page.system.events.change();
  assert.equal(page["windows-advice"].content, data.windows.text);
  assert.equal(page["windows-steps"].children.length, data.windows.steps.length);
  assert.equal(page["step3-item"].hidden, true);
  assert.equal(page["step4-item"].hidden, true);
  page.ram.value = "192";
  page.ram.events.change();
  assert.match(page["windows-steps"].children[0].content, /8065S on the 192 GB Framework/);
  assert.match(page["windows-steps"].children[0].content, /System → Runtime.*Vulkan llama[.]cpp/);
  assert.match(page["windows-advice"].content, /not verified/);
  page.ram.value = "32";
  page.ram.events.change();
  assert.equal(page["windows-advice"].content, data.windows.small_text);
  assert.equal(page["windows-steps"].children.length, 0);
  assert.equal(page["windows-smaller"].hidden, false);

  // No Radeon found: step 1 needs attention and points to troubleshooting.
  const other = await setup({ ...machine, gpu: null });
  assert.equal(state(other, 1), "attention");
  assert.equal(line(other, 1), `${copy.machine_gpu} ${copy.status.machine_stop}`);
  assert.equal(other.troubleshooting.hidden, false);
  other.ram.value = "192";
  other.goal.value = "documents";
  other.ram.events.change();
  assert.equal(other["discussion-note"].content, data.labels.unsupported_gpu);
  assert.equal(other.server.hidden, true);
  assert.equal(other.manual.open, false);

  const missingTool = await setup({ ...machine, gpu: null, error: "vulkaninfo-missing" });
  assert.equal(state(missingTool, 1), "attention");
  assert.match(line(missingTool, 1), /vulkaninfo command is missing/);
  assert.ok(line(missingTool, 1).includes(copy.ubuntu_vulkan_install));

  const matrix = await setup(machine, { state: { ready_actions: {} } });
  for (const [ram, advice] of Object.entries(data.ram)) {
    matrix.ram.value = ram;
    for (const goal of Object.keys(data.goals)) {
      matrix.goal.value = goal;
      matrix.goal.events.change();
      const recipe = advice.profile === "by-goal"
        ? data.recipes.find((item) => item.goal === goal)
        : advice.profile ? data.starting_profile : null;
      const automatic = Boolean(recipe?.disk_space.helper && data.linux_check_supported_ram.includes(ram));
      assert.equal(matrix.download.hidden, !automatic);
      assert.equal(off(matrix, "daily-start"), true);
      assert.equal(off(matrix, "start"), true);
      if (automatic) {
        const budget = recipe.disk_space.helper;
        assert.equal(matrix["helper-disk"].content, copy.helper_disk.replace("{size}", size(budget)));
        assert.equal(line(matrix, 4), copy.status.start_download);
      }
    }
  }
})().catch((error) => { console.error(error); process.exitCode = 1; });
