"""RailScout: UNIIMENTE's research, evidence and idea-refinement organ.

Two runtimes share this package:

- the bounded source appraiser (``appraise``, ``verify``), standard library only;
- the receiving side of the UAT <-> RailScout refinement loop (wire contract v1), which needs the pinned
  ``uniimente-kernel-boundaries`` package and is therefore imported on first use.

RailScout informs; it never decides, commands or grants authority. Every loop
message it emits carries ``execution_authority: false``.
"""

from importlib import import_module

from .appraise import AppraisalError, appraise, verify

_LOOP = {"ingest": "inbox", "refine": "refinery", "refine_pending": "refinery", "cycle": "loop", "status": "loop",
         "compact": "loop", "read_return_acks": "returns", "write_return": "returns", "REFINERY_VERSION": "wire"}

__all__ = ["AppraisalError", "appraise", "verify", *_LOOP]
__version__ = "0.1.0"


def __getattr__(name):
    if name in _LOOP:
        return getattr(import_module(f".{_LOOP[name]}", __name__), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
