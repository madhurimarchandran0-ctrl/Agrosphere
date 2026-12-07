"""AgroSphere - Live Land & Climate Intelligence for Kerala farmers (Version 1).
Run:  streamlit run app.py
Data: Open-Meteo (free, no API key).
"""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from streamlit_autorefresh import st_autorefresh

from utils.alerts import STATUS_COLORS, build_alerts, district_status, farm_tips
from utils.soil import SOIL_COLORS, soil_status
from utils.weather import describe, fetch_districts, fetch_forecast

BASE = Path(__file__).parent
st.set_page_config(page_title="AgroSphere", page_icon="🌾", layout="wide")
st_autorefresh(interval=60_000, key="tick")
st.markdown(f"<style>{(BASE / 'assets' / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

# ---------- data ----------
districts = pd.read_csv(BASE / "data" / "kerala_districts.csv")
try:
    live = fetch_districts(tuple(districts.lat), tuple(districts.lon))
except Exception as e:  # network / API problem
    st.error(f"Could not fetch live weather data. Check your internet connection and try again. ({e})")
    st.stop()

df = pd.concat([districts, live], axis=1)
df["soil"] = df.soil_moist.apply(soil_status)
df["status"] = df.apply(district_status, axis=1)
df["alerts"] = df.apply(build_alerts, axis=1)
n_alerts = int(sum(1 for a in df.alerts for lvl, _ in a if lvl in ("danger", "warn")))
ist = datetime.now(ZoneInfo("Asia/Kolkata"))

# ---------- headline ----------
st.markdown(f"""<div class='hero'><h1>AGROSPHERE</h1>
<div class='sub'>Live Land &amp; Climate Intelligence for Farmers</div></div>
<div class='live'><b>● LIVE</b><span>KERALA · {ist.strftime('%d %b %Y · %I:%M:%S %p')} IST</span><span>SOURCE: OPEN-METEO · REFRESH 10 MIN</span></div>""",
            unsafe_allow_html=True)

# ---------- KPI row ----------
k = st.columns(5, gap="small")
kpis = [("Avg Temperature", f"{df.temp.mean():.1f}°C", f"Hottest: {df.loc[df.temp.idxmax(), 'district']}", "#f97316"),
        ("Avg Humidity", f"{df.humidity.mean():.0f}%", "14 districts", "#38bdf8"),
        ("Avg Rain Today", f"{df.rain_day.mean():.1f} mm", f"Wettest: {df.loc[df.rain_day.idxmax(), 'district']}", "#3b82f6"),
        ("Avg Soil Moisture", f"{df.soil_moist.mean() * 100:.0f}%", f"Driest: {df.loc[df.soil_moist.idxmin(), 'district']}", "#a3e635"),
        ("Active Alerts", f"{n_alerts}", "warnings + dangers", "#ef4444" if n_alerts else "#22c55e")]
for col, (t, v, s, c) in zip(k, kpis):
    col.markdown(f"<div class='kpi' style='--c:{c}'><div class='k'>{t}</div><div class='v'>{v}</div><div class='s'>{s}</div></div>",
                 unsafe_allow_html=True)

# ---------- ROW 1: map + district panel ----------
left, right = st.columns([3, 2], gap="medium")
with left:
    st.markdown("<div class='sec'>1 · Live District Map</div>", unsafe_allow_html=True)
    fig = px.scatter_mapbox(
        df, lat="lat", lon="lon", color="status", color_discrete_map=STATUS_COLORS, hover_name="district",
        hover_data={"temp": ":.1f", "humidity": ":.0f", "rain_day": ":.1f", "soil": True, "lat": False, "lon": False, "status": False},
        zoom=6.2, center={"lat": 10.4, "lon": 76.3}, mapbox_style="carto-darkmatter", height=440)
    fig.update_traces(marker=dict(size=16))
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=0.01, x=0.01, bgcolor="rgba(0,0,0,.5)", font=dict(color="white", size=11)))
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.markdown("<div class='sec'>2 · District Farm Advisory</div>", unsafe_allow_html=True)
    name = st.selectbox("SELECT DISTRICT", df.district, index=int(df.index[df.district == "Ernakulam"][0]))
    r = df[df.district == name].iloc[0]
    desc, icon = describe(r.code)
    scol = SOIL_COLORS[r.soil]
    chips = "".join(f"<span class='chip'>{c.strip()}</span>" for c in r.major_crops.split(","))
    st.markdown(f"""<div class='glass'>
<div class='k'>{icon} {desc} · {name}</div>
<div class='v' style='font-size:2rem'>{r.temp:.1f}°C <span style='font-size:.9rem;color:#a9cdb8'>feels {r.feels:.1f}°</span></div>
<div class='s'>💧 Humidity {r.humidity:.0f}% &nbsp;·&nbsp; 🌬️ Wind {r.wind:.0f} km/h &nbsp;·&nbsp; ☔ Rain chance {r.rain_prob:.0f}% &nbsp;·&nbsp; 🕶️ UV {r.uv:.0f}</div>
<div style='margin-top:10px'><span class='pill' style='--c:{scol}'>SOIL: {r.soil.upper()}</span>
<span class='s'> &nbsp;moisture {r.soil_moist * 100:.0f}% · soil temp {r.soil_temp:.1f}°C</span></div>
<div style='margin-top:8px'><span class='k'>Major crops</span><br>{chips}</div>
<div style='margin-top:10px'><span class='k'>Today's advice</span>
{''.join(f"<div class='tip'>🌱 {t}</div>" for t in farm_tips(r))}</div></div>""", unsafe_allow_html=True)

