# MVP: Autonomous DevOps SRE Agent (local, dockerized, MCP-first)

Description

You’ll build a local SRE agent that monitors a small Docker “production” (fake app + observability stack), detects incidents via alerts, pulls supporting evidence (metrics + logs), asks a local LLM served by vLLM to diagnose and plan, then takes safe actions (Slack notify + GitHub issue) — all through MCP tool interfaces. Later you add a drop-in UI that shows alert → evidence → reasoning → actions.



## What are we building?

A system with:
	1.	Streaming telemetry (metrics + logs) from a demo service
	2.	Observability: Prometheus + Alertmanager + Loki (+ Grafana for visibility)
	3.	Agent: FastAPI orchestrator with an MCP client
	4.	Tools via MCP:
	•	Prometheus MCP (query metrics / alert state)
	•	Loki MCP (query logs)
	•	Actions MCP (Slack + GitHub)
	5.	Reasoning: vLLM (local LLM) producing structured, tool-using decisions

MVP actions are intentionally “safe”:
	•	✅ Slack alert message
	•	✅ GitHub issue creation (with evidence + suggested next steps)
	•	❌ No auto-restart, no scaling, no config changes (those come later behind policy/approval)



## Why this MVP?

	•	Realistic: same core building blocks used in production SRE workflows (alerts, logs, metrics, runbooks)
	•	Agentic: the LLM decides what to inspect next and which tool to call
	•	Modular: MCP isolates tooling and schemas, keeps your agent clean, makes it easy to add tools later
	•	Local & cheap: everything runs in Docker, inference is local with vLLM
	•	Resume-worthy: shows end-to-end engineering (infra + backend + agent + safety + evaluation)



## How it works (final architecture)

Data/Signals

	•	telemetry-gen emits:
	•	/metrics endpoint (Prometheus scrape, near-real-time)
	•	JSON logs to stdout (Promtail → Loki, streaming)

Events

	•	Prometheus rule fires → Alertmanager sends webhook to sre-agent

Agent loop (event-driven + evidence)

	1.	Observe (on webhook): ask MCP tools for context
	2.	Diagnose (vLLM): classify incident + request more evidence if needed
	3.	Plan (vLLM): propose actions with risk labels
	4.	Act (policy gate): execute allowed MCP actions (Slack/GitHub)

“Streaming” expectation

	•	Alerts are push (real-time events)
	•	Metrics/logs are rolling-window pull (last 1–10 minutes) — practically real-time for MVP


## Final Build Phases (the plan you’ll follow)

Phase 1 — Build the local observability lab (no agent)

Goal: you have real, streaming metrics/logs and can “see incidents”.

Deliverables:

	•	docker-compose.yml brings up:
	•	telemetry-gen
	•	Prometheus
	•	Alertmanager
	•	Loki + Promtail
	•	Grafana
	•	telemetry-gen:
	•	normal mode + incident mode (spikes error/latency/mem + emits error logs)
	•	Prometheus scrapes metrics successfully
	•	Loki receives logs successfully
	•	Grafana Explore shows both

Exit criteria:

	•	You can flip an incident and watch:
	•	error rate/latency jump
	•	error logs appear in Loki/Grafana


## Phase 2 — Alerts as your “event stream”

Goal: incidents turn into webhook events.

Deliverables:

	•	Prometheus alert rules (e.g. HighErrorRate, HighLatency)
	•	Alertmanager routes to a webhook URL (agent later)
	•	Temporary webhook receiver confirms payloads arriving

Exit criteria:

	•	An incident reliably produces:
	•	FIRING webhook
	•	RESOLVED webhook



## Phase 3 — MCP tooling layer (capabilities)

Goal: tools become structured + discoverable.

Deliverables (3 MCP servers, dockerized):

	1.	prom-mcp
	•	query_range
	•	query_instant
	•	active_alerts
	2.	loki-mcp
	•	search_logs
	•	error_samples(service, window)
	3.	actions-mcp
	•	notify_slack
	•	create_github_issue

Exit criteria:
	•	You can call each MCP tool from a simple client and get structured JSON back.



