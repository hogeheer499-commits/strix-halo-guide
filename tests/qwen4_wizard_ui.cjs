"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const assets = "data/qwen4_wizard";
const data = JSON.parse(fs.readFileSync("data/qwen4_recipes.json"));
const copy = JSON.parse(fs.readFileSync(assets + "/copy.json"));
const html = fs.readFileSync(assets + "/index.html", "utf8");

class Element {
  constructor() {
    this.value = "";
    this.textContent = "";
    this.children = [];
    this.events = {};
  }
  add(option) { this.value ||= option.value; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  addEventListener(event, callback) { this.events[event] = callback; }
  setAttribute() {}
  focus() {}
  get content() { return this.textContent + this.children.map((element) => element.content).join(" "); }
}

async function setup(machine, result = { state: {} }) {
  const elements = Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)]
    .map(([, id]) => [id, new Element()]));
  elements.config.firstElementChild = new Element();
  elements["load-status"].firstElementChild = new Element();
  const options = { ...elements };
  await vm.runInNewContext(fs.readFileSync(assets + "/app.js", "utf8"), {
    document: {
      getElementById: (id) => options[id],
      createElement: () => new Element(),
      querySelectorAll: () => [],
    },
    Option: class { constructor(label, value) { this.value = value; } },
    fetch: async (route) => ({ ok: true, json: async () => route === "setup" ? { data, copy, machine } : result.state }),
    setInterval(callback) { elements.poll = callback; },
  });
  assert.equal(elements["load-error"].hidden, undefined);
  return elements;
}

(async () => {
  const machine = { gpu: "Radeon 8060S fixture", os: "ubuntu-24.04", ram_gib: 124, free_gb: 99 };
  const result = { state: {} };
  const page = await setup(machine, result);
  page.ram.value = "128";
  page.goal.value = "chat";
  page.ram.events.change();
  assert.equal(page["machine-note"].content, "Found: Radeon 8060S fixture on Ubuntu 24.04. You chose 128 GB of RAM.");
  assert.match(page["ollama-fallback"].content, /Install or update Ollama/);
  const ollama = data.recipes[0];
  assert.equal(page["download"].hidden, true);
  assert.equal(page["daily-run"].hidden, true);
  const inspection = page.preparation.children[1].content;
  assert.ok(inspection.includes(ollama.manifest_sha256));
  assert.ok(inspection.includes(data.artifacts[ollama.text_blob].sha256));
  page["ollama-alternative"].events.click();
  assert.equal(page.goal.value, "documents");
  assert.match(page["download-models"].content, /34[.]90 GB/);
  assert.match(page["recipe-facts"].content, /34[.]90 GB/);
  assert.match(page["recipe-facts"].content, /Free disk space: about 37[.]19 GB/);
  assert.match(page["private-copy"].content, /72[.]17 GB.*37[.]23 GB.*temporary, verified copy/);
  assert.equal(page["download-runtimes"].children.length, 2);
  assert.ok(page["download-runtimes"].children.every((line) => line.content.includes("0.04 GB")));
  assert.match(page["download-size"].content, /34[.]98 GB/);
  assert.equal(page["daily-run"].hidden, false);
  assert.equal(page.start.content, data.labels.check_radeon);
  assert.match(page["recipe-note"].content, /30[.]7 s, instead of 46[.]0 s/);
  assert.equal(page["connect-intro"].content, copy.connect_not_running);

  const target = "llama-long-docs";
  result.state = {
    profile: target, phase: "running", busy: true, ram: "128", goal: "documents",
    api_key_file: "/test folder/api-key",
  };
  await page.poll();
  assert.equal(page["connect-intro"].content, copy.connect_running);
  assert.equal(page.stop.disabled, false);
  assert.equal(page["job-status"].content, copy.phases.running);
  let config = JSON.parse(page.config.firstElementChild.textContent);
  assert.equal(config.provider.qwen4.options.apiKey, "{file:/test folder/api-key}");

  result.state = { profile: target, phase: "stopped", busy: false };
  await page.poll();
  assert.equal(page["connect-intro"].content, copy.connect_not_running);
  config = JSON.parse(page.config.firstElementChild.textContent);
  assert.equal(config.provider.qwen4.options.apiKey, undefined);
  assert.equal(page["connect-restart"].hidden, true);

  result.state = { profile: target, phase: "error", code: "part-hash", file: "fixture.gguf.part", busy: false };
  await page.poll();
  assert.match(page["job-status"].content, /Hash does not match for fixture[.]gguf[.]part[.]/);

  page.goal.value = "code";
  page.goal.events.change();
  assert.equal(page["daily-run"].hidden, false);
  assert.equal(page["radeon-run"].hidden, true);
  assert.match(page["private-copy"].content, /104[.]35 GB/);
  assert.equal(page["download-runtimes"].children.length, 1);

  page.ram.value = "64";
  page.goal.value = "code";
  page.ram.events.change();
  assert.equal(page.advice.content, data.ram["64"].text + " " + data.ram["64"].code_note);

  page.system.value = "windows";
  page.system.events.change();
  assert.equal(page["windows-advice"].content, data.windows.text);
  assert.equal(page["windows-steps"].children.length, data.windows.steps.length);
  page.ram.value = "192";
  page.ram.events.change();
  assert.match(page["windows-steps"].children[0].content, /8065S on the 192 GB Framework/);
  assert.match(page["windows-advice"].content, /not verified/);
  assert.equal(page.server.hidden, true);
  page.ram.value = "32";
  page.ram.events.change();
  assert.equal(page["windows-advice"].content, data.windows.small_text);
  assert.equal(page["windows-steps"].children.length, 0);
  assert.equal(page["windows-smaller"].hidden, false);

  const other = await setup({ ...machine, gpu: null });
  other.ram.value = "192";
  other.goal.value = "documents";
  other.ram.events.change();
  assert.equal(other["discussion-note"].content, data.labels.unsupported_gpu);
  assert.equal(other.server.hidden, true);
})().catch((error) => { console.error(error); process.exitCode = 1; });
