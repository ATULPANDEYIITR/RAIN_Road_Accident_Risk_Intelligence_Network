"""Backward-compatible entry point for the RAIN demonstration."""


def main() -> None:
    """Run the packaged RAIN demonstration."""
    from rain_risk.cli import main as cli_main

    cli_main()


if __name__ == "__main__":
    main()
