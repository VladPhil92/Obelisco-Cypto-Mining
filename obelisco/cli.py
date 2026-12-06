import argparse
import json
import sys
from .hardware import scan
from .economics import estimate
from .optimizer import rank
from .engine import load_config, run


def main(argv=None):
    parser = argparse.ArgumentParser(prog="obelisco", description="Laboratorio local de minería CPU.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("scan", help="Diagnóstico sin minería")
    e = commands.add_parser("estimate", help="Estimación económica")
    for name in ("hashrate", "watts", "hours", "tariff", "network-hashrate", "price"):
        e.add_argument("--" + name, required=True, type=float)
    e.add_argument("--fee", type=float, default=0.02)
    e.add_argument("--reward", type=float, default=0.6)
    commands.add_parser("rank", help="Ordenar mediciones por H/J").add_argument("csv")
    for name in ("benchmark", "mine"):
        p = commands.add_parser(name)
        p.add_argument("--config", required=True)
        p.add_argument("--threads", type=int, default=1)
        p.add_argument("--seconds", type=int, default=120)
        p.add_argument("--confirm", action="store_true", help="Autorizo carga CPU visible en este PC")
    args = parser.parse_args(argv)
    try:
        if args.command == "scan":
            result = scan()
        elif args.command == "estimate":
            result = estimate(args.hashrate, args.watts, args.hours, args.tariff,
                              args.network_hashrate, args.price, args.fee, args.reward)
        elif args.command == "rank":
            result = rank(args.csv)
        else:
            return run(load_config(args.config), args.threads, args.seconds,
                       mining=args.command == "mine", confirm=args.confirm)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("Error: " + str(exc), file=sys.stderr)
        return 2
