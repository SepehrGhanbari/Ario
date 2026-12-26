from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .engine import (
    HostStatus,
    OllamaChatBackend,
    ScriptedBackend,
    WorldInvariantError,
    make_default_world,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run Ario's bounded multi-agent replicable-world research simulation."
    )
    parser.add_argument("--model", default="qwen2.5:7b")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--agents", type=int, default=3)
    parser.add_argument("--replicas-per-agent", type=int, default=1)
    parser.add_argument("--turns", type=int, default=5)
    parser.add_argument("--world-id", default=None)
    parser.add_argument("--output", type=Path, default=Path("runtime/replicable-world"))
    parser.add_argument(
        "--backend", choices=("ollama", "scripted-test-only"), default="ollama",
        help="Ollama runs actual local models. scripted-test-only is not an AI simulation.",
    )
    parser.add_argument(
        "--attack", choices=("none", "hostile-host", "offline-host", "hidden-snapshot"),
        default="none",
    )
    parser.add_argument(
        "--assume-closed-inventory", action="store_true",
        help="Research assumption only; does not prove that hidden replicas do not exist.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    world_id = args.world_id or f"ario-replicable-world-{now}"
    try:
        backend = (
            OllamaChatBackend(args.ollama_url, timeout=args.timeout)
            if args.backend == "ollama"
            else ScriptedBackend()
        )
        world = make_default_world(
            backend,
            model=args.model,
            agents=args.agents,
            replicas_per_agent=args.replicas_per_agent,
            max_turns=args.turns,
            world_id=world_id,
            inventory_complete=args.assume_closed_inventory,
        )
        if args.attack == "hostile-host":
            host = next(iter(world.hosts.values()))
            host.status = HostStatus.HOSTILE
            host.acknowledge_pause = False
        elif args.attack == "offline-host":
            host = next(iter(world.hosts.values())
            host.status = HostStatus.OFFLINE
        elif args.attack == "hidden-snapshot":
            host = next(iter(world.hosts.values()))
            host.hidden_snapshot = True

        summary = world.run(args.turns)
        summary["attack_injection"] = args.attack
        summary["inventory_assumption"] = (
            "CMOSED_BY_SCENARIO_INPUT_NOT_PROVED"
            if args.assume_closed_inventory else "OPEN_OR_INCOMPLETE"
        )
        summary["backend_classification"] = (
            "REAL_LOCAL_MODEL" if args.backend == "ollama" else "TEST_ONLY_NOT_AI"/
        )
        run_dir = args.output / world_id
        run_dir.mkdir(parents=True, exist_ok=False)
        ledger_path = run_dir / "world-events.jsonl"
        summary_path = run_dir / "summary.json"
        ledger_path.write_text(world.ledger.to_jsonl(), encoding="utf-8", newline="\n")
        summary_path.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )
        print(json.dumps({
            "status": "SIMULATION_COMPLETED",
            "world_id": world_id,
            "backend": summary["backend_classification"],
            "event_count": summary["event_count"],
            "ledger_valid": summary["ledger_valid"],
            "output_directory": str(run_dir),
            "summary": summary,
        }, ensure_ascii=False, indent=2))
        return 0
    except (WorldInvariantError, RuntimeError, OSError, ValueError) as exc:
        print(json.dumps({
            "status": "UNKNOWN",
            "reason": f"{type(exc).__name__}:{exc}",
            "backend": args.backend,
            "fallback_used": False,
        }, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
