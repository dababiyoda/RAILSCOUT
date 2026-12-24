"""``python -m railscout {appraise,verify,cycle,status,compact}``."""

from __future__ import annotations

import argparse
import json
import sys

from . import appraise_cli


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="railscout", description="RailScout source appraiser and refinement loop (contract v1)")
    sub = parser.add_subparsers(dest="command", required=True)
    appraise_cli.add_commands(sub)
    p = sub.add_parser("cycle", help="ingest + ack, refine pending ideas, read return acks")
    p.add_argument("--outbox", required=True, help="UAT railscout-outbox directory")
    p.add_argument("--state", required=True, help="RailScout state directory")
    p.add_argument("--research", help="directory of Kernel research-line JSON reports")
    p.add_argument("--return-acks", help="UAT railscout-return-acks directory")
    p = sub.add_parser("status", help="summarise the state directory")
    p.add_argument("--state", required=True)
    p = sub.add_parser("compact", help="purge message bodies past retention")
    p.add_argument("--state", required=True)
    p.add_argument("--now", required=True, help="ISO-8601 UTC timestamp, e.g. 2026-12-15T00:00:00Z")
    args = parser.parse_args(argv)
    if args.command in appraise_cli.COMMANDS:
        return appraise_cli.run(args)
    # Imported here: the loop needs the pinned Kernel boundary package, the appraiser needs nothing.
    from .loop import compact, cycle, status
    if args.command == "cycle":
        result = cycle(args.outbox, args.state, research_dir=args.research, return_ack_dir=args.return_acks)
    elif args.command == "status":
        result = status(args.state)
    else:
        result = compact(args.state, args.now)
    json.dump(result, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
