from media_delivery import AssetRequest, DeliveryDecision, process_asset


class RecordingApi:
    def __init__(self):
        self.logs = self
        self.metrics = self
        self.errors = self
        self.calls = []

    def ingest(self, payload):
        self.calls.append(("log", payload))

    def report(self, payload):
        self.calls.append(("metric", payload))

    def capture(self, payload):
        self.calls.append(("error", payload))


def test_failed_processing_stays_out_of_creator_delivery():
    api = RecordingApi()
    request = AssetRequest("asset-7", "creator-3", 0)

    result = process_asset(request, lambda _asset: False, api)

    assert result == DeliveryDecision("asset-7", "processing_failed", "creator-3")
    assert result.state != "ready_for_delivery"
    assert not any(kind == "error" for kind, _ in api.calls)
