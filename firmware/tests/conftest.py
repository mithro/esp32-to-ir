"""Build Tasmota's infrared driver and library, patched as in the firmware, for the PC.

SPDX-License-Identifier: Apache-2.0
"""
import concurrent.futures
import importlib.util
import json
import os
import pathlib
import re
import subprocess

import pytest

HERE = pathlib.Path(__file__).resolve().parent
TREE = HERE.parent / "build" / "Tasmota"
LIB = TREE / "lib/lib_basic/IRremoteESP8266/IRremoteESP8266"
JSON = TREE / "lib/default/jsmn-shadinger-1.0/src"
PRINTF = TREE / "lib/default/Ext-printf/src"
DRIVER = "tasmota/tasmota_xdrv_driver/xdrv_05_irremote_full.ino"


@pytest.fixture(scope="session")
def tree():
    """The pinned Tasmota with this repository's patches in it, as build.py makes it."""
    spec = importlib.util.spec_from_file_location("build", HERE.parent / "build.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    build.checkout()
    return TREE


def compile_node(tree, out, driver, overlay):
    """Compile the driver text given, with the overlay's infrared settings, into a program."""
    out.mkdir(parents=True, exist_ok=True)
    names = re.findall(r"^\s*#define (?:D_JSON|D_CMND)_\w+ +\".*$", (tree / "tasmota/include/i18n.h").read_text(), re.M)
    (out / "i18n_ir.h").write_text("\n".join(names) + "\n")
    (out / "overlay_ir.h").write_text("\n".join(overlay) + "\n")
    (out / "xdrv_05_irremote_full.ino").write_text(driver)
    flags = ["-std=gnu++17", "-O1", "-g", "-w", "-fpermissive", "-DESP32", "-DDECODE_PRONTO=false", "-DSEND_PRONTO=false",
             "-fsanitize=address,undefined", "-fno-sanitize=alignment,shift", "-fno-sanitize-recover=all", "-include", "Arduino.h",
             *(f"-I{d}" for d in (out, HERE / "shim", LIB / "src", JSON, PRINTF))]
    lib = out.parent / "lib"
    lib.mkdir(exist_ok=True)
    jobs = [(src, lib / (src.stem + ".o")) for src in [*sorted((LIB / "src").glob("*.cpp")), JSON / "JsonGenerator.cpp", JSON / "JsonParser.cpp", JSON / "jsmn.cpp"]]
    jobs.append((HERE / "host_node.cpp", out / "host_node.o"))

    def cc(job):
        src, obj = job
        if not obj.exists():
            subprocess.run(["g++", *flags, "-c", str(src), "-o", str(obj)], check=True)

    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        list(pool.map(cc, jobs))
    subprocess.run(["g++", "-fsanitize=address,undefined", *(str(o) for _, o in jobs), "-o", str(out / "node")], check=True)
    return out / "node"


def overlay_settings():
    text = (HERE.parent / "overlay/user_config_override.h").read_text()
    return re.findall(r"^#define IR_\w+.*$", text, re.M)


class Node:
    def __init__(self, binary):
        self.binary = binary

    def run(self, *lines):
        """Give it a script, get back what it would publish."""
        p = subprocess.run([str(self.binary)], input="\n".join([*lines, "wait_ms 300"]) + "\n", capture_output=True, text=True, timeout=60)
        assert p.returncode == 0, p.stderr
        self.stderr = p.stderr
        return [json.loads(line)["IrReceived"] for line in p.stdout.splitlines()]


@pytest.fixture(scope="session")
def node(tree, tmp_path_factory):
    d = tmp_path_factory.mktemp("node")
    return Node(compile_node(tree, d / "patched", (tree / DRIVER).read_text(), overlay_settings()))


@pytest.fixture(scope="session")
def captures(tree):
    """Real remotes, recorded by IRremoteESP8266's users: its own test files, by test name."""
    found = {}
    for f in sorted((LIB / "test").glob("ir_*_test.cpp")):
        for name, body in re.findall(r"^TEST\((\w+, *\w+)\) \{(.*?)^\}", f.read_text(), re.M | re.S):
            m = re.search(r"^ *(?:const )?uint16_t rawData\w*\[\d*\] = \{([^}]*)\}", body, re.M)
            if m:
                numbers = re.sub(r"//.*", "", m.group(1))
                found[re.sub(r", *", ".", name)] = ([int(x) for x in re.findall(r"\d+", numbers)], body)
    return found
