"""RailScout: UNIIMENTE's research, invention and idea-refinement organ.

Receiving side of the UAT <-> RailScout refinement loop (wire contract v1).
RailScout informs; it never decides, commands or grants authority. Every
message it emits carries ``execution_authority: false``.
"""

from .inbox import ingest
from .loop import compact, cycle, status
from .refinery import refine, refine_pending
from .returns import read_return_acks, write_return
from .wire import REFINERY_VERSION

__all__ = ["ingest", "refine", "refine_pending", "cycle", "status", "compact",
           "read_return_acks", "write_return", "REFINERY_VERSION"]
__version__ = "0.1.0"
