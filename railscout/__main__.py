"""CLI entrypoint: python -m railscout {appraise,verify,cycle,status,compact}."""

from .cli import main

__all__ = ["main"]

if __name__ == "__main__":
    raise SystemExit(main())
