"""Backward-compatible entry point for the RAIN demonstration."""

import runpy  # noqa: I001


if __name__ == "__main__":
    runpy.run_module("rain_risk", run_name="__main__")
