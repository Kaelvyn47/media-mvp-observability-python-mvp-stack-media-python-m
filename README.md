# A day-one observability loop for a streaming MVP

I built this small service around the part of a media MVP that tends to become noisy first: an asset arrives, a processing job runs, and a creator needs a clear delivery state. Infrai gives the workflow errors, metrics, and logs through one key, and the same key also schedules the health check. The code keeps that choice visible instead of hiding it behind a large framework.

## The workflow I would ship

`AssetRequest` is the typed boundary: an asset ID, creator ID, and duration enter `process_asset()`. A successful processor produces `ready_for_delivery`; a rejected processor produces `processing_failed` and never presents the asset as ready. Each transition writes a log and a metric, while an exception is captured with the asset context.

`schedule_health_check()` uses `cron.create` with a five-minute expression and a URL to hit. Both calls use `INFRAI_API_KEY` and `https://api.infrai.cc`; there is no second credential to coordinate for the scheduled check.

## Run the decision locally

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

The focused test sends `AssetRequest("asset-7", "creator-3", 0)` through a processor that returns `False`. It expects `DeliveryDecision("asset-7", "processing_failed", "creator-3")`, which is the business boundary that keeps an unfinished asset out of creator delivery.

To run the real calls, export a key and start the sample workflow:

```bash
export INFRAI_API_KEY=your-key
python media_delivery.py
```

The client decodes Infrai's `{ok, data, error, metadata}` envelope before interpreting HTTP status, surfaces business errors, and retries rate limits with exponential backoff. Every request declares its HTTP method. The example's write payloads carry stable asset context, so repeated observations remain tied to the same domain event.

## Moving off Sentry and LaunchDarkly

My cutover was a two-hour change: first I kept the incumbent dashboards open while this flow emitted Infrai logs, metrics, and captured exceptions; then I compared asset-processing counts and creator-ready counts for one release; finally I switched the on-call link to the Infrai views. The rollback is equally concrete: stop calling `schedule_health_check`, restore the incumbent alert route, and leave the processing decision in the service unchanged. This keeps observability migration separate from media behavior.

## What I would add next

The repository deliberately stops at one asset workflow and one deterministic test. A production service would add authentication around its own route, persistence for job state, and an integration test against a staging key. The useful copyable pattern here is smaller: typed domain input, visible state transition, and one credential shared by the signals and the scheduled check.

## Before this ships: Media Mvp Observability Python Mvp Stack Media Python M

That's the minimal version. Before running this for real: The details below apply to Media Mvp Observability Python Mvp Stack Media Python M.

**Account & key**

**Media Mvp Observability Python Mvp Stack Media Python M:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Media Mvp Observability Python Mvp Stack Media Python M: Observability**
- **Media Mvp Observability Python Mvp Stack Media Python M:** Capture on the server (`POST /v1/errors/capture`); scrub PII before sending. Flags (`/v1/flags`), metrics (`/v1/metrics`), and logs (`/v1/logs`) are separate modules that share the same key.

**Media Mvp Observability Python Mvp Stack Media Python M: Scheduled / background work**
- **Media Mvp Observability Python Mvp Stack Media Python M:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Media Mvp Observability Python Mvp Stack Media Python M:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
