import pathlib, sys as _s; _s.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import asyncio, sys
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
import pytest_socket
pytest_socket.disable_socket = lambda *a, **k: None
pytest_socket.socket_allow_hosts = lambda *a, **k: None
for _m in [m for m in list(_s.modules) if m == "custom_components" or m.startswith("custom_components.")]:
    del _s.modules[_m]
import custom_components  # noqa: E402,F401 - unser Paket statt des Test-Platzhalters


# Test-Umgebung ohne Frontend-Paket: leeres Stand-in, damit frontend/panel_custom laden
import sys as _sys, tempfile as _tmp, types as _types, pathlib as _pl
if "hass_frontend" not in _sys.modules:
    _fe = _types.ModuleType("hass_frontend")
    _dir = _pl.Path(_tmp.mkdtemp())
    (_dir / "static").mkdir()
    _fe.where = lambda: _dir
    _sys.modules["hass_frontend"] = _fe

# Windows: aiodns läuft nicht im Proactor-Loop der HA-Tests → einfachen Resolver nehmen
import aiohttp.resolver as _res, aiohttp.connector as _con
_res.AsyncResolver = _res.ThreadedResolver
_res.DefaultResolver = _con.DefaultResolver = _res.ThreadedResolver
