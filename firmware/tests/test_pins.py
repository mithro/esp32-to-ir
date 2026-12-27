"""The template's numbers against the pin functions of the pinned Tasmota.

SPDX-License-Identifier: Apache-2.0
"""
import json
import pathlib
import re
import subprocess

import pytest

OVERLAY = pathlib.Path(__file__).resolve().parent.parent / "overlay" / "user_config_override.h"


@pytest.fixture(scope="session")
def template():
    text = re.search(r'^#define USER_TEMPLATE (".*")$', OVERLAY.read_text(), re.M).group(1)
    return json.loads(json.loads(text))


@pytest.fixture(scope="session")
def function(tree, tmp_path_factory):
    """Tasmota's number for a pin function, from its own list: the place in it times 32, as AGPIO() has it."""
    names = re.search(r"^enum UserSelectablePins \{[^}]*\};", (tree / "tasmota/include/tasmota_template.h").read_text(), re.M).group(0)
    agpio = re.search(r"^#define AGPIO\(x\).*$", (tree / "tasmota/include/tasmota_globals.h").read_text(), re.M).group(0)
    d = tmp_path_factory.mktemp("pins")
    (d / "t.cpp").write_text(f'#include <cstdio>\n{agpio}\n{names}\nint main() {{ printf("%d %d", AGPIO(GPIO_IRSEND), AGPIO(GPIO_IRRECV)); }}\n')
    subprocess.run(["g++", "-DESP32", str(d / "t.cpp"), "-o", str(d / "t")], check=True)
    out = subprocess.run([str(d / "t")], check=True, capture_output=True, text=True).stdout
    return dict(zip(("IRsend", "IRrecv"), map(int, out.split())))


def test_the_sender_is_on_gpio3_and_the_receiver_on_gpio4(template, function):
    assert template["GPIO"][3] == function["IRsend"]
    assert template["GPIO"][4] == function["IRrecv"]


def test_the_other_pins_are_free_or_not_there(template):
    assert len(template["GPIO"]) == 22                        # GPIO0 to GPIO21
    others = template["GPIO"][:3] + template["GPIO"][5:]
    assert set(others) == {0, 1}                              # 1 is "User" in a template


@pytest.mark.parametrize("page,gpio,channel", [
    ("README.md", 3, 1), ("firmware/README.md", 3, 1), ("docs/wiring.md", 1, 2),
])
def test_the_documented_commands_set_a_sender(function, page, gpio, channel):
    """They are for boards that keep an older template, and for a second sender."""
    numbers = re.findall(rf"\bGPIO{gpio} (\d{{4}})\b", (OVERLAY.parent.parent.parent / page).read_text())
    assert numbers and set(map(int, numbers)) == {function["IRsend"] + channel - 1}
