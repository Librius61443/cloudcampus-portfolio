
import sys
import json


def main():
    # Hadoop sends input events through stdin.
    for line in sys.stdin:
        # Convert one JSON line to a Python dictionary.
        event = json.loads(line)

        # Extract the resource and reservation date.
        resource_id = event["resourceId"]
        date = event["slot"][:10]

        # Determine what this event contributes.
        if event["eventType"] == "ReservationConfirmed":
            confirmed = 1
            cancelled = 0

        elif event["eventType"] == "ReservationCancelled":
            confirmed = 0
            cancelled = 1

        else:
            raise ValueError("Unsupported event type")

        # Build the required composite key.
        key = json.dumps(
            [resource_id, date],
            separators=(",", ":"),
            ensure_ascii=False
        )

        # Output key<TAB>confirmed<TAB>cancelled.
        print(f"{key}\t{confirmed}\t{cancelled}")


if __name__ == "__main__":
    main()
