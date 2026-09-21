# CloudCampus Reservation Lifecycle Event Contract

This supplied contract defines the JSON messages exchanged between Reservation
Service and Access Worker in Deliverable 2. Do not rename properties, event
types, routing keys, or topology elements. Implement the producer and consumer
models independently within their owning services.

## Wire representation

Each message body is one UTF-8 encoded JSON object with content type
`application/json`. It contains exactly the properties defined below and no
additional properties.

| Property | Required value |
| --- | --- |
| `eventId` | Non-empty opaque identifier generated for one successful lifecycle transition. |
| `eventType` | `ReservationConfirmed` or `ReservationCancelled`. |
| `reservationId` | Non-empty reservation identifier. |
| `reservationVersion` | Strict integer `1` for confirmation or `2` for cancellation. |
| `resourceId` | Non-empty resource identifier. |
| `userId` | Non-empty reservation-owner identifier. |
| `slot` | Valid D1 one-hour UTC slot using `YYYY-MM-DDTHH:00:00Z`. |
| `occurredAt` | Time the lifecycle transition completed, serialized as ISO 8601 UTC ending in `Z`. |

Identifiers containing only whitespace are invalid. `reservationVersion` must
not be a string, Boolean, decimal, or `null`. `occurredAt` may contain
fractional seconds but must be timezone-aware and normalized to UTC in the
published message.

## ReservationConfirmed

`ReservationConfirmed` records successful creation of a confirmed reservation.
It always has `reservationVersion` 1.

```json
{
  "eventId": "evt-confirmed-123",
  "eventType": "ReservationConfirmed",
  "reservationId": "res-456",
  "reservationVersion": 1,
  "resourceId": "room-204",
  "userId": "user-41",
  "slot": "2026-10-14T13:00:00Z",
  "occurredAt": "2026-10-01T15:42:17Z"
}
```

## ReservationCancelled

`ReservationCancelled` records the successful first cancellation of a
reservation. It always has `reservationVersion` 2.

```json
{
  "eventId": "evt-cancelled-789",
  "eventType": "ReservationCancelled",
  "reservationId": "res-456",
  "reservationVersion": 2,
  "resourceId": "room-204",
  "userId": "user-41",
  "slot": "2026-10-14T13:00:00Z",
  "occurredAt": "2026-10-02T11:12:13Z"
}
```

## RabbitMQ routing

| Event type | Exchange | Routing key | Destination queue |
| --- | --- | --- | --- |
| `ReservationConfirmed` | `reservation.events` | `reservation.confirmed` | `access.events` |
| `ReservationCancelled` | `reservation.events` | `reservation.cancelled` | `access.events` |

The exchange is durable and has type `direct`. The queue and bindings are
durable. Published lifecycle messages are persistent.

## Event identity and redelivery

Different successful lifecycle transitions use different `eventId` values.
Confirmation version 1 and cancellation version 2 for the same reservation are
therefore separate events with separate identifiers.

RabbitMQ redelivery is another delivery of the original message, not another
lifecycle transition. A redelivered message retains the same body, `eventId`,
and `reservationVersion`.

Rejected creation and cancellation operations do not produce lifecycle events.
The complete publication rules are defined in Section 10 of the Deliverable 2
handout.
