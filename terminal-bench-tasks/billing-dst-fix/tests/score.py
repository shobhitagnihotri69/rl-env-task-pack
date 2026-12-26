"""Reward from pytest's JUnit report: 0 if any test_gate_* failed, else the passed share of the other tests."""
import sys
import xml.etree.ElementTree as ET

try:
    gate_ok, targets, passed = True, 0, 0
    for case in ET.parse(sys.argv[1]).getroot().iter("testcase"):
        ok = not any(ch.tag in ("failure", "error", "skipped") for ch in case)
        if case.get("name", "").startswith("test_gate_"):
            gate_ok = gate_ok and ok
        else:
            targets += 1
            passed += ok
    print(f"{passed / targets:.4f}" if gate_ok and targets else "0")
except Exception:
    print("0")
