"""Rule-based alerts, district status and farm tips (Version 1). Replace with ML models in Version 2."""
from utils.soil import soil_status

STATUS_COLORS = {
    "Normal": "#22c55e", "Heavy rain": "#3b82f6", "Waterlogged": "#06b6d4",
    "Heat stress": "#ef4444", "Dry soil": "#f59e0b",
}
HEAVY_RAIN_MM = 64.5  # IMD "heavy rain" threshold (mm/day)


def _ok(x):
    return x is not None and x == x


def district_status(r):
    if (_ok(r["rain_day"]) and r["rain_day"] >= HEAVY_RAIN_MM) or (_ok(r["rain_prob"]) and r["rain_prob"] >= 80):
        return "Heavy rain"
    if _ok(r["temp"]) and r["temp"] >= 35:
        return "Heat stress"
    s = soil_status(r["soil_moist"])
    if s == "Dry":
        return "Dry soil"
    if s == "Waterlogged":
        return "Waterlogged"
    return "Normal"


def build_alerts(r):
    """Return list of (level, message). level: danger | warn | info | ok"""
    out = []
    if _ok(r["rain_day"]) and r["rain_day"] >= HEAVY_RAIN_MM:
        out.append(("danger", f"Heavy rainfall expected ({r['rain_day']:.0f} mm) – flood / waterlogging risk"))
    elif _ok(r["rain_prob"]) and r["rain_prob"] >= 70:
        out.append(("warn", f"Rain likely today ({r['rain_prob']:.0f}% chance)"))
    if _ok(r["temp"]) and r["temp"] >= 35:
        out.append(("danger", f"Heat stress – {r['temp']:.1f}°C"))
    s = soil_status(r["soil_moist"])
    if s == "Dry" and not (_ok(r["rain_prob"]) and r["rain_prob"] >= 50):
        out.append(("warn", "Soil is dry and little rain expected – irrigate"))
    if s == "Waterlogged":
        out.append(("warn", "Soil waterlogged – improve drainage"))
    if _ok(r["wind"]) and r["wind"] >= 30:
        out.append(("warn", f"Strong wind ({r['wind']:.0f} km/h) – avoid spraying"))
    if _ok(r["uv"]) and r["uv"] >= 8:
        out.append(("info", f"Very high UV index ({r['uv']:.0f}) – protect field workers"))
    if _ok(r["humidity"]) and _ok(r["temp"]) and r["humidity"] >= 88 and 22 <= r["temp"] <= 32:
        out.append(("info", "High humidity – fungal disease risk, scout crops"))
    return out


def farm_tips(r):
    tips = []
    s = soil_status(r["soil_moist"])
    rain_prob = r["rain_prob"] if _ok(r["rain_prob"]) else 0
    if s == "Dry" and rain_prob < 40:
        tips.append("Irrigate today – soil moisture is low.")
    if s == "Waterlogged":
        tips.append("Open field drains and hold back fertiliser.")
    if rain_prob >= 60:
        tips.append("Postpone spraying and fertiliser – rain likely.")
    if _ok(r["wind"]) and r["wind"] >= 25:
        tips.append("Avoid pesticide spraying – wind drift.")
    if _ok(r["temp"]) and r["temp"] >= 35:
        tips.append("Mulch and irrigate in the evening to reduce heat stress.")
    if _ok(r["humidity"]) and r["humidity"] >= 85:
        tips.append("Inspect leaves for fungal disease.")
    return tips or ["Conditions look favourable for routine field work."]