## Phase 4 — Agent orchestration (no LLM yet)

Goal: your agent can receive alerts and pull evidence via MCP.

Deliverables:

	•	sre-agent (FastAPI):
	•	POST /webhook/alertmanager
	•	When alert arrives:
	•	uses MCP to fetch:
	•	metrics window (e.g. last 10 min)
	•	logs window (e.g. last 5 min, filtered)
	•	creates an “IncidentContext” object and stores it

Exit criteria:
	•	For any alert, you can print/store a single JSON incident bundle:
	•	alert metadata
	•	metrics snapshot / trend
	•	log samples



## Phase 5 — vLLM reasoning + iterative evidence

Goal: it becomes truly “agentic”.

Deliverables:

	•	vLLM running in compose (OpenAI-compatible endpoint)
	•	Strict JSON schema for model output:
	•	classification + severity
	•	hypotheses + evidence pointers
	•	optional next tool queries
	•	proposed actions with risk rating
	•	Agent executes 1–2 tool-iterations:
	•	model asks for extra logs/metrics
	•	agent fetches via MCP
	•	model finalizes plan

Exit criteria:

	•	From a single alert, the system produces:
	•	incident type + severity
	•	evidence-backed hypothesis
	•	a small action plan



## Phase 6 — Safe actions (MVP “Act”)

Goal: close the loop with minimal risk.

Deliverables:

	•	Policy gate:
	•	allowlist only Slack + GitHub
	•	Slack message includes:
	•	what fired
	•	key metrics
	•	top log errors
	•	LLM diagnosis + suggested next steps
	•	GitHub issue includes:
	•	incident summary
	•	evidence
	•	proposed mitigation / runbook stub

Exit criteria:

	•	Every incident creates:
	•	1 Slack notification
	•	1 GitHub issue (deduped)



## Phase 7 — Minimal “drop-in” UI (timeline)

Goal: visual traceability.

Deliverables:

	•	Simple web UI (or minimal API + frontend later) showing timeline:
	•	Alert received
	•	Tools called (Prom/Loki)
	•	LLM outputs (diagnose/plan)
	•	Actions executed (Slack/GitHub)

Exit criteria:

	•	You can open a page and replay the entire “thought → tool → action” chain per incident.


## MVP Scope Lock (so you finish)

In scope
	•	Fake telemetry streaming
	•	Prometheus/Loki/Grafana + Alertmanager webhook
	•	MCP servers (Prom/Loki/Actions)
	•	vLLM reasoning with structured JSON + 1–2 iterations
	•	Slack + GitHub actions
	•	Timeline UI (basic)

Out of scope (post-MVP)

	•	Auto-restart/scale/config changes
	•	Kubernetes
	•	Traces/Tempo/Jaeger
	•	Multi-agent debates
	•	Full RBAC / secrets vault (nice-to-have later)


## The first concrete milestone (what you do first)

Milestone 1: “I can trigger an incident and see it in Grafana (metrics + logs).”
That means: Phase 1 done. Everything else builds on it.

If you want, next message I’ll give you the exact folder tree + file checklist for the MVP (compose + configs + the minimal telemetry-gen contract) so you can start writing code immediately without design gaps.


## Post-MVP
Yes — that’s a very natural post-MVP “Act++”: instead of only notifying + opening an issue, the agent can draft a fix, run checks, and open a PR to a dev branch. The key is to do it in a safe, bounded way so it doesn’t become a chaos monkey.

What post-MVP becomes

From: “Detect incident → explain → notify → open issue”
To: “Detect incident → explain → propose fix → implement fix in sandbox → run tests → open PR → request review”

Think of it as an SRE-to-Dev handoff pipeline automated.


## Architecture add-ons (post-MVP)

New capabilities (best as MCP servers)

	1.	Repo MCP (GitHub)
	•	clone repo / get file tree
	•	create branch
	•	commit changes
	•	open PR
	•	comment on PR with evidence & rationale
	•	trigger CI / read CI status
	2.	Code Runner MCP
	•	run unit tests / linters in an isolated container
	•	optionally run a minimal reproduction script
	•	capture logs/artifacts
	3.	Patch/Change MCP (optional)
	•	structured editing tools (apply patch, search/replace, AST-based edits)
	•	enforces constraints like “only touch these directories”

