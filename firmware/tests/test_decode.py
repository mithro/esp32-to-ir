"""Remotes in, MQTT messages out, through the real driver and its real interrupt handler.

SPDX-License-Identifier: Apache-2.0
"""
import json
import re

import pytest

NEC_BIT = {"0": (560, 560), "1": (560, 1690)}


def nec(address, command):
    """An NEC frame from the protocol's description, not from the library that decodes it."""
    data = [address, address ^ 0xFF, command, command ^ 0xFF]
    bits = "".join(f"{b:08b}"[::-1] for b in data)           # least significant bit first
    t = [9000, 4500]
    for b in bits:
        t += NEC_BIT[b]
    return t + [560]


def raw(timings):
    return "raw " + " ".join(map(str, timings))


def held(frame, repeats, period=108000):
    """A button held down: the frame, then NEC's short repeat code every 108 ms."""
    t = [*frame, period - sum(frame)]
    for _ in range(repeats):
        t += [9000, 2250, 560, period - 11810]
    return t[:-1]


def test_nec_from_the_specification(node):
    got = node.run(raw(nec(0x04, 0x08)))
    assert len(got) == 1
    assert got[0]["Protocol"] == "NEC" and got[0]["Bits"] == 32 and got[0]["Repeat"] == 0
    assert got[0]["Data"] == "0x20DF10EF" and got[0]["DataLSB"] == "0x4FB08F7"


def test_the_pull_up_is_on(node):
    node.run()
    assert "pullup 1" in node.stderr


@pytest.mark.parametrize("stretch", [-20, 0, 60, 120])
def test_a_receiver_that_stretches_marks(node, stretch):
    """The 1838's output pulse is not exactly as long as the burst it hears."""
    got = node.run(f"set stretch_us {max(stretch, 0)}", "set jitter_us 25",
                   raw([x + stretch * (1 if i % 2 == 0 else -1) if stretch < 0 else x for i, x in enumerate(nec(0x04, 0x08))]))
    assert [g.get("Data") for g in got] == ["0x20DF10EF"]


@pytest.mark.parametrize("protocol,bits,data,repeats", [
    ("NEC", 32, "20DF10EF", 0), ("SAMSUNG", 32, "E0E040BF", 0), ("SONY", 12, "A90", 2), ("RC5", 12, "175", 0), ("RC6", 20, "1000C", 0),
    ("PANASONIC", 48, "40040100BCBD", 0), ("JVC", 16, "C2B8", 0), ("LG", 28, "8800347", 0), ("SHARP", 15, "4252", 0), ("DENON", 15, "2278", 0),
])
def test_common_remotes(node, protocol, bits, data, repeats):
    got = node.run("set stretch_us 40", "set jitter_us 15", f"send {protocol} {bits} {data} {repeats}")
    assert [(g["Protocol"], g["Bits"], g["Data"]) for g in got][:1] == [(protocol, bits, "0x" + data)]


def test_a_held_button(node):
    got = node.run(raw(held(nec(0x04, 0x08), 10)))
    assert got[0]["Data"] == "0x20DF10EF"
    assert all(g["Protocol"] == "NEC" and g["Repeat"] == 1 for g in got[1:])
    assert len(got) == 10                                    # the first repeat comes too soon to be told from the frame


@pytest.mark.parametrize("publish_ms", [0, 20, 60, 90])
def test_a_slow_network_does_not_spoil_the_next_code(node, publish_ms):
    """Long frames sent again quickly, while each message takes a while to go out."""
    frames = []
    for i in range(6):
        frames += [*nec(0x04, 0x08 + i), 70000]
    got = node.run(f"set publish_ms {publish_ms}", raw(frames[:-1]))
    assert [g["Protocol"] for g in got] == ["NEC"] * 6
    assert len({g["Data"] for g in got}) == 6


def test_a_mitsubishi_electric_air_conditioner_as_recorded(node, captures):
    timings, _ = captures["TestDecodeMitsubishiAC.DecodeRealExample"]
    got = node.run(raw(timings))
    assert len(got) == 1
    assert got[0]["Protocol"] == "MITSUBISHI_AC" and got[0]["Bits"] == 144
    assert got[0]["Data"] == "0x23CB26010000180A3679000000000000" + "00E6"
    ac = got[0]["IRHVAC"]
    assert (ac["Vendor"], ac["Power"], ac["Temp"]) == ("MITSUBISHI_AC", "Off", 26) or (ac["Vendor"], ac["Temp"]) == ("MITSUBISHI_AC", 26)


