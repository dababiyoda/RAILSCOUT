"""RailScout: UNIIMENTE's research, evidence, invention and idea-refinement organ.

Bounded, source-bound research appraisal (``appraise``, ``verify``,
``AppraisalError``) is stdlib-only and eagerly exported.

Receiving side of the UAT <-> RailScout refinement loop (wire contract v1) is
lazily exported via PEP 562 ``__getattr__`` so stdlib-only appraisal never
requires ``adapters`` (``uniimente-kernel-boundaries``). RailScout informs; it
never decides, commands or grants authority. Every refinement-loop message it
emits carries ``execution_authority: false``.
"""

from importlib import import_module

from .appraise import AppraisalError, appraise, verify

_LAZY_EXPORTS = {
    "ingest": (".inbox", "ingest"),
    "refine": (".refinery", "refine"),
    "refine_pending": (".refinery", "refine_pending"),
    "cycle": (".loop", "cycle"),
    "status": (".loop", "status"),
    "compact": (".loop", "compact"),
    "read_return_acks": (".returns", "read_return_acks"),
    "write_return": (".returns", "write_return"),
    "REFINERY_VERSION": (".wire", "REFINERY_VERSION"),
}

__all__ = [
    "AppraisalError",
    "appraise",
    "verify",
    "ingest",
    "refine",
    "refine_pending",
    "cycle",
    "status",
    "compact",
    "read_return_acks",
    "write_return",
    "REFINERY_VERSION",
]
__version__ = "0.1.0"


def __getattr__(name: str):
    if name in _LAZY_EXPORTS:
        module_name, attr_name = _LAZY_EXPORTS[name]
        value = getattr(import_module(module_name, __name__), attr_name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
