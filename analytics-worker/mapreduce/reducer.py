#!/usr/bin/env python3
"""Hadoop Streaming reducer entry point.

TODO(deliverable-3): Read sorted mapper records from standard input, aggregate
each resource-and-date group, and emit the exact six-column tab-separated
result required by the handout.

Keep diagnostics on standard error because standard output is Hadoop data.
"""
