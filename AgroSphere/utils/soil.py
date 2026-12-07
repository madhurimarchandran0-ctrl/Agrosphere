"""Soil helpers. Thresholds are indicative (loam); real values vary by soil type (e.g. Kerala laterite)."""

SOIL_COLORS = {"Dry": "#f59e0b", "Good": "#22c55e", "Waterlogged": "#06b6d4", "Unknown": "#94a3b8"}


def soil_status(moisture):
    """moisture in m3/m3 (fraction)."""
    if moisture is None or moisture != moisture:
        return "Unknown"
    if moisture < 0.15:
        return "Dry"
    if moisture > 0.40:
        return "Waterlogged"
    return "Good"
