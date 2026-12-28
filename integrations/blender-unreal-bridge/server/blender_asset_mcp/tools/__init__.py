"""Tool modules.

Importing this package registers every MCP tool on the shared server instance.
"""

from . import health  # noqa: F401
from . import scene  # noqa: F401
from . import objects  # noqa: F401
from . import transforms  # noqa: F401
from . import meshes  # noqa: F401
from . import modifiers  # noqa: F401
from . import materials  # noqa: F401
from . import textures  # noqa: F401
from . import uv  # noqa: F401
from . import camera  # noqa: F401
from . import lighting  # noqa: F401
from . import render  # noqa: F401
from . import files  # noqa: F401
from . import export  # noqa: F401
from . import validation  # noqa: F401
from . import advanced  # noqa: F401
from . import pipeline  # noqa: F401
