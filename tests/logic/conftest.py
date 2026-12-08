"""
Make the pure logic tests runnable on their own.

The logic layer is meant to be free of Home Assistant (rule 1 of
``docs/WORKINGPLAN.md`` §5) -- that is why it is the package ``mypy --strict``
checks. But importing ``custom_components.lerntausch.logic`` runs the package's
``__init__.py``, and that one imports the Home Assistant core for the
``CONFIG_SCHEMA``. So the logic tests needed the whole ``tests/ha`` run to have
the shim installed, and ``pytest tests/logic`` alone failed to collect.

This conftest installs the same shim the ``tests/ha`` suite uses, so the logic
tests stand on their own -- and the shim's fidelity is the shared thing that
keeps both suites honest.

The shim is loaded **by path** and not by the module name ``conftest``: pytest
imports every ``conftest.py`` under the module name ``conftest`` (there is no
``__init__.py`` next to them), so a plain ``from conftest import ...`` inside
one of them finds *itself* -- a half-initialised module -- and the import
fails with a circular-import error. Loading the file under a name of its own
avoids that, and the installation itself is idempotent, so the whole run
(``tests/ha`` first, then ``tests/logic``) installs the shim exactly once.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ha"))

_HA_CONFTEST = Path(__file__).resolve().parents[1] / "ha" / "conftest.py"
_SPEC = importlib.util.spec_from_file_location("lerntausch_ha_shim", _HA_CONFTEST)
if _SPEC is None or _SPEC.loader is None:  # pragma: no cover - the file is there
    msg = f"cannot load the Home Assistant shim from {_HA_CONFTEST}"
    raise RuntimeError(msg)
_SHIM = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_SHIM)

_SHIM._install_homeassistant_shim()  # noqa: SLF001 - the shim's own hook