@pytest.mark.parametrize("mode,temp,fan", [("Cool", 24, "Auto"), ("Heat", 21, "Low"), ("Dry", 26, "High")])
def test_a_mitsubishi_electric_air_conditioner_setting(node, mode, temp, fan):
    got = node.run("set stretch_us 40", 'ac {"Vendor":"MITSUBISHI_AC","Power":"On","Mode":"%s","Temp":%d,"FanSpeed":"%s"}' % (mode, temp, fan))
    assert len(got) == 1
    ac = got[0]["IRHVAC"]
    assert (ac["Vendor"], ac["Power"], ac["Mode"], ac["Temp"]) == ("MITSUBISHI_AC", "On", mode, temp)


def test_an_unknown_remote_still_gives_the_same_code_each_time(node):
    odd = [3000, 1500] + [500, 700, 500, 1900, 500, 700, 500, 700, 500, 1900] * 4 + [500]
    got = node.run("set jitter_us 20", raw(odd), "wait_ms 200", raw(odd))
    assert [g["Protocol"] for g in got] == ["UNKNOWN", "UNKNOWN"]
    assert got[0]["Hash"] == got[1]["Hash"]


def with_carrier(timings, on=9, off=17):
    """What a receiver puts out that leaves the 38 kHz in: a train of short pulses for each mark."""
    t = []
    for i, x in enumerate(timings):
        if i % 2 == 0:
            t += [on, off] * (x // (on + off))
        else:
            t[-1] += x
    return t[:-1]


def test_a_receiver_that_leaves_the_carrier_in(node):
    """It can't be decoded. docs/wiring.md tells such a receiver by what is checked here."""
    a, b = (node.run("set raw 1", raw(with_carrier(nec(0x04, command)))) for command in (0x08, 0x09))
    assert {g["Protocol"] for g in a + b} == {"UNKNOWN"}
    assert all(g["Bits"] > 400 for g in a + b)
    assert [g["Hash"] for g in a] == [g["Hash"] for g in b]       # two buttons, one code
    assert a[0]["RawData"].startswith("+10-15")


@pytest.mark.parametrize("code", [
    {"Protocol": "NEC", "Bits": 32, "Data": "0x20DF10EF", "DataLSB": "0x4FB08F7", "Repeat": 0},
    {"Protocol": "SAMSUNG", "Bits": 32, "Data": "0xE0E040BF", "DataLSB": "0x70702FD", "Repeat": 0},
    {"Protocol": "PANASONIC", "Bits": 48, "Data": "0x40040100BCBD", "DataLSB": "0x22080003DBD", "Repeat": 0},
])
def test_irsend_sends_what_was_reported(node, code):
    """What IrReceived shows can go back to IRsend as it is, and comes out the same."""
    got = node.run("irsend " + json.dumps(code), "wait_ms 100", raw(nec(0x04, 0x08)))
    assert got[0] == code
    assert got[1]["Data"] == "0x20DF10EF"                     # and the receiver goes on listening


def test_raw_timings_when_asked_for(node):
    got = node.run("set raw 1", raw(nec(0x04, 0x08)))
    assert got[0]["RawData"].startswith("+9000-4500+560")
    assert got[0]["RawDataInfo"] == [67, 67, 0]


def test_short_blips_are_ignored(node):
    assert node.run(raw([100]), "wait_ms 100", raw([60, 200, 60])) == []


def test_recorded_remotes(node, captures):
    """Every remote recorded in the library's tests that names what it should decode as."""
    seen = tried = 0
    wrong = []
    for name, (timings, body) in captures.items():
        want = re.search(r"ASSERT_EQ\((?:decode_type_t::)?([A-Z][A-Z0-9_]+), *irsend\.capture\.decode_type\)", body) or \
            re.search(r"EXPECT_EQ\((?:decode_type_t::)?([A-Z][A-Z0-9_]+), *irsend\.capture\.decode_type\)", body)
        if not want or want.group(1) == "UNKNOWN" or len(timings) > 1020:
            continue
        tried += 1
        got = node.run(raw(timings))
        if want.group(1) in [g["Protocol"] for g in got]:
            seen += 1
        else:
            wrong.append((name, want.group(1), [g["Protocol"] for g in got]))
    print(f"{seen} of {tried} recorded remotes decoded", *wrong, sep="\n")
    # Two poor recordings, whose own tests set a wider tolerance than the firmware's 25 %, and an
    # NEC remote a little off the standard, which comes out as NEC_LIKE
    known = {"TestDecodeMirage.RealExampleWithDodgyHardwareCapture", "TestDecodeSamsungAC.Issue1227VeryPoorSignal",
             "TestDecodeNEC.AutoReceiveCalibration"}
    assert tried > 130
    assert {name for name, *_ in wrong} <= known