New agent roles (coding agents)

You can keep one orchestrator but introduce “roles” internally:

	•	Triage Agent: converts incident → suspected subsystem + hypothesis
	•	Fix Agent: generates code change plan + patch
	•	Verifier Agent: runs tests, checks diff quality, ensures policy compliance
	•	PR Agent: writes PR title/body, links evidence, assigns reviewers

(You can run them sequentially; don’t overcomplicate with multi-agent concurrency at first.)


## What problems this can realistically fix

Start with safe, mechanical fixes where automation is high-success:

	•	Add missing timeout / retry (client config)
	•	Add circuit breaker / fallback path
	•	Improve error handling (catch specific exception, better logging)
	•	Fix config default (env var missing)
	•	Add alert/runbook docs (docs-only PR)
	•	Add guardrails (rate limit, input validation)
	•	Add tests for regression once reproduced

Avoid (until much later):

	•	Deep refactors
	•	Database migrations
	•	Anything requiring product decisions


## The “PR loop” (step-by-step)

1) Trigger

Alert fires → agent builds incident context (same as MVP).

2) Decide if code-fix mode is allowed

Policy gate based on:

	•	severity
	•	confidence score
	•	affected service repo known?
	•	reproducible?
	•	“automation allowed” label present?

If not allowed → create issue only (fallback).

3) Build a minimal reproduction (best effort)

Agent uses logs/metrics to propose:

	•	failing scenario
	•	probable file/area
	•	test you can add

If no repro is possible, it can still do a docs/runbook PR.

4) Sandbox branch + patch
	•	clone repo (read-only token if possible, PR via bot token)
	•	create branch like: agent/fix-high-errorrate-2026-01-28
	•	apply changes (small diff, focused)

5) Verification (non-negotiable)

Run in isolated container:
	•	lint/format
	•	unit tests
	•	minimal integration test if exists

If tests fail:
	•	either iterate up to N times
	•	or stop and open an issue with “attempted fix + failing logs” (no PR)

6) Open PR to dev branch

PR body should include:

	•	incident summary + timestamps
	•	evidence (prometheus query results + log snippets)
	•	what changed + why it should fix
	•	risk assessment + rollback notes
	•	test results (command + output summary)

7) Human-in-the-loop approval

Even post-MVP, keep:

	•	auto-PR only (no auto-merge)
	•	require code owner review
	•	require CI green

⸻

Guardrails you should enforce (or it will bite you)

	•	Allowlist repos + directories (e.g., only /services/api not /infra)
	•	Max diff size (e.g., ≤ 200 lines changed)
	•	No secrets access in prompts (strip tokens, env)
	•	Deterministic tool logs (audit trail: what tools ran, what commands executed)
	•	Rollback plan in PR template
	•	Rate limit PR creation (avoid spam during incident storms)

⸻

How this integrates with your existing MVP

Your MVP already has:

	•	event stream (Alertmanager)
	•	evidence collectors (Prom/Loki)
	•	reasoning (vLLM)
	•	actions (Slack/GitHub issue)

Post-MVP simply adds a new action path:

	•	create_github_issue  ✅ (existing)
	•	open_pull_request ✅ (new)
	•	run_tests ✅ (new)

And upgrades “Plan → Act” from “notify” to “patch+verify+PR”.

⸻

If you want a clean “Post-MVP Phase list”

	1.	Add Repo MCP (GitHub PR automation)
	2.	Add Code Runner MCP (tests in container)
	3.	Add PR policy gates + diff limits
	4.	Add Fix/Verifier agents (roles)
	5.	Add PR templates + runbook conventions
	6.	Add evaluation: success rate, false PR rate, time-to-PR

⸻

If you say what stack your “target service” is (Python/FastAPI? Node? etc.) and where it lives (monorepo vs multi-repo), I’ll pin down the exact PR workflow (branch naming, CI commands, minimal test suite, and the PR body template) so it’s implementation-ready.
