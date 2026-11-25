
from datetime import UTC


class AnalyticsEventProcessor:
    def __init__(self, hdfs_store):
        self.hdfs_store = hdfs_store

    def process(self, event):
        # Serialize event fields to JSON-compatible
        # values using the required camel-case names.
        document = event.model_dump(mode="json")

        # Normalize timestamp to required UTC Z format.
        occurred = event.occurredAt.astimezone(UTC)
        document["occurredAt"] = (
            occurred.isoformat().replace("+00:00", "Z")
        )

        # Store one immutable historical record.
        result = self.hdfs_store.store_event(
            event.eventId,
            document
        )

        return result