# ---------- ROW 2: board + alerts ----------
bl, br = st.columns([3, 2], gap="medium")
with bl:
    st.markdown("<div class='sec'>3 · Land &amp; Climate Board</div>", unsafe_allow_html=True)
    h = "<div class='boardwrap'><table class='board'><tr><th>DISTRICT</th><th>WEATHER</th><th>TEMP</th><th>HUMIDITY</th><th>RAIN</th><th>SOIL</th><th>STATUS</th></tr>"
    for _, x in df.iterrows():
        d, ic = describe(x.code)
        c, sc = STATUS_COLORS[x.status], SOIL_COLORS[x.soil]
        h += (f"<tr style='--c:{c}'><td>{x.district}</td><td>{ic} {d}</td><td>{x.temp:.1f}°C</td><td>{x.humidity:.0f}%</td>"
              f"<td>{x.rain_day:.1f} mm</td><td><span class='pill' style='--c:{sc}'>{x.soil} · {x.soil_moist * 100:.0f}%</span></td>"
              f"<td><span class='pill' style='--c:{c}'>{x.status}</span></td></tr>")
    st.markdown(h + "</table></div>", unsafe_allow_html=True)
with br:
    st.markdown("<div class='sec'>4 · Live Alerts</div>", unsafe_allow_html=True)
    COL = {"danger": "#ef4444", "warn": "#f59e0b", "info": "#38bdf8", "ok": "#22c55e"}
    items = [(lvl, f"<b>{x.district.upper()}</b>{msg}") for _, x in df.iterrows() for lvl, msg in x.alerts]
    order = {"danger": 0, "warn": 1, "info": 2}
    items.sort(key=lambda t: order[t[0]])
    body = "".join(f"<div class='al' style='--c:{COL[l]}'>{m}</div>" for l, m in items) or \
        "<div class='al' style='--c:#22c55e'><b>ALL CLEAR</b>No active alerts across Kerala.</div>"
    st.markdown(f"<div class='alwrap'>{body}</div>", unsafe_allow_html=True)

# ---------- ROW 3: forecast ----------
st.markdown(f"<div class='sec'>5 · 7-Day Forecast · {name}</div>", unsafe_allow_html=True)
try:
    fc = fetch_forecast(float(r.lat), float(r.lon))
    f1, f2 = st.columns([3, 1], gap="medium")
    with f1:
        fig2 = make_subplots(specs=[[{"secondary_y": True}]])
        fig2.add_bar(x=fc.day, y=fc.rain, name="Rain (mm)", marker_color="rgba(56,189,248,.65)", secondary_y=False)
        fig2.add_scatter(x=fc.day, y=fc.tmax, name="Max °C", mode="lines+markers", line=dict(color="#fb923c", width=3), secondary_y=True)
        fig2.add_scatter(x=fc.day, y=fc.tmin, name="Min °C", mode="lines+markers", line=dict(color="#facc15", width=3), secondary_y=True)
        fig2.update_layout(template="plotly_dark", height=300, margin=dict(l=0, r=0, t=10, b=0),
                           paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                           legend=dict(orientation="h", y=1.12, x=0.5, xanchor="center"))
        fig2.update_yaxes(title_text="Rain (mm)", secondary_y=False)
        fig2.update_yaxes(title_text="Temp (°C)", secondary_y=True)
        st.plotly_chart(fig2, use_container_width=True)
    with f2:
        wet = fc.loc[fc.rain.idxmax()]
        st.markdown(f"""<div class='glass'><div class='k'>Week rainfall</div><div class='v'>{fc.rain.sum():.0f} mm</div>
<div class='s'>Wettest day: {wet.day} ({wet.rain:.0f} mm)</div>
<div class='k' style='margin-top:10px'>Water demand (ET₀)</div><div class='v'>{fc.et0.sum():.0f} mm</div>
<div class='s'>Evapotranspiration this week</div>
<div class='k' style='margin-top:10px'>Net water balance</div><div class='v'>{fc.rain.sum() - fc.et0.sum():+.0f} mm</div>
<div class='s'>Rain minus ET₀ (+ surplus / − deficit)</div></div>""", unsafe_allow_html=True)
except Exception as e:
    st.warning(f"Forecast unavailable right now ({e})")

st.caption("Data: Open-Meteo. Soil status and alert thresholds are indicative rules (Version 1) – "
           "the ML crop recommender and leaf-disease detector come in Versions 2 and 3.")
