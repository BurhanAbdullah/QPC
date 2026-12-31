"""Command-line interface.

Exit codes: 0 success, 1 runtime failure, 2 invalid input or usage.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import platform
import secrets
import sys
import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from qpc import __version__
from qpc.circuit import MAX_QUBITS, bell_circuit, ghz_circuit, load_circuit
from qpc.resources import estimate_statevector, hardware_dict
from qpc.simulation.statevector import (
    DEFAULT_MEMORY_BUDGET_BYTES,
    DEFAULT_OVERHEAD_FACTOR,
    MAX_SHOTS,
    sample_counts,
    simulate,
    statevector_bytes,
    top_probabilities,
)

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_USAGE = 2
MIN_PASSPHRASE_CHARS = 8
PASSPHRASE_ENV = "QPC_PASSPHRASE"


class UsageError(Exception):
    """The user supplied something invalid."""


def _emit(payload: object) -> None:
    print(json.dumps(payload, indent=2))


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qpc",
        description="QPC: a classical CPU simulator for quantum circuits. "
        "It simulates quantum states numerically and does not use quantum hardware.",
    )
    parser.add_argument("--version", action="version", version=f"qpc {__version__}")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    sub.add_parser("doctor", help="show host details and the largest circuit that fits")

    estimate = sub.add_parser("estimate", help="estimate state-vector memory for a qubit count")
    estimate.add_argument("--qubits", type=int, required=True)
    estimate.add_argument("--overhead", type=float, default=DEFAULT_OVERHEAD_FACTOR)

    run = sub.add_parser("run", help="simulate a circuit stored in a JSON file")
    run.add_argument("circuit", type=Path, help="path to a circuit JSON file")
    run.add_argument("--shots", type=int, default=1024, help="measurement samples (0 for none)")
    run.add_argument("--seed", type=int, default=None, help="seed for reproducible sampling")
    run.add_argument("--top", type=int, default=32, help="number of likeliest states to print")
    run.add_argument(
        "--max-memory-mb",
        type=int,
        default=DEFAULT_MEMORY_BUDGET_BYTES >> 20,
        help="refuse circuits whose estimated peak memory is larger (default: %(default)s)",
    )

    example = sub.add_parser("example", help="print an example circuit as JSON")
    example.add_argument("name", choices=["bell", "ghz"])
    example.add_argument("--qubits", type=int, default=3, help="qubits for ghz (default: 3)")

    for name, text in (("encrypt", "encrypt a file"), ("decrypt", "decrypt a file")):
        crypt = sub.add_parser(name, help=f"{text} with a passphrase (AES-256-GCM, Argon2id)")
        crypt.add_argument("input", type=Path)
        crypt.add_argument("output", type=Path)
        crypt.add_argument("--force", action="store_true", help="overwrite the output file")
        crypt.add_argument(
            "--passphrase-file",
            type=Path,
            help=f"read the passphrase from a file (otherwise {PASSPHRASE_ENV} or a prompt)",
        )
    return parser


def _read_passphrase(passphrase_file: Path | None, *, confirm: bool) -> str:
    if passphrase_file is not None:
        try:
            text = passphrase_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise UsageError(f"Cannot read passphrase file: {exc}") from exc
        passphrase = text.splitlines()[0] if text else ""
    elif os.environ.get(PASSPHRASE_ENV):
        passphrase = os.environ[PASSPHRASE_ENV]
    elif sys.stdin.isatty():
        passphrase = getpass.getpass("Passphrase: ")
        if confirm and getpass.getpass("Repeat passphrase: ") != passphrase:
            raise UsageError("Passphrases do not match")
    else:
        raise UsageError(
            f"No passphrase available. Set {PASSPHRASE_ENV}, use --passphrase-file, "
            "or run in a terminal"
        )
    if not passphrase:
        raise UsageError("Passphrase must not be empty")
    if confirm and len(passphrase) < MIN_PASSPHRASE_CHARS:
        raise UsageError(f"Use a passphrase of at least {MIN_PASSPHRASE_CHARS} characters")
    return passphrase


def _cmd_doctor(_: argparse.Namespace) -> int:
    info = hardware_dict()
    info["qpc_version"] = __version__
    info["python_version"] = platform.python_version()
    info["numpy_version"] = np.__version__
    _emit(info)
    return EXIT_OK


def _cmd_estimate(args: argparse.Namespace) -> int:
    if not 1 <= args.qubits <= MAX_QUBITS:
        raise UsageError(f"--qubits must be between 1 and {MAX_QUBITS}")
    if args.overhead < 1:
        raise UsageError("--overhead must be at least 1")
    _emit(estimate_statevector(args.qubits, args.overhead))
    return EXIT_OK


def _cmd_run(args: argparse.Namespace) -> int:
    if not 0 <= args.shots <= MAX_SHOTS:
        raise UsageError(f"--shots must be between 0 and {MAX_SHOTS}")
    if args.seed is not None and args.seed < 0:
        raise UsageError("--seed must not be negative")
    if args.top < 1:
        raise UsageError("--top must be at least 1")
    if args.max_memory_mb < 1:
        raise UsageError("--max-memory-mb must be at least 1")
    try:
        circuit = load_circuit(args.circuit)
    except ValueError as exc:
        raise UsageError(str(exc)) from exc

    seed = args.seed if args.seed is not None else secrets.randbits(63)
    started = time.perf_counter()
    try:
        state = simulate(circuit, max_memory_bytes=args.max_memory_mb << 20)
    except MemoryError as exc:
        print(f"qpc: {exc}", file=sys.stderr)
        return EXIT_FAILURE
    elapsed = time.perf_counter() - started

    result: dict[str, object] = {
        "qpc_version": __version__,
        "backend": "cpu-statevector",
        "execution": "classical simulation of a quantum state",
        "precision": "complex128",
        "n_qubits": circuit.n_qubits,
        "n_operations": len(circuit.operations),
        "estimated_peak_bytes": int(statevector_bytes(circuit.n_qubits) * DEFAULT_OVERHEAD_FACTOR),
        "seed": seed,
        "shots": args.shots,
        "elapsed_seconds": round(elapsed, 6),
        "probabilities": dict(top_probabilities(state, args.top)),
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
    }
    if args.shots:
        result["counts"] = sample_counts(state, args.shots, seed)
    _emit(result)
    return EXIT_OK


def _cmd_example(args: argparse.Namespace) -> int:
    if args.name == "bell":
        circuit = bell_circuit()
    else:
        try:
            circuit = ghz_circuit(args.qubits)
        except ValueError as exc:
            raise UsageError(str(exc)) from exc
    print(circuit.dumps())
    return EXIT_OK


def _cmd_crypt(args: argparse.Namespace) -> int:
    from cryptography.exceptions import InvalidTag

    from qpc.security.crypto import decrypt_file_with_passphrase, encrypt_file_with_passphrase

    encrypting = args.command == "encrypt"
    passphrase = _read_passphrase(args.passphrase_file, confirm=encrypting)
    try:
        if encrypting:
            encrypt_file_with_passphrase(args.input, args.output, passphrase, overwrite=args.force)
        else:
            decrypt_file_with_passphrase(args.input, args.output, passphrase, overwrite=args.force)
    except InvalidTag:
        print("qpc: decryption failed. Wrong passphrase or the file was modified", file=sys.stderr)
        return EXIT_FAILURE
    except FileExistsError as exc:
        print(f"qpc: {exc}. Use --force to overwrite", file=sys.stderr)
        return EXIT_FAILURE
    except (ValueError, OSError) as exc:
        raise UsageError(str(exc)) from exc
    print(f"{'Encrypted' if encrypting else 'Decrypted'}: {args.output}")
    return EXIT_OK


_HANDLERS = {
    "doctor": _cmd_doctor,
    "estimate": _cmd_estimate,
    "run": _cmd_run,
    "example": _cmd_example,
    "encrypt": _cmd_crypt,
    "decrypt": _cmd_crypt,
}


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return _HANDLERS[args.command](args)
    except UsageError as exc:
        print(f"qpc: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except KeyboardInterrupt:
        print("qpc: interrupted", file=sys.stderr)
        return 130
