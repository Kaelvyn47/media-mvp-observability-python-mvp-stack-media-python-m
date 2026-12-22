"""The day-one media ingestion and creator delivery decision."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Callable

from infrai_client import infrai


@dataclass(frozen=True)
class AssetRequest:
    asset_id: str
    creator_id: str
    duration_seconds: int


@dataclass(frozen=True)
class DeliveryDecision:
    asset_id: str
    state: str
    creator_id: str


def process_asset(
    request: AssetRequest,
    processor: Callable[[AssetRequest], bool],
    api: Any = infrai,
) -> DeliveryDecision:
    """Process one asset and make the creator-facing state explicit."""
    api.logs.ingest({"entries": [{"message": "asset_ingestion_started", "level": "info", "metadata": asdict(request)}]})
    try:
        processed = processor(request)
    except Exception as exc:
        api.errors.capture({"exception": str(exc), "context": asdict(request)})
        return DeliveryDecision(request.asset_id, "processing_failed", request.creator_id)

    state = "ready_for_delivery" if processed else "processing_failed"
    api.metrics.report({"name": "asset_processing", "value": 1, "type": "counter", "tags": {"state": state}})
    api.logs.ingest({"entries": [{"message": "asset_processing_finished", "level": "info", "metadata": {"asset_id": request.asset_id, "state": state}}]})
    return DeliveryDecision(request.asset_id, state, request.creator_id)


def schedule_health_check(task_url: str, api: Any = infrai) -> dict[str, Any]:
    """Use the same Infrai key and base URL to schedule a health check."""
    return api.cron.create({"cron_expr": "*/5 * * * *", "task": task_url})


def main() -> None:
    request = AssetRequest("asset-demo-001", "creator-001", 94)
    result = process_asset(request, lambda asset: asset.duration_seconds > 0)
    schedule_health_check("https://example.com/health/media")
    print(asdict(result))


if __name__ == "__main__":
    main()
