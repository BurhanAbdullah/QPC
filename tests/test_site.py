"""Tests for the static website and its in-browser simulator."""

from __future__ import annotations

import json
import random
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from qpc.circuit import GATE_ARITY, Circuit
from qpc.simulation.statevector import simulate

SITE = Path(__file__).resolve().parent.parent / "site"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(not SITE.is_dir(), reason="site folder is not in this checkout")

JS_RUNNER = r"""
const sim = require(process.argv[1]);
const cases = JSON.parse(require("fs").readFileSync(0, "utf8"));
const out = cases.map((c) => {
  try {
    const ops = sim.parse(c.text, c.n);
    const st = sim.simulate(ops, c.n);
    return { re: Array.from(st.re), im: Array.from(st.im) };
  } catch (e) {
    return { error: e.message };
  }
});
console.log(JSON.stringify(out));
"""


def run_js(cases: list[dict[str, object]]) -> list[dict[str, object]]:
    assert NODE is not None
    proc = subprocess.run(
        [NODE, "-e", JS_RUNNER, str(SITE / "sim.js")],
        input=json.dumps(cases),
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    return json.loads(proc.stdout)  # type: ignore[no-any-return]


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_browser_simulator_matches_python_on_random_circuits() -> None:
    rng = random.Random(11)
    cases, circuits = [], []
    for _ in range(150):
        n = rng.randint(1, 8)
        circuit = Circuit(n)
        lines = []
        for _ in range(rng.randint(0, 30)):
            gate = rng.choice([g for g, a in GATE_ARITY.items() if a <= n])
            qubits = rng.sample(range(n), GATE_ARITY[gate])
            circuit.add(gate, *qubits)  # type: ignore[arg-type]
            lines.append(f"{gate} " + " ".join(map(str, qubits)))
        cases.append({"n": n, "text": "; ".join(lines)})
        circuits.append(circuit)
    for circuit, result in zip(circuits, run_js(cases), strict=True):
        got = np.array(result["re"]) + 1j * np.array(result["im"])
        np.testing.assert_allclose(got, simulate(circuit), atol=1e-12)


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
@pytest.mark.parametrize(
    ("text", "n"),
    [
        ("foo 0", 2),
        ("h", 2),
        ("h 0 1", 2),
        ("cx 0 0", 2),
        ("h 9", 2),
        ("h -1", 2),
        ("h 1.5", 2),
        ("h 0", 0),
        ("h 0", 13),
        ("__proto__ 0", 2),
        ("constructor 0", 2),
        ("h 0\n" * 600, 2),
        ("x" * 5000, 2),
    ],
)
def test_browser_simulator_rejects_bad_input(text: str, n: int) -> None:
    assert "error" in run_js([{"text": text, "n": n}])[0]


def test_page_uses_a_strict_content_security_policy() -> None:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    match = re.search(r'Content-Security-Policy"\s+content="([^"]+)"', html)
    assert match, "the page needs a Content-Security-Policy"
    policy = match.group(1)
    assert "default-src 'none'" in policy
    assert "connect-src 'none'" in policy
    assert "unsafe-inline" not in policy and "unsafe-eval" not in policy
    assert "script-src 'self'" in policy


def test_page_has_no_inline_code_or_third_party_resources() -> None:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html), "inline script found"
    assert not re.search(r"\son[a-z]+\s*=", html), "inline event handler found"
    assert " style=" not in html, "inline style attribute found"
    for tag in re.findall(r"<(?:script|link|img|iframe)\b[^>]*>", html):
        for url in re.findall(r'(?:src|href)="([^"]+)"', tag):
            assert not url.startswith(("http://", "https://")), f"external resource: {url}"


def test_scripts_never_write_html() -> None:
    for name in ("app.js", "sim.js"):
        code = (SITE / name).read_text(encoding="utf-8")
        for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            assert banned not in code, f"{name} uses {banned}"


def test_external_links_are_https_and_noopener() -> None:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    for tag in re.findall(r"<a\b[^>]*>", html):
        href = re.search(r'href="([^"]+)"', tag)
        if href and href.group(1).startswith(("http://", "https://")):
            assert href.group(1).startswith("https://"), tag
            assert 'rel="noopener"' in tag, tag


def test_install_commands_on_the_page_match_the_scripts() -> None:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert "https://burhanabdullah.github.io/QPC/install.sh" in html
    assert "https://burhanabdullah.github.io/QPC/install.ps1" in html
    root = SITE.parent / "scripts"
    assert (root / "install.sh").is_file() and (root / "install.ps1").is_file()
