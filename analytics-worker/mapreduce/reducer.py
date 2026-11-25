
import sys
import json


def output_result(key, confirmed, cancelled):
    # Convert the JSON composite key to two values.
    resource_id, date = json.loads(key)

    retained = confirmed - cancelled
    cancellation_rate = cancelled / confirmed if confirmed > 0 else 0.0

    # Output exactly six tab-separated fields.
    print(
        f"{resource_id}\t"
        f"{date}\t"
        f"{confirmed}\t"
        f"{cancelled}\t"
        f"{retained}\t"
        f"{cancellation_rate:.6f}"
    )


def main():
    current_key = None
    confirmed_total = 0
    cancelled_total = 0

    for line in sys.stdin:
        # Mapper output has three tab-separated fields.
        key, confirmed, cancelled = line.rstrip("\n").split("\t")

        confirmed = int(confirmed)
        cancelled = int(cancelled)

        # A different key means the previous group ended.
        if current_key is not None and key != current_key:
            output_result(
                current_key,
                confirmed_total,
                cancelled_total
            )

            confirmed_total = 0
            cancelled_total = 0

        # Keep track of the current group.
        current_key = key

        confirmed_total += confirmed
        cancelled_total += cancelled

    # Output the final group after the loop.
    if current_key is not None:
        output_result(
            current_key,
            confirmed_total,
            cancelled_total
        )


if __name__ == "__main__":
    main()
