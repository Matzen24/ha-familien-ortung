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
