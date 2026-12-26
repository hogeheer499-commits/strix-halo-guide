# Professional Services

The public guide remains free. These paid scopes are for people and teams who
want hands-on help, a controlled reproduction, or evidence for a specific
system.

Strix Halo Guide is a project of Kleine Koe (JVD Netwerk). Services are offered
and invoiced by JVD Netwerk. The supplier details, the [terms for paid help](https://strixhaloguide.com/terms/) and the [privacy page](https://strixhaloguide.com/privacy/) are on the website. You get the terms again with the written confirmation, before you pay.

All work remains evidence-led. Payment does not buy a positive conclusion,
hidden edits, or removal of accurate negative results.

**Prices, terms and how to ask are on the website:** [strixhaloguide.com/services](https://strixhaloguide.com/services/?from=readme)

## Setup Review

€149 including VAT (€123.14 without). For private and business owners.

You send one question about your setup, for example why it is slower than our numbers. We answer in writing, without access to your PC.

- **What you get:** your question answered in writing, your speed next to ours, and what to change or keep, with a way back.
- **What you don't have to work out alone:** whether your speed is in line with what we measured, and which setting to change or leave alone. We can't promise a certain speed.

For one 128 GB Strix Halo PC on Ubuntu 24.04. Other memory sizes or Windows: diagnosis only, by agreement.

<a id="setup-rescue"></a>

## Live Setup

€277 including VAT (€228.93 without) for the first three customers, then €361.79 including VAT (€299 without).

Live Setup includes everything in [Setup Review](#setup-review).

You pick one goal, such as Qwen4 answering on the GPU or a browser chat that works. You start the connection and we do the setup on your own PC, in one remote session of up to 90 minutes. You see every command before it runs.

- **What you have at the end:** your goal works, or you have the exact blocker and the next steps in writing. Either way you get a short written follow-up with the commands, the settings we changed and how to undo them. Free extra: you may ask one follow-up question by email within 14 days.
- **What you don't have to work out alone:** whether the cause is the BIOS memory setting, the boot parameters, GPU access, Ollama or `llama.cpp`, or the model file. If a step already failed, we start there.
- **Why with us:** we wrote this guide and measured its recipes on our own 128 GB Beelink. Upstream, 19 of our engineering pull requests have been merged into 13 open-source projects, llama.cpp and Lemonade among them ([the list](UPSTREAM_CONTRIBUTIONS.md)).
- **Your part:** before the session you back up everything you can't miss and check that the backup works. Without a backup we don't touch drivers, the kernel, BIOS, firmware, startup settings or disks. We then do the safe steps or move the session. With a backup, each of those steps still needs your yes first.
- **You stay in charge:** you type your own passwords and can stop at any time. We do not record the session, have no access after it ends, and keep what you show us confidential.
- **Before you pay:** asking is free. You get the scope and the total price in writing first, and if we can't help with your PC or goal, we say so before you pay.

For one 128 GB Strix Halo PC on Ubuntu 24.04. Other memory sizes or Windows: diagnosis only, by agreement.

Not included: reinstalling an operating system, repairing hardware, recovering data, work while you are away, or a guaranteed speed.

## Team Setup

€1,089 including VAT (€900 without). For business customers only.

We set up one 128 GB Strix Halo PC with Ubuntu 24.04 in your office as a private chat for your team. We agree on the model before you pay. We have yet to verify Qwen4 with five people using the chat at once.

- **What you get:** the chat for up to five people, a check after a restart and a written handover.
- **What you don't have to work out alone:** which model and chat client fit, how your people log in, and who can reach the PC on your network. We agree on these in writing before you pay, with the checks that must pass and what happens if one fails. [The list is below](#when-an-installation-counts-as-delivered).
- **After the handover:** you manage updates, access and backups yourself.

<a id="when-an-installation-counts-as-delivered"></a>

## Team Setup And Custom Work: When It Counts As Delivered

This part is for Team Setup and custom work only. There we agree in writing,
before you pay, which checks must pass and what happens if one fails. Live
Setup is delivered when the session is over and you have the written follow-up.
That says your goal works, or gives the exact blocker and the next steps.

For Team Setup and custom work, agree on the exact model,
client, GPU use, login, loopback/network boundary and restart/reboot checks in
[the acceptance checklist](LOCAL_CHAT_START.md#4-acceptance-when-is-the-installation-working).
Record the results, hand over versions and backup/update ownership, and agree
on the remedy for a failed acceptance before payment. Installing packages or
passing a text-only smoke test is not by itself completed delivery.

## Independent Reproduction Sprint

**Starting price: EUR 950**

For a PC maker, model publisher, runtime team, developer, reviewer, or vendor that wants
an independent Strix Halo reproduction of one clearly scoped claim or route.

A normal sprint includes:

- One agreed model or artifact, backend, and primary question.
- A written test plan before execution.
- Exact hardware, software, command, model, and quantization metadata.
- Cold or warm controls where they materially affect the result.
- Repeats, raw logs, structured results, caveats, and failed-path notes.
- A concise findings report with claim-to-evidence links.

Public publication is optional and must be agreed before the work starts. If a
paid result becomes public, the relationship and scope are disclosed. Private
results do not become public benchmark claims without written permission and a
separate evidence review.

## OEM Buyer-Path Pilot

**Starting price: EUR 2,500 plus access to the target system**

For an OEM, system vendor, reviewer, or developer-relations team that wants a
reproducible path from a retail AI PC to working local AI.

A normal pilot covers:

- One named system and operating-system path.
- BIOS, firmware, memory, driver, and runtime capture.
- Two agreed runtime paths and up to three named workloads.
- Setup interventions, failures, restart persistence, and capability checks.
- A public or private technical report, depending on the agreed scope.
- Raw evidence and factual review, without vendor editorial control over the
  conclusions.

The goal is to reduce buyer and support friction: make the system easier to
evaluate, configure, reproduce, review, and recommend.

## Custom Local-AI Proof Of Concept

Custom work can cover a private local model, API, retrieval workflow, coding
assistant, serving route, or deployment decision. These projects are quoted
after a short technical intake because hardware access, privacy, data,
licensing, and success criteria vary substantially.

Email `info@strixhaloguide.com` with the subject `Strix Halo service request: custom`.

## How To Request A Scope

Ask on the [services page](https://strixhaloguide.com/services/?from=readme), or email `info@strixhaloguide.com` with the subject:

```text
Strix Halo service request: [setup / reproduction / OEM pilot / custom]
```

For Setup Review and Live Setup, your PC, your goal and the step where you are
now are enough. For other scopes, include the fields in
[`SERVICE_INTAKE.md`](SERVICE_INTAKE.md). Never send passwords, keys or payment
details. Do not send private model weights, personal data or confidential logs
before a secure handling method and scope have been agreed.

The request is reviewed first. Work starts only after the scope, deliverables,
schedule, price, confidentiality, publication status, and payment terms are
confirmed in writing.

## Commercial And Editorial Boundaries

- Setup Review, Live Setup and Team Setup have the fixed prices above. Other scopes list starting
  prices in euros; applicable VAT and invoice treatment are confirmed before payment.
- Purchasing time or a report does not guarantee that an issue can be fixed or
  that a target speed, quality score, or compatibility result will be reached.
- Additional work outside the agreed scope requires approval.
- Client data and credentials remain the client's responsibility. Back up
  important data before any remote session.
- Vendors may correct factual errors. They do not receive editorial control
  over independent public conclusions.
- Sponsored, loaned, gifted, affiliate, and early-access work is disclosed
  according to [`VENDOR_DISCLOSURE.md`](VENDOR_DISCLOSURE.md).

