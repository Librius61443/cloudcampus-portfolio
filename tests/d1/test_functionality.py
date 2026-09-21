"""Deliverable 1 student-authored functional tests.

Implement the ten test functions named in Handout Section 13.
Run the completed Compose system before running this file.

Test only the published HTTP APIs at:
    Resource Service: http://127.0.0.1:8001
    Reservation Service: http://127.0.0.1:8002

Do not import application modules. Each test must create its own prerequisite
data, use unique identifiers and future slots, and make clear assertions.

Required functions:
    test_create_valid_resource
    test_reject_invalid_resource_capacity
    test_retrieve_created_resource
    test_filter_resources
    test_update_resource
    test_create_reservation_for_active_resource
    test_reject_reservation_for_disabled_resource
    test_reject_occupied_slot
    test_list_only_requesting_user_reservations
    test_cancel_reservation
"""
