#!/usr/bin/env python3
"""Run the packaged review-only worker through the shared operation lock."""
import runpy
if __name__ == "__main__":
    runpy.run_module("fincopilot_api.portal_scan_worker", run_name="__main__")
