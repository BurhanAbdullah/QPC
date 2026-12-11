from __future__ import annotations

import argparse
import json

from qpc.resources import estimate_statevector, hardware_dict


def main() -> None:
    parser = argparse.ArgumentParser(prog="qpc")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    estimate = sub.add_parser("estimate")
    estimate.add_argument("--qubits", type=int, required=True)
    args = parser.parse_args()
    if args.command == "doctor":
        print(json.dumps(hardware_dict(), indent=2))
    elif args.command == "estimate":
        print(json.dumps(estimate_statevector(args.qubits), indent=2))
