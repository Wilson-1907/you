# Phase 1 Onboarding & Task Breakdown

Team, schedule, and onboarding checklist for **Phase 1 — Edge + Mapping**.
Start date: **Monday, Aug 31, 2026**. All estimates assume an 8-hour workday.

## ⚠️ Read this first: the critical-path risk

The original 3-role plan assumed ML and Edge work were done by **different**
people, running in parallel (ML engineer works against fixture data while the
edge dev builds camera drivers — cuts real calendar time roughly in half).

With Wilson now offloading **COLMAP integration** (5 dev-days) from Victoria's
ML track, Victoria's remaining load is **Edge-agent (10 days) + SpatialLM
inference + room segmentation + OCR labelling (11 days) = 21 dev-days
(~4.2 weeks)** of sequential coding — she's still the critical path (one
person can't parallelize against themself), but this is back in line with
the original ~4-person estimate instead of the worse 26-day version.

**Realistic Phase 1 duration with this roster: ~7–9 weeks**, before any
further hardware surprises. Wilson's COLMAP piece has its own dependency
though: it needs to start against fixture data (public sample multi-view
image sets) rather than waiting on Victoria's real edge-agent frames, or the
offload doesn't actually save calendar time — see Wilson's section below.

## Team roster

| Person | Role(s) | Primary tracks |
|---|---|---|
| Victoria Mwaura (you) | ML Engineer + Edge Dev | `edge-agent`; SpatialLM inference, room segmentation, OCR labelling in `ml-pipeline`; `infra` (shared kickoff) |
| Wilson Kinyanjui | Backend + ML | Postgres schema in `backend`; COLMAP integration in `ml-pipeline` (offloaded from Victoria) |
| Philip Otieno | Frontend (React/Next.js) + partial Backend | `admin-dashboard`, Room Labelling API, docs |
| Bravon Orwa | Backend | Scan job API in `backend`, `infra` |
| Arnold Thiong'o | QA | Test plans, acceptance-criteria verification, integration + regression testing |

## Action items before Day 1 (blocking)

These aren't code — they're the things that will block the team if not
started immediately, since AWS and RPi/camera hardware are **not yet
provisioned** (Docker itself is already in progress — Victoria's started
provisioning it, see Day 1 setup below):

- [ ] **AWS account + S3 bucket** — needed for scan frame / point-cloud / map
  storage (`edge-agent` upload, `ml-pipeline` COLMAP output). Provisioning
  an AWS account + IAM user can take a day or two to get through approvals —
  start this today.
  - *Unblock workaround:* develop against **MinIO** (S3-compatible,
    runs in docker-compose) locally and swap the endpoint for real S3 later —
    no need to block Week 1 on this. Useful for both Victoria's edge-agent
    upload and Wilson's COLMAP output.
