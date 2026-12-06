import csv
import math


def rank(path):
    results = []
    with open(path, encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            threads = int(row["threads"])
            hashrate = float(row["hashrate_hs"])
            watts = float(row["incremental_watts"])
            if threads < 1 or not all(math.isfinite(v) and v > 0 for v in (hashrate, watts)):
                raise ValueError("Mediciones inválidas.")
            results.append({"threads": threads, "hashrate_hs": hashrate,
                            "incremental_watts": watts, "hashes_per_joule": hashrate / watts})
    if not results:
        raise ValueError("No hay mediciones.")
    return sorted(results, key=lambda row: row["hashes_per_joule"], reverse=True)
