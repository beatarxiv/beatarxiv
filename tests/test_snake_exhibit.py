"""Replay the published construction behind the one-more-step exhibit."""

import hashlib
import json
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXHIBIT = ROOT / "docs" / "exhibits" / "snake-in-the-box-n9.html"
VERIFIER = ROOT / "papers" / "snake-in-the-box-n9" / "verify.py"
BASELINE = ROOT / "papers" / "snake-in-the-box-n9" / "data" / "orland_appendix_e_length191.json"


class WitnessParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_witness = False
        self.fragments = []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.in_witness = dict(attrs).get("id") == "paper-witness"

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_witness = False

    def handle_data(self, data):
        if self.in_witness:
            self.fragments.append(data)


def test_appendix_e_witness_and_all_nine_obstructions(tmp_path):
    parser = WitnessParser()
    parser.feed(EXHIBIT.read_text(encoding="utf-8"))
    witness = json.loads("".join(parser.fragments))

    # Appendix E of arXiv:2607.15270v3 prints this particular 191-step snake. The benchmark
    # pins the same snake as its baseline witness, so the exhibit must embed exactly that file.
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    assert {"n": witness["n"], "transitions": witness["transitions"]} == {
        "n": baseline["n"], "transitions": baseline["transitions"],
    }
    text = " ".join(map(str, witness["transitions"])) + "\n"
    assert hashlib.sha256(text.encode("ascii")).hexdigest() == (
        "30ea4fd67369202e920b6b2c9f531ffcc189b145e86560e073668e08f7ba050a"
    )
    candidate = tmp_path / "candidate.json"
    def run(transitions):
        candidate.write_text(json.dumps({**witness, "transitions": transitions}), encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-I", "-O", str(VERIFIER), str(candidate)],
            capture_output=True, text=True, timeout=10,
        )

    original = run(witness["transitions"])
    assert original.returncode == 0
    assert json.loads(original.stdout)["metric_value"] == 191
    for bit in range(witness["n"]):
        result = run([*witness["transitions"], bit])
        assert result.returncode != 0
        assert ("visited twice" if bit == witness["transitions"][-1] else "chord") in result.stderr
