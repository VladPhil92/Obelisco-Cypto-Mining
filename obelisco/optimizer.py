import math
from .validation import csv_rows

def rank(path):
    results = []
    for row in csv_rows(path, ("threads", "hashrate_hs", "incremental_watts")):
        threads = int(row["threads"])
        hashrate = float(row["hashrate_hs"])
        watts = float(row["incremental_watts"])
        if not 1 <= threads <= 64 or not all(math.isfinite(v) and v > 0 for v in (hashrate, watts)):
            raise ValueError("Mediciones inválidas.")
        efficiency = hashrate / watts
        if not math.isfinite(efficiency) or efficiency <= 0:
            raise ValueError("Eficiencia fuera de rango.")
        results.append({"threads": threads, "hashrate_hs": hashrate,
                        "incremental_watts": watts, "hashes_per_joule": efficiency})
    if not results:
        raise ValueError("No hay mediciones.")
    return sorted(results, key=lambda row: row["hashes_per_joule"], reverse=True)
