"""
Tests against a **real** Home Assistant, kept apart from the fake shim.

``tests/ha/conftest.py`` installs a fake ``homeassistant`` package for the rest
of the suite. Running a real-core check in that tree would meet the fake modules
instead of the real ones, so these tests live here, where nothing installs the
shim, and they skip themselves when no ``homeassistant`` distribution is
installed (the normal CI image installs none).

CI runs this directory in a separate job with ``homeassistant==2026.11.0``.
"""
