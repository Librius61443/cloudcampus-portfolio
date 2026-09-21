"""Deliverable 2 student-authored functional tests.

Implement the ten test functions named in Handout Section 20. Start the
completed D2 Compose system, including one Access Worker, before
running this file.

Test only the published HTTP and RabbitMQ contracts. Do not import application
modules from Resource Service, Reservation Service, or the Access component.
The small helpers in ``tests.d2.support`` are available for concurrency,
message publication, provider control, and bounded polling.

Required functions:
    test_concurrent_booking_has_one_winner
    test_confirmation_event_eventually_grants_access
    test_paused_provider_leaves_access_pending
    test_released_provider_eventually_grants_access
    test_cancellation_eventually_revokes_access
    test_access_requires_user_header
    test_access_hides_another_users_record
    test_duplicate_confirmation_is_idempotent
    test_duplicate_cancellation_is_idempotent
    test_unknown_access_returns_not_found
"""
