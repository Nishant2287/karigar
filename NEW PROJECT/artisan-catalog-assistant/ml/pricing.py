"""Simple cost-plus calculation; this does not estimate market demand or prices."""


def price_estimate(material_cost: float, labor_cost: float, margin_percent: float) -> float:
    base_cost = max(0.0, float(material_cost)) + max(0.0, float(labor_cost))
    margin = min(500.0, max(0.0, float(margin_percent)))
    return round(base_cost * (1 + margin / 100), 2)
