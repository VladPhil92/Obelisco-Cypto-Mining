import argparse
import json
import sys
from .hardware import scan
from .economics import estimate
from .optimizer import rank
from .research import plan, analyze
from .twin import load_study
from .bayes import load_optimization
from .predictive import load_evaluation
from .engine import load_config
from .backends import dispatch
from .algorithms import catalog
from .portfolio import load_portfolio
from .telemetry import sensor_from_config
from .safety import limits, check


def main(argv=None):
    parser = argparse.ArgumentParser(prog="obelisco", description="Laboratorio local de minería CPU.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("scan", help="Diagnóstico sin minería")
    sensor = commands.add_parser("sensors", help="Comprobar sensores sin carga CPU")
    sensor.add_argument("--config", required=True)
    e = commands.add_parser("estimate", help="Estimación económica")
    for name in ("hashrate", "watts", "hours", "tariff", "network-hashrate", "price"):
        e.add_argument("--" + name, required=True, type=float)
    e.add_argument("--fee", type=float, default=0.02)
    e.add_argument("--reward", type=float, default=0.6)
    commands.add_parser("rank", help="Ordenar mediciones por H/J").add_argument("csv")
    p = commands.add_parser("plan", help="Diseño experimental offline")
    p.add_argument("--max-threads", type=int, required=True)
    p.add_argument("--blocks", type=int, default=6)
    p.add_argument("--seconds", type=int, default=120)
    p.add_argument("--seed", type=int, default=2026)
    a = commands.add_parser("analyze", help="Análisis de ensayos pareados, sin minería")
    a.add_argument("csv")
    a.add_argument("--baseline", type=int, default=1)
    a.add_argument("--min-blocks", type=int, default=5)
    a.add_argument("--max-temp", type=float, default=75)
    a.add_argument("--max-watts", type=float, default=150)
    a.add_argument("--min-gain", type=float, default=0.05)
    a.add_argument("--min-rate-ratio", type=float, default=0.90)
    a.add_argument("--tariff", type=float, default=900)
    twin = commands.add_parser("simulate", help="Gemelo digital sintético offline")
    twin.add_argument("json")
    twin.add_argument("--scenarios", type=int, default=128)
    twin.add_argument("--seed", type=int, default=2026)
    twin.add_argument("--trace-step", type=int, default=60)
    bayes = commands.add_parser("optimize", help="Optimización bayesiana sintética offline")
    bayes.add_argument("json")
    bayes.add_argument("--budget", type=int, default=6)
    bayes.add_argument("--scenarios", type=int, default=128)
    bayes.add_argument("--seed", type=int, default=2026)
    bayes.add_argument("--random-repeats", type=int, default=8)
    predictive = commands.add_parser("predict", help="Calibración y validación térmica offline")
    predictive.add_argument("json")
    predictive.add_argument("--alpha", type=float, default=.2)
    predictive.add_argument("--max-rmse", type=float, default=3)
    predictive.add_argument("--max-temp", type=float, default=75)
    predictive.add_argument("--tariff", type=float, default=900)
    commands.add_parser("algorithms", help="Registro de algoritmos y alcance")
    portfolio = commands.add_parser("compare", help="Comparar escenarios económicos offline")
    portfolio.add_argument("json")
    desktop = commands.add_parser("desktop", help="Laboratorio gráfico local sin minería")
    desktop.add_argument("--workspace", default=".")
    web = commands.add_parser("web", help="Consola web local de investigación")
    web.add_argument("--workspace", default=".")
    web.add_argument("--port", type=int, default=8765)
    commands.add_parser("evidence", help="Revisión estadística offline").add_argument("json")
    commands.add_parser("unified", help="Estudio integrado sintético").add_argument("json")
    commands.add_parser("session-status", help="Consultar bloqueo local sin minería")
    commands.add_parser("readiness", help="Diagnóstico local de preparación del paquete")
    rewards = commands.add_parser("rewards", help="Conciliar recompensas importadas sin custodia")
    rewards.add_argument("json")
    treasury = commands.add_parser("treasury", help="Revisar plan de tesorería sin custodia")
    treasury_group = treasury.add_mutually_exclusive_group(required=True)
    treasury_group.add_argument("--input")
    treasury_group.add_argument("--example", action="store_true")
    pool = commands.add_parser("pool-report", help="Normalizar captura local de MoneroOcean")
    pool_group = pool.add_mutually_exclusive_group(required=True)
    pool_group.add_argument("--input")
    pool_group.add_argument("--example", action="store_true")
    query = commands.add_parser("pool-query", help="Consulta explícita de solo lectura; comparte dirección pública con MoneroOcean")
    query.add_argument("--treasury", required=True)
    query.add_argument("--confirm-share-address", action="store_true", required=True)
    payment = commands.add_parser("payment-review", help="Conciliar observaciones locales de pagos XMR")
    payment_group = payment.add_mutually_exclusive_group(required=True)
    payment_group.add_argument("--input")
    payment_group.add_argument("--example", action="store_true")
    profit = commands.add_parser("profitability", help="Revisión contable de cohorte de pagos XMR")
    profit_group = profit.add_mutually_exclusive_group(required=True)
    profit_group.add_argument("--input")
    profit_group.add_argument("--example", action="store_true")
    exchange = commands.add_parser("exchange-review", help="Revisar ruta declarada XMR a BTC/USDT")
    exchange_group = exchange.add_mutually_exclusive_group(required=True)
    exchange_group.add_argument("--input")
    exchange_group.add_argument("--example", action="store_true")
    summary = commands.add_parser("treasury-summary", help="Revisar expediente financiero local integrado")
    summary_group = summary.add_mutually_exclusive_group(required=True)
    summary_group.add_argument("--input")
    summary_group.add_argument("--example", action="store_true")
    commands.add_parser("treasury-dashboard", help="Abrir panel gráfico de tesorería")
    commands.add_parser("treasury-dashboard-check", help="Comprobar demostración y limpieza del panel")
    financial_validation = commands.add_parser("financial-validation", help="Revisar evidencia económica declarada")
    financial_group = financial_validation.add_mutually_exclusive_group(required=True)
    financial_group.add_argument("--input")
    financial_group.add_argument("--example", action="store_true")
    commands.add_parser("financial-template", help="Imprimir plantilla financiera vacía")
    comparison = commands.add_parser("comparison-review", help="Revisar evidencia comparativa declarada")
    comparison_group = comparison.add_mutually_exclusive_group(required=True)
    comparison_group.add_argument("--input")
    comparison_group.add_argument("--example", action="store_true")
    commands.add_parser("comparison-template", help="Imprimir plantilla de comparación sin datos")
    physical = commands.add_parser("physical-review", help="Revisar evidencia pasiva de energía declarada")
    physical_group = physical.add_mutually_exclusive_group(required=True)
    physical_group.add_argument("--input")
    physical_group.add_argument("--example", action="store_true")
    commands.add_parser("physical-template", help="Imprimir plantilla vacía de observaciones pasivas")
    commands.add_parser("financial-check",help="Comprobar integración financiera sintética sin escritura")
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
        elif args.command == "sensors":
            config = load_config(args.config)
            temp, _, power = limits(config)
            sample = sensor_from_config(config).read()
            check(sample, temp, power)
            result = {"temperature_c": sample.temperature_c, "wall_watts": sample.wall_watts,
                      "max_temperature_c": temp, "max_wall_watts": power, "status": "preflight_ok"}
        elif args.command == "estimate":
            result = estimate(args.hashrate, args.watts, args.hours, args.tariff,
                              args.network_hashrate, args.price, args.fee, args.reward)
        elif args.command == "plan":
            result = plan(args.max_threads, args.blocks, args.seconds, args.seed)
        elif args.command == "analyze":
            result = analyze(args.csv, args.baseline, args.min_blocks, args.max_temp, args.max_watts,
                             args.min_gain, args.min_rate_ratio, args.tariff)
        elif args.command == "simulate":
            result = load_study(args.json, args.scenarios, args.seed, args.trace_step)
        elif args.command == "optimize":
            result = load_optimization(args.json, args.budget, args.scenarios, args.seed, args.random_repeats)
        elif args.command == "predict":
            result = load_evaluation(args.json, args.alpha, args.max_rmse, args.max_temp, args.tariff)
        elif args.command == "algorithms":
            result = catalog()
        elif args.command == "compare":
            result = load_portfolio(args.json)
        elif args.command == "desktop":
            from .desktop import launch
            return launch(args.workspace)
        elif args.command == "web":
            from .web import serve
            return serve(args.workspace, args.port)
        elif args.command == "evidence":
            from .evidence import load_evidence
            result = load_evidence(args.json)
        elif args.command == "unified":
            from .unified import load_unified
            result = load_unified(args.json)
        elif args.command == "session-status":
            from .session import session_status
            result = session_status()
        elif args.command == "readiness":
            from .readiness import assess
            result = assess()
        elif args.command == "rewards":
            from .rewards import load_rewards
            result = load_rewards(args.json)
        elif args.command == "treasury":
            from .treasury import load
            result = load(args.input)
        elif args.command == "pool-report":
            from .pool_import import load
            result = load(args.input)
        elif args.command == "pool-query":
            from .pool_live import fetch
            result = fetch(args.treasury, args.confirm_share_address)
        elif args.command == "payment-review":
            from .payment_verification import load
            result = load(args.input)
        elif args.command == "profitability":
            from .profitability import load
            result = load(args.input)
        elif args.command == "exchange-review":
            from .exchange_gateway import load
            result = load(args.input)
        elif args.command == "treasury-summary":
            from .treasury_dashboard import load
            result = load(args.input)
        elif args.command == "treasury-dashboard":
            from .treasury_gui import launch
            return launch()
        elif args.command == "treasury-dashboard-check":
            from .treasury_gui import gui_check
            result = gui_check()
        elif args.command in ("financial-validation", "financial-template"):
            from . import financial_validation
            result = financial_validation.template() if args.command == "financial-template" else financial_validation.load(args.input)
        elif args.command in ("comparison-review", "comparison-template"):
            from . import comparison_review
            result = comparison_review.template() if args.command == "comparison-template" else comparison_review.load(args.input)
        elif args.command in ("physical-review", "physical-template"):
            from . import physical_review
            result = physical_review.template() if args.command == "physical-template" else physical_review.load(args.input)
        elif args.command == "financial-check":
            from .integrated_acceptance import financial_check
            result = financial_check()
            print(json.dumps(result,indent=2,ensure_ascii=True,allow_nan=False))
            return 0 if result["status"]=="PASS" else 2
        elif args.command == "rank":
            result = rank(args.csv)
        else:
            return dispatch(load_config(args.config), args.threads, args.seconds,
                       mining=args.command == "mine", confirm=args.confirm)
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        print("Error: " + str(exc), file=sys.stderr)
        return 2
