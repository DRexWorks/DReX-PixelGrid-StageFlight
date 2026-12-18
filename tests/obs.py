# SPDX-License-Identifier: MPL-2.0
"""Register the built module in an isolated libobs process, without changing scenes."""
import ctypes as c
import os
import socket
import time
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
folder = Path(os.environ.get("SF_BUILD_DIR", root / "build")).resolve() / "bin"
runtime = Path(sys.argv[1]).resolve()
os.chdir(runtime)
with os.add_dll_directory(str(runtime)), os.add_dll_directory(str(folder)):
    lib = c.CDLL(str(runtime / "obs.dll"))
    lib.obs_startup.restype = c.c_bool
    lib.obs_init_module.argtypes = [c.c_void_p]
    lib.obs_init_module.restype = c.c_bool
    lib.obs_source_get_display_name.restype = c.c_char_p
    assert lib.obs_startup(b"en-US", None, None)
    try:
        module = c.c_void_p()
        path = str(folder / "drex-stageflight.dll").encode()
        result = lib.obs_open_module(c.byref(module), path, str(folder).encode())
        assert result == 0, result
        assert lib.obs_init_module(module)
        assert lib.obs_source_get_display_name(b"drex_stageflight_34") == b"DReX StageFlight 3.4"
        print("PASS libobs module load and source registration")
        lib.obs_data_create.restype = c.c_void_p
        lib.obs_source_create_private.restype = c.c_void_p
        settings = c.c_void_p(lib.obs_data_create())
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.bind(("127.0.0.1", 0))
            endpoint = probe.getsockname()
        lib.obs_data_set_int(settings, b"port", c.c_longlong(endpoint[1]))
        source = c.c_void_p(lib.obs_source_create_private(b"drex_stageflight_34", b"Test", settings))
        lib.obs_data_release(settings)
        assert source
        try:
            time.sleep(0.3)
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
                try:
                    sender.bind(endpoint)
                except OSError as exc:
                    assert exc.winerror == 10048
                else:
                    raise AssertionError("Source did not bind")
                sys.path.insert(0, str(root / "blender/stageflight"))
                from mapping import packets
                for packet in packets([], b"\xff", 255, 0, 1):
                    sender.sendto(packet, endpoint)
                time.sleep(0.2)
        finally:
            lib.obs_source_release(source)
        print("PASS private OBS source and loopback port binding")
    finally:
        lib.obs_shutdown()
