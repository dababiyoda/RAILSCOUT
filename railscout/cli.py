"""``python -m railscout {appraise,verify,cycle,status,compact}``."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile


def _write_new(path: Path, data: dict) -> None:
    from .appraise import AppraisalError

    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise AppraisalError(f"refusing to overwrite receipt: {path}")
    payload = (json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".railscout-", delete=False) as fh:
        temporary = Path(fh.name)
        try:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.link(temporary, path)  # exclusive: concurrent runs cannot replace a receipt
        descriptor = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except FileExistsError as exc:
        raise AppraisalError(f"refusing to overwrite receipt: {path}") from exc
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="railscout",
        description="RailScout source appraisal and refinement loop (contract v1)",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("appraise", "verify"):
        command = sub.add_parser(name, help="source-bound, read-only opportunity appraisal")
        command.add_argument("input", type=Path)
        command.add_argument("--source-root", required=True, type=Path)
        if name == "appraise":
            command.add_argument("--output", required=True, type=Path)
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

    if args.command in ("appraise", "verify"):
        from .appraise import AppraisalError, appraise, verify

        try:
            if args.input.stat().st_size > 1024 * 1024:
                raise AppraisalError("input exceeds 1 MiB")
            data = json.loads(args.input.read_text(encoding="utf-8"))
            if args.command == "appraise":
                result = appraise(data, args.source_root)
                _write_new(args.output, result)
                print(json.dumps({
                    "status": result["appraisal"]["status"],
                    "next_action": result["appraisal"]["next_action"],
                    "receipt": str(args.output),
                    "sha256": result["receipt_sha256"],
                }))
            else:
                print(json.dumps(verify(data, args.source_root)))
            return 0
        except (AppraisalError, OSError, ValueError) as exc:
            print(f"RailScout refused: {exc}", file=sys.stderr)
            return 2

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
