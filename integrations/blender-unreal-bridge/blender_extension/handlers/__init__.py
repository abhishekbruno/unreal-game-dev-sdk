"""Handler modules.

Importing this package registers every bridge action via the @action decorator
in each module. Order matters only for readability.
"""

from . import common  # noqa: F401  (imported first so helpers exist)
from . import health  # noqa: F401
from . import scene  # noqa: F401
from . import objects  # noqa: F401
from . import transforms  # noqa: F401
from . import meshes  # noqa: F401
from . import modifiers  # noqa: F401
from . import materials  # noqa: F401
from . import images  # noqa: F401
from . import uvs  # noqa: F401
from . import cameras  # noqa: F401
from . import lights  # noqa: F401
from . import render  # noqa: F401
from . import files  # noqa: F401
from . import exporting  # noqa: F401
from . import assets  # noqa: F401
from . import advanced  # noqa: F401

MODULES = (
    health, scene, objects, transforms, meshes, modifiers, materials, images,
    uvs, cameras, lights, render, files, exporting, assets, advanced,
)
