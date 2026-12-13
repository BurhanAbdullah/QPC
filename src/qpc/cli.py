from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from qpc import __version__
from qpc.backends import get_backend
from qpc.circuit import Circuit
from qpc.resources import estimate_statevector, hardware_dict
from qpc.simulation.statevector import state_probabilities


def _load_circuit(path: Path) -> Circuit:
    try:
        payload: Any = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"Cannot read circuit file {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Circuit file must contain a JSON object")
    return Circuit.from_dict(payload)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qpc",
        description="Run resource-aware quantum-circuit simulations on your computer.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Show detected host hardware and operating system")

    estimate = sub.add_parser("estimate", help="Estimate state-vector memory requirements")
    estimate.add_argument("--qubits", type=int, required=True)

    example = sub.add_parser("example", help="Write a built-in example circuit")
    example.add_argument("name", choices=["bell"])
    example.add_argument("--output", type=Path, help="Write the example to this path")

    validate = sub.add_parser("validate", help="Validate a circuit JSON file")
    validate.add_argument("circuit", type=Path)

    run = sub.add_parser("run", help="Execute a circuit using a classical simulation backend")
    run.add_argument("circuit", type=Path)
    run.add_argument("--backend", default="cpu-statevector")
    run.add_argument("--shots", type=int, default=1000)
    run.add_argument("--seed", type=int, default=None)
    run.add_argument("--max-memory-mib", type=int, default=1024)
    run.add_argument("--output", type=Path, help="Write the JSON result to this path")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            result = hardware_dict()
        elif args.command == "estimate":
            result = estimate_statevector(args.qubits)
        elif args.command == "example":
            example_circuit = Circuit(2).h(0).cx(0, 1)
            result = example_circuit.to_dict()
        elif args.command == "validate":
            circuit = _load_circuit(args.circuit)
            result = {
                "valid": True,
                "n_qubits": circuit.n_qubits,
                "gate_count": len(circuit.operations),
                "circuit_sha256": circuit.fingerprint(),
            }
        elif args.command == "run":
            if args.max_memory_mib < 1:
                raise ValueError("--max-memory-mib must be a positive integer")
            circuit = _load_circuit(args.circuit)
            backend = get_backend(args.backend)
            execution = backend.run(
                circuit,
                shots=args.shots,
                seed=args.seed,
                max_memory_bytes=args.max_memory_mib * 1024 * 1024,
            )
            if execution.statevector is None:
                raise ValueError("Selected backend did not return a state vector")
            probabilities = state_probabilities(execution.statevector)
            result = {
                "metadata": execution.metadata,
                "counts": execution.counts,
                "probabilities": {
                    format(index, f"0{circuit.n_qubits}b"): float(probability)
                    for index, probability in enumerate(probabilities)
                    if probability > 0
                },
            }
        else:
            parser.error("Unknown command")
            return 2
    except (OSError, ValueError, MemoryError) as exc:
        parser.error(str(exc))

    rendered = json.dumps(result, indent=2, sort_keys=True)
    if getattr(args, "output", None):
        try:
            args.output.write_text(rendered + "\n", encoding="utf-8")
        except OSError as exc:
            parser.error(f"Cannot write result file {args.output}: {exc}")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
