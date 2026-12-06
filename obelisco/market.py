"""Offline descriptive market/network analytics. No orders or remote access."""
import math
import re
import statistics
from datetime import date
from .twin import exact_keys, number, integer
from .validation import read_json

def evaluate(data):
    exact_keys(data, ("schema","source","coin","currency","source_label","daily","network"), "market")
    if type(data["schema"]) is not int or data["schema"] != 1 or data["source"] not in ("synthetic","operator_imported"):
        raise ValueError("Esquema u origen inválido.")
    if data["coin"] not in ("XMR","BTC") or data["currency"] not in ("COP","USD"):
        raise ValueError("Par no admitido.")
    label=data["source_label"]
    if not isinstance(label,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,79}",label):
        raise ValueError("Etiqueta de fuente inválida.")
    daily=data["daily"]
    if not isinstance(daily,list) or not 2<=len(daily)<=366:
        raise ValueError("Se requieren 2 a 366 cierres diarios consecutivos.")
    points=[]
    previous=None
    for row in daily:
        exact_keys(row,("date_utc","close"),"daily")
        day=row["date_utc"]
        if not isinstance(day,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",day):
            raise ValueError("Fecha UTC inválida.")
        parsed=date.fromisoformat(day)
        if previous is not None and (parsed-previous).days!=1:
            raise ValueError("Fechas deben ser consecutivas y ascendentes.")
        previous=parsed
        points.append({"date_utc":day,"close":number(row["close"],1e-8,1e12,"close")})
    closes=[p["close"] for p in points]
    logs=[math.log(b)-math.log(a) for a,b in zip(closes,closes[1:])]
    peak=closes[0]
    drawdown=0.0
    for close in closes:
        peak=max(peak,close)
        drawdown=max(drawdown,1-close/peak)
    n=data["network"]
    snapshot=None
    if n is not None:
        exact_keys(n,("date_utc","height","hashrate_hs","block_reward_coin"),"network")
        if n["date_utc"]!=points[-1]["date_utc"]:
            raise ValueError("Fecha de red debe coincidir con último cierre.")
        snapshot={"date_utc":n["date_utc"],"height":integer(n["height"],0,10**12,"height"),
                  "hashrate_hs":number(n["hashrate_hs"],1e-9,1e24,"hashrate_hs"),
                  "block_reward_coin":number(n["block_reward_coin"],0,1e9,"block_reward_coin")}
    return {"schema":1,"source":data["source"],"coin":data["coin"],"currency":data["currency"],
            "source_label":label,"as_of_utc":points[-1]["date_utc"],"daily":points,
            "last_close":closes[-1],"last_daily_change_pct":100*(closes[-1]/closes[-2]-1),
            "period_change_pct":100*(closes[-1]/closes[0]-1),
            "max_drawdown_pct":100*drawdown,
            "daily_log_volatility_pct":100*statistics.stdev(logs) if len(logs)>=2 else None,
            "network":snapshot,"live_quote_verified":False,"verified_on_chain":False,
            "trading_signal":None,"operational_authorization":False,
            "limitations":"Cierres UTC y red declarados, no verificados. Volatilidad histórica muestral de retornos logarítmicos diarios, no pronóstico. Sin señales, órdenes, conexión a exchanges ni custodia."}

def load_market(path):
    return evaluate(read_json(path,262144))
