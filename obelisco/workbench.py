"""Offline research workbench shared by the desktop and headless tests."""
import hashlib
import json
from pathlib import Path
from .algorithms import catalog
from .hardware import scan
from .research import plan, analyze
from .twin import load_study
from .bayes import load_optimization
from .predictive import load_evaluation
from .portfolio import load_portfolio
from .rewards import load_rewards
from .unified import load_unified
from .market import load_market
from .evidence import load_evidence
from .validation import read_bounded
from . import __version__

TASKS = {
    "hardware": ("Diagnóstico de hardware", None),
    "algorithms": ("Catálogo de algoritmos", None),
    "plan": ("Diseño experimental", None),
    "research": ("Análisis de ensayos", "paired_synthetic.csv"),
    "twin": ("Gemelo digital", "twin_synthetic.json"),
    "bayes": ("Optimización bayesiana", "bayes_synthetic.json"),
    "predictive": ("Inteligencia predictiva", "predictive_synthetic.json"),
    "economics": ("Comparación económica", "multi_algorithm_synthetic.json"),
    "rewards": ("Centro de recompensas", "reward_batches_synthetic.json"),
    "unified": ("Inteligencia unificada", "unified_synthetic.json"),
    "market": ("Mercado y red blockchain", "market_synthetic.json"),
    "evidence": ("Evidencia científica", "evidence_synthetic.json"),
}
MAX_INPUT = 2_000_000

def execute(task, path=None):
    if not isinstance(task, str) or task not in TASKS:
        raise ValueError("Tarea no permitida en el laboratorio.")
    needs_file = TASKS[task][1] is not None
    if needs_file != (path is not None):
        raise ValueError("Selecciona un archivo de entrada cuando corresponda.")
    digest = None
    if needs_file:
        path = Path(path)
        # Snapshot ensures digest and analysis refer to identical bytes.
        payload = read_bounded(path, MAX_INPUT)
        digest = hashlib.sha256(payload).hexdigest()
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(prefix="obelisco-analysis-") as d:
            snapshot = Path(d) / ("input.csv" if task == "research" else "input.json")
            snapshot.write_bytes(payload)
            loaders = {"research": analyze, "twin": load_study,
                       "bayes": load_optimization, "predictive": load_evaluation,
                       "economics": load_portfolio, "rewards": load_rewards, "unified": load_unified, "market": load_market, "evidence": load_evidence}
            result = loaders[task](snapshot)
        source = result.get("source", "unknown")
    elif task == "hardware":
        from .instrumentation import snapshot
        result, source = scan(), "local_diagnostic"
        result["instrumentation"] = snapshot()
    elif task == "algorithms":
        result, source = catalog(), "static_registry"
    else:
        result, source = plan(4), "experimental_plan"
    return {"schema": 1, "app_version": __version__, "task": task,
            "source": source, "input_file_sha256": digest,
            "operational_authorization": False, "result": result}

def summary(report):
    task, r = report["task"], report["result"]
    lines = [TASKS[task][0], "Origen: " + str(report["source"]),
             "Solo análisis; no autoriza minería."]
    if task == "hardware":
        lines += [f"CPU: {r['cpu']}", f"Hilos lógicos: {r['logical_cpus']}",
                  f"RAM GiB: {r['ram_gib'] if r['ram_gib'] is not None else 'desconocida'}"]
        sensors=r.get("instrumentation")
        if sensors:
            lines += ["Adaptadores de pantalla detectados: "+str(len(sensors["display_adapters"])),
                      *["Pantalla: "+d["label"] for d in sensors["display_adapters"]],
                      "Canales térmicos CPU: "+str(len(sensors["cpu_temperature_channels"])),
                      *[f"{s['driver']} {s['label'] or s['channel']}: {s['value_c']} °C (SO)"
                        for s in sensors["cpu_temperature_channels"]],
                      "Potencia de pared: no medida."]
    elif task == "algorithms":
        lines += [f"{a['coin']} | {a['id']} | {a['execution_status']}" for a in r["algorithms"]]
    elif task == "plan":
        lines += [f"Bloques: {r['blocks']}", f"Ensayos planificados: {len(r['trials'])}"]
    elif task == "research":
        lines += [f"Bloques: {r['blocks']}", f"Perfil exploratorio: {r['selected_threads']}"]
    elif task == "twin":
        lines += [f"Escenarios por perfil: {r['scenarios']}", f"Perfil modelado: {r['modeled_best_efficiency_threads']}"]
    elif task == "bayes":
        best = r["bayesian"]["best"]
        lines += [f"Evaluaciones: {r['bayesian']['evaluations']}",
                  f"Mejor perfil sintético: {best['threads'] if best else 'ninguno'}"]
    elif task == "predictive":
        lines += [f"RMSE de prueba: {r['test_metrics']['rmse_c']:.3f} °C",
                  f"Comprobaciones exploratorias: {r['passes_exploratory_checks']}"]
    elif task == "economics":
        lines += [f"{p['coin']} | margen base: {p['base']['net_after_declared_costs_cop']:.2f} COP"
                  for p in r["reports"]]
    elif task == "rewards":
        lines += ["Saldo wallet: desconocido; sin verificación on-chain.",
                  "Pagos históricos (no son saldo ni beneficio neto):"]
        totals = r["payment_totals_xmr_by_status"]
        lines += [f"Reportados por pool: {totals['pool_reported']} XMR",
                  f"Observados por operador: {totals['wallet_observed_by_operator']} XMR",
                  "Pendientes por pool (última fecha de cada uno):"]
        lines += [f"{p['pool_label']} | {p['pending_xmr']} XMR | {p['as_of_utc']}" for p in r["latest_pending_by_pool"]]
        if r.get("valuation"):
            v = r["valuation"]
            lines += [f"Valoración declarada: {v['cop_per_xmr']} COP/XMR | {v['as_of_utc']} | {v['source_label']}",
                      "No es cotización verificada ni ganancia realizada."]
        lines += ["No sumar pendientes y pagos ni informes históricos."]
    elif task == "unified":
        lines += [f"Decisión sintética: {r['decision']}",
                  f"Perfil modelado: {r['modeled_preference_threads']}",
                  "Sin autorización ni recomendación física."]
    elif task == "market":
        lines += [f"{r['coin']}/{r['currency']} | cierre declarado: {r['last_close']:.2f}",
                  f"Fecha UTC: {r['as_of_utc']} | fuente: {r['source_label']}",
                  f"Variación último día: {r['last_daily_change_pct']:.3f} %",
                  f"Caída máxima histórica: {r['max_drawdown_pct']:.3f} %",
                  "Sin cotización en vivo, verificación on-chain ni señal de trading."]
    elif task == "evidence":
        lines += [f"Pares comparables: {r['comparable_pairs']} / {r['planned_pairs']}",
                  f"Bloqueos: {len(r['blockers'])}",
                  "Resultados declarados; sin validación física ni beneficio realizado."]
        if r["statistics"]:
            lines += [f"Mediana de diferencia H/J: {r['statistics']['median_gain_pct']:.3f} %",
                      f"p unilateral de signos: {r['statistics']['one_sided_sign_p']:.6f}"]
    return "\n".join(lines)

def report_json(report):
    return json.dumps(report, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2)