- [ ] **RPi + test camera** (Hikvision or generic RTSP/ONVIF) — physical
  hardware Victoria needs to validate the edge-agent drivers against reality.
  Order **today**; shipping lead time is the biggest schedule risk in this
  whole plan, worse than any coding estimate.
  - *Unblock workaround:* build and unit-test the `HikvisionDriver` against
    mocked HTTP responses (per the issue's own acceptance criteria) and the
    `RtspDriver` against a local RTSP test stream (e.g. `mediamtx` +
    a looped video file in Docker) until real hardware arrives.
- [x] **GPU/compute for SpatialLM** — confirmed ready. Victoria: share access
  details (instance type, how to connect) with the team in the repo README
  or wiki once you're onboarded so it's not tribal knowledge.
- [ ] **GitHub repo access** — add Philip, Bravon, Wilson, Arnold as
  collaborators on `torieeee/indoornav` with write access.
- [ ] **CODEOWNERS update** — `.github/CODEOWNERS` currently routes 100% of
  review to `@torieeee`. Once everyone has GitHub handles, add Bravon/Wilson
  as owners of `apps/backend/`, Wilson also on `apps/ml-pipeline/` alongside
  Victoria, and Philip as owner of a new `apps/admin-dashboard/` path (it
  doesn't exist yet — Philip creates it as his first task).
- [ ] **Comms channel** — pick one (Slack/Discord/etc.) and a daily standup
  time everyone can hit.

## Shared Day 1 setup (everyone)

1. Clone the repo, checkout `main`, read `README.md` and the
   [wiki](../../wiki) (`Home.md` — architecture, decisions made, phase status).
2. Install Docker + Docker Compose. From `infra/`, run `docker-compose up` —
   confirm `backend` (port 8000), `db` (Postgres 15), `redis` boot cleanly.
   Victoria has already started this — check with her before re-provisioning
   from scratch, and add a `minio` service to `infra/docker-compose.yml` for
   the local S3 workaround above if it's not there yet.
3. Python folks (Victoria, Bravon, Philip's backend slice): each app
   (`apps/backend`, `apps/edge-agent`, `apps/ml-pipeline`) has its own
   `pyproject.toml`, Python 3.11, `ruff` + `pytest`. Per app:
   ```
   cd apps/<app>
   pip install -e ".[dev]"
   pytest tests/ -v      # placeholder test should pass
   ruff check .
   ```
4. Everyone: read through the open issues under the **"Phase 1 - Edge +
   Mapping"** milestone and the label scheme (`type:`, `phase:`, `priority:`,
   `component:`) — that's how work is tracked, not this doc. This doc tells
   you *what order* to work them in and *who* owns what; GitHub issues are
   the source of truth for acceptance criteria.
5. Agree on: daily standup time, PR review turnaround expectation (recommend
   same-day for a team this size), and where the comms channel lives.

## Daily rhythm (applies to everyone, every day)

- **Standup** (15 min, same time daily): what you finished yesterday, what
  you're doing today, anything blocking you. Victoria's blockers matter most
  here — she's the critical path, so surface her blockers immediately rather
  than at end of week.
- **Focused coding blocks** against the issue you're on. Update the GitHub
  issue status (or move it on the project board) when you start/finish one —
  Arnold needs to know what's actually done and ready to test.
- **PRs**: open small, reviewable PRs per issue (not one PR per week). Tag a
  reviewer same-day. Nobody merges their own PR.
- **End of day**: leave a short note on any issue you're mid-way through so
  the next day (or a teammate, if you're out) can pick it up without
  re-deriving context.

## Weekly rhythm (applies to everyone, every week)

- **Monday**: review the week's target issues (below), confirm nothing
  changed since last week (e.g. hardware still not arrived → adjust).
- **Friday**: demo whatever's working (even partial) to the rest of the team
  — this is how Philip/Bravon/Arnold find out Victoria's edge-agent output
  format early, instead of at integration time.
- **Retro** (15 min, Friday): what slowed you down this week — feed it back
  into next week's plan.

---

## Victoria Mwaura — ML Engineer + Edge Dev

**Total load: 21 dev-days (~4.2 weeks pure coding), realistically 6–8 weeks
with hardware/debugging overhead.** This is the phase's critical path —
everyone else is downstream of your output at some point, and Wilson's
COLMAP work specifically depends on you shipping the edge-agent data
contract (frame format, S3 path convention) before his own can be trusted
against real data.

Order matters here: do **Edge-agent first**, so Wilson, Bravon, and Philip
get that real data contract to build against early instead of guessing.
Don't wait for real hardware to start — use the mocked/local-stream
workarounds above.

| Week | Focus | Issues |
|---|---|---|
| 1 | Infra kickoff (shared, Day 1) + Edge-agent drivers | Docker-compose (already in progress) + monorepo structure (pair w/ Bravon); Hikvision ISAPI driver; start RTSP driver |
| 2 | Edge-agent, finish | RTSP driver; camera driver registry; scan trigger HTTP endpoint |
| 3 | Edge-agent → handoff | Frame upload to S3 + webhook (edge-agent **done** — tell Wilson/Bravon/Philip the contract is live, this unblocks Wilson's COLMAP validation against real data); start SpatialLM-Llama-1B inference |
| 4 | ML pipeline | SpatialLM-Llama-1B inference integration (depends on Wilson's COLMAP `.ply` output — sync with him mid-week) |
| 5 | ML pipeline | Room segmentation (Shapely); start OCR auto-labelling |
| 6 | ML pipeline, finish + buffer | OCR auto-labelling; integration debugging buffer (SpatialLM is the least predictable piece here — budget real time, don't compress it) |
| 7–8 | Buffer / hardware catch-up | Reserved for RPi hardware arriving late, real-camera validation replacing the mocked drivers, and fixes surfaced by Arnold's integration testing |

**Onboarding specifics for you:** you already know the repo (it's under your
GitHub handle). Your first non-coding task is documenting the GPU/compute
access path for SpatialLM so it's not only in your head, and deciding
today whether to order the RPi/camera hardware yourself or hand that to
whoever handles procurement.

---

## Bravon Orwa — Backend

**Total load: ~6 dev-days (~1.2 weeks).** You can start immediately —
none of your work depends on anyone else's.

| Week | Focus | Issues |
|---|---|---|
| 1 | Infra | Set up ruff/pytest/pyproject for all Python apps + CI (docker-compose itself is already in progress via Victoria — coordinate rather than redo it) |
| 2 | Scan job API | Implement scan job API (`POST /scans`, `GET /scans/{id}`, Celery integration) — needs Victoria's edge-agent scan-trigger contract from her Week 2, so sync with her directly before finalizing the integration |
| 3+ | Slack — use it | You'll finish well ahead of Victoria/Wilson's ML tracks. Options: help Philip finish the Room Labelling API, support Arnold's integration testing from the backend side, or start early Phase 2 prep (Neo4j schema groundwork). Don't let this slack go to waste given Victoria is the bottleneck — check in with her weekly on whether anything on her plate can be split off. |

**Onboarding specifics for you:** Day 1, get `apps/backend` running locally
via docker-compose (backend + db + redis) before touching anything —
confirms your environment matches CI.

---

## Wilson Kinyanjui — Backend + ML

**Total load: ~8 dev-days (~1.6 weeks) minimum**, split across two
different codebases (`apps/backend`, `apps/ml-pipeline`) — expect more
context-switching overhead than the single-track people on this team.

Your COLMAP piece is the whole point of splitting Victoria's ML load off
her — but it only saves calendar time if you **don't wait** for her
edge-agent output before starting. Prep against fixture data (a public
sample multi-view image set, e.g. an ETH3D or COLMAP demo dataset) in
parallel with your schema work, then re-validate against Victoria's real S3
frames once her Week 3 handoff lands. If you wait for real data first, the
offload doesn't actually shorten the critical path.

| Week | Focus | Issues |
|---|---|---|
| 1 | Backend | Design PostgreSQL schema (buildings, scans, rooms, maps) via Alembic — also gives you the data model COLMAP's output eventually needs to fit into |
| 2 | ML, against fixtures | Start COLMAP structure-from-motion integration using sample/fixture frame data, in parallel with Victoria's edge-agent work — don't block on her |
| 3 | ML, real data | Re-validate COLMAP against Victoria's real S3 frame contract once she confirms it's live (her Week 3); tell Victoria as soon as `.ply` output is stable, since her SpatialLM work (her Week 4) consumes it |
| 4+ | Support | Available to help Bravon on backend, or pick up Phase 2 prep — coordinate with Arnold on verifying COLMAP output quality against real scan data as it comes in |

**Onboarding specifics for you:** you're the one person straddling two of
the team's codebases — get both `apps/backend` and `apps/ml-pipeline`
running locally Day 1, not just the one you start with. Confirm with
Victoria what GPU/compute access looks like for you specifically (COLMAP
itself is CPU/GPU-flexible, but you'll want to sanity-check point-cloud
output against what SpatialLM expects downstream).

---

## Philip Otieno — Frontend (React/Next.js) + partial Backend

**Total load: ~11 dev-days (~2.2 weeks).** Note: `apps/admin-dashboard`
**doesn't exist in the repo yet** — scaffolding a Next.js app there is your
actual first task, before the floorplan viewer issue.

| Week | Focus | Issues |
|---|---|---|
| 1 | Scaffold + build against mocks | Create `apps/admin-dashboard` (Next.js, not yet in the monorepo — add its own lint/test setup consistent with the Python apps' pattern); start floorplan viewer UI against a mocked map API response |
| 2 | Frontend, continue against mocks | Room label editor UI (mock candidate labels + PATCH call); scan trigger UI (mock job status polling) |
| 3 | Backend slice + docs | Room labelling API (`GET /maps/{id}/rooms`, `PATCH /rooms/{id}/label`) — pairs naturally with your own label editor UI, so you own both ends of this feature; write edge agent RPi setup guide (wiki) |
| 4 | Integration + docs | Swap mocked APIs for the real backend endpoints (Bravon's scan API, your own room API); document architecture decisions ADR-001–005 |

**Onboarding specifics for you:** you're listed for both frontend and
backend — the Room Labelling API pairing above is deliberate so you're not
context-switching between unrelated features, just both halves of one. Node
version: none is pinned yet in the repo (no `admin-dashboard` app exists) —
pick a current LTS Node and add a `.nvmrc` when you scaffold the app so
everyone else matches it.

---

## Arnold Thiong'o — QA

QA isn't in the original Phase 1 issue list — the acceptance criteria on
each issue were written as if the assignee self-verifies. Your job is to
verify independently and catch integration gaps between components that a
single-issue acceptance-criteria checklist won't surface (e.g. does the
frame format Victoria's edge-agent uploads actually match what Wilson's
COLMAP wrapper and Victoria's own SpatialLM step expect weeks later?).

| Week | Focus |
|---|---|
| 1 | Write the Phase 1 test plan: one section per component (edge-agent, ml-pipeline, backend, admin-dashboard), covering each issue's acceptance criteria plus the cross-component contracts (frame format, S3 paths, API payloads). Get sign-off from all devs that you've read their issues correctly. |
| 2–3 | As Victoria's edge-agent work lands (Week 2–3), verify against real or mocked hardware: driver auth, frame capture, scan trigger endpoint, S3 upload. File issues for gaps rather than fixing them yourself. |
| 3–4 | As Wilson's COLMAP output and Bravon's backend API land, verify: point-cloud quality against fixture vs. real data, schema integrity, scan job lifecycle (pending → running → complete/failed), Celery integration end-to-end. |
| 4–5 | As Philip's frontend lands, do UI/UX pass against the real backend: floorplan viewer, label editor, scan trigger UI polling and error states. |
| 5–6 | As Victoria's SpatialLM/segmentation/OCR work lands (the remaining long pole), this is your heaviest stretch: SpatialLM parsing correctness, room segmentation edge cases (the issue itself calls out "handle open wall segments gracefully" — verify that explicitly), OCR labelling confidence scores. |
| 6–8 | Full end-to-end regression: trigger a real scan from the admin dashboard → confirm it flows through edge capture → S3 → COLMAP (Wilson) → SpatialLM (Victoria) → room segmentation → labelling API (Bravon/Philip) → back to the dashboard. This is the actual Phase 1 sign-off gate — don't let it get skipped because individual issues passed their own acceptance criteria. |

**Onboarding specifics for you:** you'll be blocked from doing anything
meaningful in Week 1 beyond planning, since nothing's built yet — that's
expected, not a sign you're behind. Get read access to the AWS/S3 bucket and
GPU access details early so you're not blocked *again* in Week 3 waiting on
credentials.

---

## Definition of done for Phase 1

Not "all 19 issues closed" — that's necessary but not sufficient. Phase 1 is
done when Arnold's Week 6–8 end-to-end regression (trigger scan → 3D map →
labelled rooms visible in the dashboard) passes against real hardware, not
just mocks. Flag this explicitly at the Week 6 demo so nobody assumes "my
issues are closed" means "phase is done."
