import math


def estimate(hashrate, watts, hours, tariff, network_hashrate, price, fee=0.02, reward=0.6):
    values = (hashrate, watts, hours, tariff, network_hashrate, price, fee, reward)
    if not all(math.isfinite(v) for v in values):
        raise ValueError("Los valores deben ser finitos.")
    if min(hashrate, watts, hours, tariff, price, reward) < 0 or network_hashrate <= 0:
        raise ValueError("Valores negativos o red inválida.")
    if hours > 24 or not 0 <= fee <= 1 or hashrate > network_hashrate:
        raise ValueError("Horas, comisión o hashrate fuera de rango.")
    energy = watts * hours * 30 / 1000
    # Monero: intervalo objetivo 120 s; recompensa base aproximada (sin fees de bloques).
    coins = hashrate / network_hashrate * (hours * 3600 / 120) * 30 * reward
    revenue = coins * price * (1 - fee)
    cost = energy * tariff
    result = {"monthly_kwh": energy, "expected_xmr_before_fees": coins,
            "monthly_revenue_after_fees_cop": revenue, "monthly_electricity_cop": cost,
            "monthly_margin_before_other_costs_cop": revenue - cost,
            "hashes_per_joule": hashrate / watts if watts > 0 else None,
            "break_even_tariff_cop_kwh": revenue / energy if energy > 0 else None}
    if any(v is not None and not math.isfinite(v) for v in result.values()):
        raise ValueError("Métrica económica fuera de rango.")
    return result
