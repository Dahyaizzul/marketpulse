"""MarketPulse — Streamlit dashboard (v2 design mockup: shell + Overview)."""
import base64
import time
_T0 = time.time()   # to show how long this page took to build (sidebar)
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import text_utils as tu
import market_map as mm
from html import escape as escape_html

HERE = Path(__file__).parent
ASSETS = HERE / "assets"
st.set_page_config(page_title="MarketPulse", page_icon=str(ASSETS / "logo.png"), layout="wide")


# ------------------------------------------------------------------ light / dark mode
# The design is written once in dark colours. In light mode every colour in the HTML, CSS, SVG and Plotly charts
# is swapped for its light partner from this table, so both modes always stay in sync.
import re
LIGHT = {
    "#07110F": "#F3F8F7", "#0C1A18": "#FFFFFF", "#0E201D": "#FFFFFF", "#17332E": "#D6E6E3", "#E8F3F1": "#0B2420",
    "#7F9A96": "#5B7471", "#22E5D0": "#0EA595", "#12B5A5": "#0B8578", "#2EE6A6": "#12A878", "#5F7B77": "#8CA29E",
    "#FF6B81": "#E0435C", "#0A1715": "#F1F7F6", "#BFD3D0": "#3D5652", "#7C9CFF": "#4F6FE0", "#1E4A44": "#C3DCD8",
    "#03201C": "#FFFFFF", "#9BB5B1": "#4F6965", "#0F2A26": "#FFFFFF", "#0A1412": "#EEF5F4", "#16302B": "#E3EDEB",
    "#10302B": "#FFFFFF", "#0A1714": "#F3F8F7", "#1E6B62": "#86D3C8", "#0E3A35": "#FFFFFF", "#0B1D1A": "#F2F9F8",
    "#F5B84B": "#D3921A", "#C9DAD7": "#34504C", "#C3D6D3": "#34504C", "#24514A": "#C3DCD8", "#123C36": "#E3F5F2",
    "#0C1C1A": "#F6FBFA", "#0B1816": "#FFFFFF", "#B48CFF": "#8A5CF0", "#A9C6C2": "#3D5652", "#8AA3A0": "#5B7471",
    "#7CFFF1": "#5FD9CB", "#2A4A45": "#B9CCC9", "#22524A": "#BFDCD7", "#1FCFBC": "#13B3A2", "#1F4A43": "#BFDCD7",
    "#1E3A36": "#D6E6E3", "#1BC9B6": "#12B3A2", "#1B403A": "#BFE3DD", "#16201E": "#EEF5F4", "#11665D": "#7FD3C7",
    "#0F3A35": "#E3F5F2", "#0E2A26": "#E6F8F5", "#0E2522": "#FFFFFF", "#0D211E": "#FFFFFF", "#0B4A43": "#E6FFFB",
    "#0B3A35": "#CFF2EC", "#0B2A26": "#EAF7F5", "#0B1E1B": "#FFFFFF", "#0A5A52": "#A9E7DD", "#0A1F1C": "#F3F8F7",
    "#0A1816": "#F3F8F7", "#091512": "#F6FBFA", "#08120F": "#EEF5F4", "#04211E": "#FFFFFF",
}
LIGHT = {k.upper(): v for k, v in LIGHT.items()}
LIGHT_RGB = {"34,229,208": "14,165,149", "255,255,255": "11,36,32", "232,243,241": "11,36,32", "12,26,24": "255,255,255"}
COLOR_RE = re.compile(r"#[0-9A-Fa-f]{6}\b|rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([\d.]+)\s*\)")


def is_light():
    return bool(st.session_state.get("light_mode", False))


def _swap(m):
    if m.group(0).startswith("#"):
        return LIGHT.get(m.group(0).upper(), m.group(0))
    rgb, a = ",".join(m.group(i) for i in (1, 2, 3)), float(m.group(4))
    if rgb == "0,0,0":  # soften shadows on a light background
        return f"rgba(0,0,0,{a * 0.25:.3f})"
    return f"rgba({LIGHT_RGB.get(rgb, rgb)},{m.group(4)})"


def themed(text):
    return COLOR_RE.sub(_swap, text) if is_light() and isinstance(text, str) else text


# every st.markdown / col.markdown call passes through themed(), so the HTML cards follow the mode
from streamlit.delta_generator import DeltaGenerator
if not hasattr(DeltaGenerator, "_mp_markdown"):
    DeltaGenerator._mp_markdown = DeltaGenerator.markdown

    def _markdown(self, body, *a, **k):
        return DeltaGenerator._mp_markdown(self, themed(body), *a, **k)
    DeltaGenerator.markdown = _markdown


def md(body, *a, **k):
    """st.markdown with the light-mode colour swap (st.markdown writes into whatever container is active)."""
    return DeltaGenerator.markdown(st._main, body, *a, **k)


st.markdown = md

# ------------------------------------------------------------------ design tokens
BG, PANEL, CARD, BORDER = "#07110F", "#0C1A18", "#0E201D", "#17332E"
TEXT, MUTED = "#E8F3F1", "#7F9A96"
CYAN, CYAN2 = "#22E5D0", "#12B5A5"
SENT = {"positive": "#2EE6A6", "neutral": "#5F7B77", "negative": "#FF6B81"}
LOGO = base64.b64encode((HERE / "logo.svg").read_bytes()).decode()

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,0,0');
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], p, li, label, button, input, textarea, div {{ font-family: 'Plus Jakarta Sans', sans-serif; }}
.stApp {{ background:
   radial-gradient(900px 500px at 100% 0%, rgba(34,229,208,0.07), transparent 60%),
   radial-gradient(700px 700px at 0% 100%, rgba(34,229,208,0.10), transparent 60%), {BG}; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 1.6rem; max-width: 1380px; }}
section[data-testid="stSidebar"] {{ background: linear-gradient(180deg, #0D211E 0%, #0A1715 45%, #08120F 100%);
   border-right: 1px solid {BORDER}; }}
section[data-testid="stSidebar"] .stButton button {{
   width: 100%; justify-content: flex-start; background: transparent; border: 1px solid transparent; min-height: 0;
   border-radius: 10px; color: #B9C9C6; padding: 7px 12px; font-weight: 500; transition: all .15s; }}
section[data-testid="stSidebar"] .stButton {{ margin-bottom: -10px; }}
section[data-testid="stSidebar"] .stButton button span[data-testid="stIconMaterial"] {{ color: #7F9894; font-size: 1.15rem; }}
.navgrp {{ font-size: .68rem; letter-spacing: .16em; color: #6F8783; font-weight: 700; margin: 18px 0 2px 12px; }}
section[data-testid="stSidebar"] .stButton button > div {{ justify-content: flex-start; width: 100%; }}
section[data-testid="stSidebar"] .stButton button p {{ text-align: left; }}
section[data-testid="stSidebar"] .stButton button:hover {{ color: {TEXT}; background: rgba(34,229,208,0.06); }}
section[data-testid="stSidebar"] .stButton button[kind="primary"] {{
   background: rgba(34,229,208,0.10); border-color: rgba(34,229,208,0.35); color: {CYAN}; font-weight: 600; box-shadow: none; }}
section[data-testid="stSidebar"] .stButton button[kind="primary"] p, section[data-testid="stSidebar"] .stButton button[kind="primary"] span {{ color: {CYAN} !important; }}
.brand {{ display:flex; align-items:center; gap:12px; margin: 0 0 6px 8px; }}
.brand img {{ width: 44px; height: 44px; filter: drop-shadow(0 0 14px rgba(34,229,208,0.45)); }}
.brand .name {{ font-size: 1.25rem; font-weight: 800; color: {TEXT}; letter-spacing: -0.01em; line-height: 1.1; }}
.brand .name span {{ color: {CYAN}; }}
.brand .tag {{ font-size: .72rem; color: {MUTED}; font-weight: 500; }}
.side-foot {{ border: 1px solid {BORDER}; border-radius: 16px; padding: 14px; margin-top: 18px; background: rgba(255,255,255,0.02); }}
.side-foot p {{ color: {MUTED}; font-size: .78rem; margin: 0; line-height: 1.5; }}
.side-foot b {{ color: {TEXT}; }}
.topbar {{ display:flex; align-items:center; justify-content:space-between; gap: 14px; background: rgba(12,26,24,0.75);
   border: 1px solid {BORDER}; border-radius: 18px; padding: 12px 16px; margin-bottom: 18px; }}
.who {{ display:flex; align-items:center; gap: 12px; }}
.avatar {{ width: 40px; height: 40px; border-radius: 50%; background: linear-gradient(135deg, {CYAN}, #0E8F84);
   display:flex; align-items:center; justify-content:center; color: #04211E; font-weight: 800; }}
.who .n {{ color: {TEXT}; font-weight: 700; font-size: .95rem; }}
.who .n small {{ font-size: .68rem; color: {CYAN}; margin-left: 6px; border: 1px solid rgba(34,229,208,0.4); padding: 1px 6px; border-radius: 6px; }}
.who .h {{ color: {MUTED}; font-size: .75rem; }}
.chips {{ display:flex; gap: 8px; align-items:center; flex-wrap: wrap; }}
.chip {{ border: 1px solid {BORDER}; border-radius: 12px; padding: 8px 12px; color: #BFD3D0; font-size: .8rem; background: rgba(255,255,255,0.02); }}
.chip b {{ color: {TEXT}; }}
a.cta, a.cta:hover {{ text-decoration: none !important; }}
.cta {{ background: {CYAN}; color: #03201C !important; font-weight: 700; border-radius: 12px; padding: 9px 16px; font-size: .85rem;
   text-decoration: none; box-shadow: 0 0 22px rgba(34,229,208,0.35); }}
.hero {{ position: relative; overflow: hidden; border-radius: 24px; border: 1px solid #1B403A; padding: 30px 34px; min-height: 210px;
   background: linear-gradient(115deg, #0E2A26 0%, #0B3A35 45%, #0A5A52 100%); box-shadow: 0 20px 60px rgba(0,0,0,0.35); }}
.hero h1 {{ color: {TEXT}; font-size: 2.05rem; font-weight: 800; margin: 0 0 6px 0; letter-spacing: -0.02em; }}
.hero p {{ color: #A9C6C2; font-size: 1rem; margin: 0 0 18px 0; max-width: 620px; }}
.hero .btns a {{ display:inline-block; border: 1px solid rgba(232,243,241,0.25); color: {TEXT}; border-radius: 12px; padding: 8px 14px;
   font-size: .85rem; margin-right: 10px; text-decoration: none; background: rgba(0,0,0,0.12); }}
.hero svg.art {{ position: absolute; right: 18px; top: -8px; height: 240px; }}
.sec {{ display:flex; align-items:end; justify-content: space-between; margin: 26px 0 12px 0; }}
.sec .h {{ color: {TEXT}; font-size: 1.45rem; font-weight: 800; margin: 0; letter-spacing: -0.01em; }}
.sec a, .sec span {{ color: {CYAN}; font-size: .85rem; text-decoration: none; }}
.pills {{ display:flex; gap: 8px; flex-wrap: wrap; margin-bottom: 14px; }}
.pills span {{ border: 1px solid {BORDER}; border-radius: 12px; padding: 8px 14px; color: #BFD3D0; font-size: .82rem; background: rgba(255,255,255,0.02); }}
.pills span.on {{ border-color: rgba(34,229,208,0.55); color: {TEXT}; background: rgba(34,229,208,0.08); }}
.mcard {{ min-height: 345px; position: relative; overflow: hidden; border-radius: 22px; border: 1px solid {BORDER}; padding: 20px 20px 16px 20px;
   background: radial-gradient(120% 90% at 50% 120%, rgba(34,229,208,0.18), transparent 55%), linear-gradient(170deg, #10302B 0%, #0B1D1A 55%, #0A1715 100%); }}
.mcard .top {{ display:flex; align-items:center; gap: 12px; }}
.mcard .ico {{ width: 42px; height: 42px; border-radius: 50%; background: #0A1412; border: 1px solid #1F4A43; display:flex; align-items:center;
   justify-content:center; color: {CYAN}; font-weight: 800; font-size: .8rem; box-shadow: 0 0 14px rgba(34,229,208,0.25); }}
.mcard .t {{ color: {TEXT}; font-weight: 700; font-size: 1.08rem; }}
.mcard .s {{ color: {MUTED}; font-size: .78rem; }}
.mcard .badge {{ margin-left: auto; background: {CYAN}; color: #03201C; font-size: .72rem; font-weight: 700; border-radius: 9px; padding: 3px 10px; }}
.mcard .k {{ color: {MUTED}; font-size: .76rem; margin-top: 16px; }}
.mcard .v {{ color: {TEXT}; font-size: 1.9rem; font-weight: 800; letter-spacing: -0.02em; }}
.mcard .v.up {{ color: {TEXT}; }}
.mcard svg.spark {{ width: 100%; height: 78px; display:block; margin: 2px 0 8px 0; }}
.mcard .row {{ display:grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }}
.mcard .row .k {{ margin: 0; font-size: .7rem; }}
.mcard .row .x {{ color: {TEXT}; font-weight: 700; font-size: .95rem; }}
.mcard .row div:nth-child(3) {{ text-align: right; }}
.tick {{ min-height: 190px; border-radius: 20px; border: 1px solid {BORDER}; padding: 16px 18px; background: linear-gradient(170deg, #0F2A26 0%, #0A1816 100%); }}
.tick .top {{ display:flex; align-items:center; gap: 10px; }}
.tick .ava {{ width: 44px; height: 44px; flex-shrink: 0; border-radius: 50%; background: #0A1412; border: 1px solid #22524A; display:flex; align-items:center; justify-content:center;
   color: {CYAN}; font-weight: 800; font-size: .62rem; }}
.tick .n {{ color: {TEXT}; font-weight: 700; }}
.tick .c {{ color: {MUTED}; font-size: .74rem; }}
.tick .bumn {{ margin-left: auto; font-size: .66rem; color: {CYAN}; border: 1px solid rgba(34,229,208,0.45); border-radius: 7px; padding: 2px 7px; }}
.tick .p {{ color: {TEXT}; font-size: 1.5rem; font-weight: 800; margin-top: 12px; }}
.tick .p small {{ color: {MUTED}; font-size: .72rem; font-weight: 500; margin-left: 6px; }}
.bar3 {{ display:flex; height: 8px; border-radius: 6px; overflow: hidden; margin-top: 8px; background: #0A1412; }}
.legend {{ display:flex; gap: 14px; color: {MUTED}; font-size: .75rem; margin-top: 8px; }}
.legend i {{ display:inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; }}
.wf-svg {{ width: 100%; height: auto; display: block; }}
.wf-wrap {{ border-radius: 22px; border: 1px solid {BORDER}; padding: 18px 18px 8px 18px;
   background: radial-gradient(120% 80% at 50% 120%, rgba(34,229,208,0.10), transparent 60%), linear-gradient(170deg, #0E2522 0%, #0A1715 100%); }}
.stepper {{ display:flex; align-items:flex-start; justify-content:space-between; position: relative; margin: 6px 6px 4px 6px; }}
.stepper:before {{ content:""; position:absolute; left: 20px; right: 20px; top: 19px; height: 2px; background: #1E4A44; }}
.stepper .st {{ position: relative; z-index: 1; display:flex; flex-direction: column; align-items:center; width: 7.6%; }}
.stepper .dot {{ width: 40px; height: 40px; border-radius: 50%; background: #0A1412; border: 2px solid #1E4A44; color: {MUTED};
   display:flex; align-items:center; justify-content:center; font-weight: 800; font-size: .8rem; }}
.stepper .st.done .dot {{ border-color: {CYAN2}; color: {CYAN}; }}
.stepper .st.on .dot {{ background: {CYAN}; border-color: {CYAN}; color: #03201C; box-shadow: 0 0 18px rgba(34,229,208,0.55); }}
.stepper .lab {{ margin-top: 8px; font-size: .7rem; color: {MUTED}; text-align: center; line-height: 1.25; }}
.stepper .st.on .lab {{ color: {TEXT}; font-weight: 700; }}
.phases {{ display:grid; gap: 6px; margin: 0 6px 14px 6px; }}
.phases div {{ text-align:center; font-size: .7rem; letter-spacing: .12em; text-transform: uppercase; color: {CYAN};
   border-bottom: 2px solid rgba(34,229,208,0.35); padding-bottom: 6px; }}
.detail {{ display:grid; grid-template-columns: 1fr 260px; gap: 22px; border-radius: 22px; border: 1px solid rgba(34,229,208,0.35);
   padding: 24px 26px; margin-top: 10px; background: linear-gradient(160deg, #10302B 0%, #0B1D1A 60%); }}
.detail .num {{ color: {CYAN}; font-weight: 800; font-size: .85rem; letter-spacing: .12em; }}
.detail .ttl {{ color: {TEXT}; font-size: 1.5rem; font-weight: 800; margin: 2px 0 14px 0; }}
.detail .g {{ display:grid; grid-template-columns: 90px 1fr; row-gap: 10px; column-gap: 14px; }}
.detail .k {{ color: {CYAN}; font-size: .72rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; padding-top: 3px; }}
.detail .v {{ color: #C3D6D3; font-size: .95rem; line-height: 1.55; }}
.detail .stat {{ border-radius: 18px; border: 1px solid {BORDER}; background: #0A1714; padding: 18px; display:flex; flex-direction:column; justify-content:center; }}
.detail .stat .big {{ color: {TEXT}; font-size: 2.1rem; font-weight: 800; letter-spacing: -0.02em; }}
.detail .stat .sm {{ color: {MUTED}; font-size: .8rem; margin-top: 4px; }}
div[data-testid="stButtonGroup"] button {{ border-radius: 12px !important; border: 1px solid {BORDER} !important; background: rgba(255,255,255,0.02) !important;
   color: #BFD3D0 !important; }}
div[data-testid="stButtonGroup"] button[kind*="Active"], div[data-testid="stButtonGroup"] button[aria-checked="true"],
div[data-testid="stButtonGroup"] button[data-selected="true"] {{ border-color: rgba(34,229,208,0.6) !important; background: rgba(34,229,208,0.12) !important; color: {TEXT} !important; }}
.msr {{ font-family: 'Material Symbols Rounded'; font-weight: normal; font-style: normal; font-size: 24px; line-height: 1;
   display: inline-block; -webkit-font-feature-settings: 'liga'; font-feature-settings: 'liga'; }}
[class*="st-key-card_"] {{ border-radius: 22px; border: 1px solid {BORDER}; padding: 14px 16px 6px 16px;
   background: radial-gradient(120% 90% at 50% 120%, rgba(34,229,208,0.10), transparent 55%), linear-gradient(170deg, #0F2A26 0%, #0A1715 100%); }}
.ptitle .eye {{ color: {CYAN}; font-size: .75rem; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; }}
.ptitle .t {{ color: {TEXT}; font-size: 2rem; font-weight: 800; letter-spacing: -0.02em; margin: 2px 0 4px 0; }}
.ptitle .d {{ color: #9BB5B1; font-size: .98rem; max-width: 900px; margin-bottom: 16px; }}
.kpis {{ display:grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 6px; }}
.kpi2 {{ border-radius: 18px; border: 1px solid {BORDER}; padding: 16px 18px; background: linear-gradient(170deg, #0F2A26 0%, #0A1715 100%); }}
.kpi2 .l {{ color: {MUTED}; font-size: .78rem; }} .kpi2 .v {{ color: {TEXT}; font-size: 1.7rem; font-weight: 800; margin-top: 2px; }}
.kpi2 .s {{ color: {MUTED}; font-size: .74rem; }}
.kpi2.hl {{ background: linear-gradient(135deg, #1BC9B6 0%, {CYAN} 100%); border-color: {CYAN}; }}
.kpi2.hl .l, .kpi2.hl .s {{ color: #0B4A43; }} .kpi2.hl .v {{ color: #03201C; }}
.note {{ color: #9BB5B1; font-size: .88rem; line-height: 1.55; border-left: 3px solid {CYAN}; padding: 4px 0 4px 12px; margin: 6px 0 12px 0; }}
.ngrid {{ display:grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }}
.ncard {{ border-radius: 20px; border: 1px solid {BORDER}; background: #0B1816; overflow: hidden; display:flex; flex-direction: column; }}
.ncard .thumb {{ height: 150px; margin: 12px 12px 0 12px; border-radius: 14px; background-size: cover; background-position: center; position: relative;
   display:flex; align-items:center; justify-content:center; }}
.ncard .thumb .ph {{ color: rgba(232,243,241,0.55); font-weight: 800; font-size: 1.05rem; letter-spacing: .04em; }}
.ncard .tag {{ position:absolute; left: 10px; bottom: 10px; background: rgba(4,14,12,0.85); color: white; font-size: .66rem; font-weight: 800;
   letter-spacing: .08em; padding: 4px 8px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.12); }}
.ncard .lab {{ position:absolute; right: 10px; top: 10px; font-size: .66rem; font-weight: 700; padding: 3px 8px; border-radius: 8px; }}
.ncard .body {{ padding: 12px 14px 14px 14px; display:flex; flex-direction: column; gap: 8px; flex: 1; }}
.ncard .tt {{ color: {TEXT}; font-weight: 700; font-size: .95rem; line-height: 1.35; display: -webkit-box; -webkit-line-clamp: 2;
   -webkit-box-orient: vertical; overflow: hidden; min-height: 2.6em; }}
.ncard .src {{ color: {MUTED}; font-size: .8rem; }}
.ncard .foot {{ display:flex; align-items:center; gap: 8px; border-top: 1px solid {BORDER}; padding-top: 10px; margin-top: auto; }}
.ncard .date {{ font-family: ui-monospace, Menlo, monospace; font-size: .72rem; color: #BFD3D0; border: 1px solid {BORDER}; border-radius: 8px; padding: 3px 7px; }}
.ncard .sent {{ font-size: .7rem; font-weight: 700; border-radius: 8px; padding: 3px 8px; }}
.ncard .open {{ margin-left: auto; color: {CYAN}; font-size: .8rem; text-decoration: none; }}
.ncard details {{ color: #9BB5B1; font-size: .8rem; }} .ncard summary {{ cursor: pointer; color: {MUTED}; }}
.nrow {{ display:grid; grid-template-columns: 70px 1fr 130px 120px 110px 70px; gap: 14px; align-items:center; border: 1px solid {BORDER};
   border-radius: 14px; padding: 8px 12px; margin-bottom: 8px; background: #0B1816; }}
.nrow .th {{ width: 70px; height: 46px; border-radius: 10px; background-size: cover; background-position: center; }}
.nrow .tt {{ color: {TEXT}; font-weight: 600; font-size: .88rem; }} .nrow .m {{ color: {MUTED}; font-size: .8rem; }}
.tools {{ display:grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }}
.tool {{ border-radius: 20px; border: 1px solid {BORDER}; padding: 18px; background: linear-gradient(170deg, #0F2A26 0%, #0A1715 100%); }}
.tool .ic {{ width: 46px; height: 46px; border-radius: 14px; background: rgba(34,229,208,0.10); border: 1px solid rgba(34,229,208,0.35);
   display:flex; align-items:center; justify-content:center; color: {CYAN}; }}
.tool .n {{ color: {TEXT}; font-weight: 700; font-size: 1.05rem; margin-top: 12px; }}
.tool .r {{ color: {CYAN}; font-size: .74rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; margin-top: 2px; }}
.tool .w {{ color: #9BB5B1; font-size: .86rem; margin-top: 8px; line-height: 1.5; }}
.tool .u {{ margin-top: 10px; display:flex; gap: 6px; flex-wrap: wrap; }}
.tool .u span {{ font-size: .7rem; color: #BFD3D0; border: 1px solid {BORDER}; border-radius: 8px; padding: 2px 7px; }}
.tut {{ display:grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 8px; }}
.tut .s {{ border-radius: 18px; border: 1px solid {BORDER}; padding: 14px; background: linear-gradient(170deg, #0F2A26 0%, #0A1715 100%); position: relative; }}
.tut .s .nn {{ position:absolute; right: 12px; top: 10px; color: rgba(34,229,208,0.35); font-weight: 800; font-size: 1.6rem; }}
.tut .s .ic {{ color: {CYAN}; }} .tut .s .h {{ color: {TEXT}; font-weight: 700; margin-top: 8px; font-size: .92rem; }}
.tut .s .d {{ color: #9BB5B1; font-size: .8rem; margin-top: 4px; line-height: 1.45; }}
.answer {{ border-radius: 22px; border: 1px solid {BORDER}; padding: 20px 22px; background: linear-gradient(170deg, #10302B 0%, #0A1715 100%); height: 100%; }}
.answer .q {{ color: {CYAN}; font-size: .75rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; }}
.answer .a {{ font-size: 1.9rem; font-weight: 800; margin: 6px 0 2px 0; }}
.answer .e {{ color: #9BB5B1; font-size: .88rem; line-height: 1.5; }}
.pbar {{ display:flex; align-items:center; gap: 10px; margin-top: 10px; }} .pbar .lb {{ width: 70px; color: #BFD3D0; font-size: .82rem; }}
.pbar .tr {{ flex:1; height: 10px; border-radius: 6px; background: #0A1412; overflow: hidden; }} .pbar .pc {{ width: 44px; text-align: right; color: {TEXT}; font-size: .82rem; font-weight: 700; }}
div[data-testid="stTabs"] button[role="tab"] p {{ font-weight: 600; }}
.info {{ position: relative; height: 0; z-index: 30; }}
.info .i {{ position: absolute; right: 2px; top: 2px; width: 24px; height: 24px; border-radius: 50%; cursor: help;
   border: 1px solid rgba(34,229,208,0.55); background: #0A1714; color: {CYAN}; font-size: .78rem; font-weight: 800;
   display:flex; align-items:center; justify-content:center; font-style: normal; }}
.info .i:hover {{ background: {CYAN}; color: #03201C; box-shadow: 0 0 14px rgba(34,229,208,0.45); }}
.info .tip {{ visibility: hidden; opacity: 0; transition: opacity .15s; position: absolute; right: -2px; top: 32px; width: 340px;
   background: #0B1E1B; border: 1px solid rgba(34,229,208,0.45); border-radius: 14px; padding: 12px 14px; text-align: left;
   color: #C3D6D3; font-size: .82rem; font-weight: 400; line-height: 1.5; box-shadow: 0 14px 40px rgba(0,0,0,0.55); }}
.info .tip, .info .i {{ text-transform: none; letter-spacing: normal; }}
.info .tip b {{ color: {CYAN}; display:block; font-size: .7rem; letter-spacing: .12em; text-transform: uppercase; margin-bottom: 4px; }}
.info .i:hover .tip {{ visibility: visible; opacity: 1; }}
.info.inline {{ display: inline-block; height: auto; vertical-align: middle; margin-left: 8px; width: 24px; height: 24px; }}
.info.inline .i {{ position: relative; right: auto; top: auto; }}
.info.inline .tip {{ left: -10px; right: auto; }}
.tbl {{ border-radius: 16px; border: 1px solid {BORDER}; overflow: hidden; margin: 4px 0 12px 0; background: {PANEL}; }}
.tbl table {{ width: 100%; border-collapse: collapse; font-size: .88rem; }}
.tbl th {{ text-align: right; color: {MUTED}; font-weight: 600; padding: 10px 14px; border-bottom: 1px solid {BORDER}; background: rgba(255,255,255,0.02); }}
.tbl td {{ text-align: right; color: {TEXT}; padding: 9px 14px; border-bottom: 1px solid {BORDER}; }}
.tbl th:first-child, .tbl td:first-child {{ text-align: left; }}
.tbl td.ix {{ color: #BFD3D0; font-weight: 600; }}
.tbl tr:last-child td {{ border-bottom: none; }}
.gap {{ height: 14px; }}
.pair {{ display:grid; grid-template-columns: 1fr 1fr; gap: 1rem; align-items: stretch; margin-bottom: 1rem; }}
.pair .answer {{ height: 100%; box-sizing: border-box; }}
.wlegend {{ display:flex; justify-content:space-between; color: {MUTED}; font-size: .72rem; margin: 10px 0 6px 0; padding-left: 130px; }}
.wrow {{ display:grid; grid-template-columns: 120px 1fr 1fr; gap: 0 10px; align-items:center; height: 22px; }}
.wrow .wl {{ color: #BFD3D0; font-size: .8rem; text-align: right; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.wrow .wneg {{ display:flex; justify-content:flex-end; border-right: 1px solid {BORDER}; height: 100%; align-items:center; }}
.wrow .wpos {{ display:flex; justify-content:flex-start; height: 100%; align-items:center; margin-left: -10px; }}
.wrow i {{ display:block; height: 14px; border-radius: 4px; }}
.wrow .wneg i {{ background: #5F7B77; }} .wrow .wpos i {{ background: {CYAN}; }}
a.tlink, a.tlink:hover {{ text-decoration: none !important; }}
a.tlink .tick {{ transition: all .15s; }}
a.tlink:hover .tick {{ border-color: rgba(34,229,208,0.55); box-shadow: 0 0 22px rgba(34,229,208,0.12); transform: translateY(-2px); }}
.cloud {{ border-radius: 16px; background: #091512; padding: 6px; margin-bottom: 10px; }}
.cloud img {{ width: 100%; display:block; }}
.cloud .t {{ color: {TEXT}; font-weight: 700; font-size: 1rem; margin: 4px 6px 6px 6px; }}
.fetched {{ border-radius: 18px; border: 1px solid rgba(34,229,208,0.35); padding: 14px 18px; margin: 6px 0 14px 0;
   background: linear-gradient(160deg, #10302B 0%, #0B1D1A 70%); }}
.fetched .q {{ color: {CYAN}; font-size: .72rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; }}
.fetched .h {{ color: {TEXT}; font-weight: 700; font-size: 1.05rem; margin-top: 4px; }}
.fetched .m {{ color: {MUTED}; font-size: .8rem; margin-top: 2px; }}
div[data-testid="stTabs"] button[aria-selected="true"] p {{ color: {CYAN}; }}
</style>
""", unsafe_allow_html=True)

LIGHT_CSS = f"""
<style>
.stApp, .stApp label, [data-testid="stWidgetLabel"] p, [data-testid="stExpander"] p, [data-testid="stExpander"] summary span,
[data-testid="stMarkdownContainer"] li, [data-testid="stCaptionContainer"] {{ color: #0B2420; }}
header[data-testid="stHeader"] *, [data-testid="stToolbar"] * {{ color: #0B2420 !important; }}
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div, [data-baseweb="base-input"] {{
   background: #FFFFFF !important; border-color: #D6E6E3 !important; }}
input, textarea {{ background: #FFFFFF !important; border-color: transparent !important; }}
[data-testid="stSelectbox"] div[class], [data-testid="stNumberInputContainer"], [data-testid="stTextInputRootElement"],
[data-testid="stTextAreaRootElement"], [data-testid="stTextArea"] div[class] {{ background-color: #FFFFFF !important; border-color: #D6E6E3 !important; }}
[data-testid="stSelectbox"] svg, [data-testid="stNumberInput"] svg {{ fill: #3D5652 !important; color: #3D5652 !important; }}
[role="listbox"], [role="listbox"] *, [role="option"] {{ background-color: #FFFFFF !important; color: #0B2420 !important; }}
[role="option"]:hover, [role="option"][aria-selected="true"] {{ background-color: #E6F8F5 !important; }}
input, textarea, [data-baseweb="select"] div {{ color: #0B2420 !important; -webkit-text-fill-color: #0B2420 !important; }}
input::placeholder, textarea::placeholder {{ color: #8CA29E !important; -webkit-text-fill-color: #8CA29E !important; }}
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [data-baseweb="menu"] {{ background: #FFFFFF !important; color: #0B2420 !important; }}
[data-baseweb="popover"] li:hover {{ background: #E6F8F5 !important; }}
[data-testid="stNumberInput"] button {{ background: #F1F7F6 !important; color: #0B2420 !important; border-color: #D6E6E3 !important; }}
[data-testid="stExpander"] details {{ background: #FFFFFF; border-color: #D6E6E3; }}
[role="tab"] p {{ color: #3D5652; }}
[data-baseweb="tab-border"] {{ background: #D6E6E3 !important; }}
.stButton button[kind="primary"], .stButton button[data-testid="stBaseButton-primary"] {{ background: #0EA595 !important;
   border-color: #0EA595 !important; color: #FFFFFF !important; }}
.stButton button[kind="primary"] p {{ color: #FFFFFF !important; }}
div[data-testid="stButtonGroup"] button p, section[data-testid="stSidebar"] .stButton button p {{ color: #0B2420; }}
[data-testid="stSpinner"] * {{ color: #0B2420 !important; }}
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{ color: #0B2420; }}
section[data-testid="stSidebar"] .stButton button[kind="primary"] {{ background: rgba(14,165,149,0.12) !important; border-color: rgba(14,165,149,0.45) !important; }}
section[data-testid="stSidebar"] .stButton button[kind="primary"] p, section[data-testid="stSidebar"] .stButton button[kind="primary"] span {{ color: #0B7F73 !important; }}
.navgrp {{ color: #6B827E; }}
.hero {{ box-shadow: 0 20px 50px rgba(14,165,149,0.12); }}
</style>
"""

if is_light():
    st.markdown(LIGHT_CSS, unsafe_allow_html=True)



# ------------------------------------------------------------------ compatibility helpers (older / newer Streamlit)
def btn(label, **kw):
    try:
        return st.button(label, width="stretch", **kw)
    except TypeError:
        return st.button(label, use_container_width=True, **kw)


def section_tabs(labels, key):
    """Tab-like switch. Unlike st.tabs, only the selected section is computed and sent to the browser."""
    if hasattr(st, "segmented_control"):
        choice = st.segmented_control("Section", labels, default=labels[0], key=key, label_visibility="collapsed") or labels[0]
    else:
        choice = st.radio("Section", labels, horizontal=True, key=key, label_visibility="collapsed")
    return labels.index(choice)


def info_html(text, inline=False):
    """Small (i) icon; hovering it shows what the chart means."""
    return (f'<div class="info{" inline" if inline else ""}"><div class="i">i<div class="tip"><b>What this means</b>{text}</div></div></div>')


def plot(fig, info=None):
    if info:
        st.markdown(info_html(info), unsafe_allow_html=True)
    if is_light():  # swap every chart colour for its light partner
        fig = go.Figure(json.loads(themed(fig.to_json())))
        fig.update_layout(template="plotly_white", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          hoverlabel=dict(bgcolor="#FFFFFF", font_color="#0B2420", bordercolor="#D6E6E3"))
        try:
            fig.update_layout(title_font_weight=700)
        except ValueError:  # older Plotly: no font weight
            fig.update_layout(title_font_family="Plus Jakarta Sans ExtraBold, Plus Jakarta Sans, sans-serif")
    # light mode: use our own chart colours instead of Streamlit's (dark) chart theme
    kw = {"config": {"displayModeBar": False}, **({"theme": None} if is_light() else {})}
    try:
        st.plotly_chart(fig, width="stretch", **kw)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, **kw)


def table(df_, fmt=None, index=True):
    """Small HTML table in the dashboard style."""
    fmt = fmt or {}
    head = ("<th></th>" if index else "") + "".join(f"<th>{c}</th>" for c in df_.columns)
    rows = "".join("<tr>" + (f"<td class='ix'>{ix}</td>" if index else "") +
                   "".join(f"<td>{fmt.get(c, '{}').format(v)}</td>" for c, v in r.items()) + "</tr>" for ix, r in df_.iterrows())
    st.markdown(f'<div class="tbl"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>', unsafe_allow_html=True)


def card_box(key):
    try:
        return st.container(key=f"card_{key}")
    except TypeError:
        return st.container()


# ------------------------------------------------------------------ data + models (trained here, so no saved-model version problems)
@st.cache_resource(show_spinner="Loading the data…")
def load():
    art_ = pd.read_csv(ASSETS / "articles.csv.gz", keep_default_na=False, na_values={"url_label": [""]})
    art_["pub_date"] = np.where(art_["pub_date"].astype(str) > CRAWL_END, "unknown", art_["pub_date"])   # crawler dates after the crawl are impossible
    labels_ = pd.read_csv(ASSETS / "sentiment_labels.csv")
    examples_ = pd.read_csv(ASSETS / "examples.csv")
    res_ = json.loads((ASSETS / "results.json").read_text())
    return art_, labels_, examples_, res_


CRAWL_END = "2026-08-05"


@st.cache_resource(show_spinner=False)
def realcase():
    """Unseen articles of the second crawl with the answers of Stage 1-3 (exported by notebook 05)."""
    a_ = pd.read_csv(ASSETS / "realcase_articles.csv.gz", keep_default_na=False, na_values={"url_label": [""]})
    a_["is_market"] = a_["is_market"].astype(str).str.lower().eq("true")
    return a_, json.loads((ASSETS / "realcase_results.json").read_text())


@st.cache_resource(show_spinner="Training the two models (only the first time)…")
def train():
    art_, labels_, thr = art_raw, labels, THR
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline, FeatureUnion
    # Stage 1: market news filter (best model of notebook 01)
    lab_ = art_[art_["url_label"].notna()]
    market = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_df=0.9, sublinear_tf=True)),
                       ("clf", LogisticRegression(class_weight="balanced", max_iter=2000, C=5))])
    market.fit(lab_["text_market"], lab_["url_label"].astype(int))
    prob = market.predict_proba(art_["text_market"])[:, 1]
    is_mk = np.where(art_["url_label"].notna(), art_["url_label"] == 1, prob >= thr)
    # Stage 2: hybrid sentiment model (best model of notebook 02)
    sent = Pipeline([("features", FeatureUnion([("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
                                                ("lexicon", tu.LexiconFeatures())])),
                     ("clf", LogisticRegression(class_weight="balanced", max_iter=3000, C=5))])
    sent.fit([tu.sentiment_text(t, l) for t, l in zip(labels_["title"], labels_["lead"])], labels_["label"])
    out = art_.drop(columns=["text_market"]).copy()
    out["prob_market"], out["is_market"] = prob, is_mk
    texts = [tu.sentiment_text(t, l) for t, l in zip(out["title"], out["lead"])]
    pred = pd.Series(sent.predict(texts), index=out.index)
    human = dict(zip(labels_["id"], labels_["label"]))
    id12 = out["es_id"].astype(str).str[:12]
    out["sentiment"] = np.where(out["is_market"], [human.get(i, pr) for i, pr in zip(id12, pred)], "")
    out["sentiment_source"] = np.where(out["is_market"] & id12.isin(human), "human", np.where(out["is_market"], "model", ""))
    return market, sent, out


art_raw, labels, examples, R = load()
S1, S2, EDA = R["stage1"], R["stage2"], R["eda"]
THR = R["market_threshold"]


@st.cache_resource(show_spinner=False)
def articles():
    """Every article with its Stage 1-3 answers. Uses the answers saved by notebook 04 (fast start, no training);
    falls back to training the models here if that file is missing."""
    p_ = ASSETS / "predictions.csv.gz"
    if p_.exists():
        pr_ = pd.read_csv(p_, keep_default_na=False)
        if len(pr_) == len(art_raw) and (pr_["es_id"].astype(str).values == art_raw["es_id"].astype(str).values).all():
            out = art_raw.drop(columns=["text_market"]).copy()
            for c in ["prob_market", "is_market", "sentiment", "sentiment_source", "topic"]:
                out[c] = pr_[c].values
            out["is_market"] = out["is_market"].astype(str).str.lower().eq("true")
            return out
    return train()[2]


def models():
    """The two trained models, only built when a page really needs them (Test News, word charts)."""
    m_, s_, _ = train()
    return m_, s_


art = articles()
mk = art[art["is_market"]]

# ------------------------------------------------------------------ sidebar navigation (+ links via ?page=…)
NAV = [("OVERVIEW", [("Overview", ":material/space_dashboard:"), ("Workflow", ":material/account_tree:")]),
       ("TRAINING", [("Data Source", ":material/database:"), ("EDA", ":material/query_stats:"),
                     ("Model Results", ":material/leaderboard:"), ("Tools", ":material/build:")]),
       ("REAL CASE", [("Unseen Data", ":material/travel_explore:"), ("New-Data Check", ":material/verified:"),
                      ("Market Map", ":material/hub:"), ("Stock Profile", ":material/candlestick_chart:")]),
       ("TRY IT", [("Test News", ":material/fact_check:")])]
PAGES = [p_ for _, items in NAV for p_ in items]
NAMES = [n for n, _ in PAGES]
if "page" not in st.session_state:
    st.session_state.page = "Overview"
qp = st.query_params.get("page")
if qp in NAMES and st.session_state.get("_qp") != qp:
    st.session_state.page, st.session_state["_qp"] = qp, qp
with st.sidebar:
    st.markdown(f'<div class="brand"><img src="data:image/svg+xml;base64,{LOGO}"/><div><div class="name">Market<span>Pulse</span></div>'
                f'<div class="tag">Market News Intelligence</div></div></div>', unsafe_allow_html=True)
    for group, items in NAV:
        st.markdown(f'<div class="navgrp">{group}</div>', unsafe_allow_html=True)
        for name, icon in items:
            if btn(name, icon=icon, key=f"nav_{name}", type="primary" if st.session_state.page == name else "secondary"):
                st.session_state.page = name
                st.query_params.clear()
                st.session_state["_qp"] = None
                st.rerun()
    st.markdown('<div style="height:22px"></div>', unsafe_allow_html=True)
    st.toggle(":material/light_mode: Light mode", key="light_mode")


def link(page, text, cls=""):
    return f'<a class="{cls}" href="?page={page.replace(" ", "+")}" target="_self">{text}</a>'


# ------------------------------------------------------------------ helpers
def spark_svg(values, color=CYAN, w=300, h=78, area=True):
    """Smooth sparkline as inline SVG."""
    v = np.asarray(values, float)
    x = np.linspace(4, w - 4, len(v))
    y = h - 8 - (v - v.min()) / (np.ptp(v) or 1) * (h - 22)
    pts = " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(x, y))
    d = f"M{x[0]:.1f},{y[0]:.1f} " + " ".join(
        f"C{(x[i-1]+x[i])/2:.1f},{y[i-1]:.1f} {(x[i-1]+x[i])/2:.1f},{y[i]:.1f} {x[i]:.1f},{y[i]:.1f}" for i in range(1, len(x)))
    fill = (f'<path d="{d} L{x[-1]:.1f},{h} L{x[0]:.1f},{h} Z" fill="url(#gf)" opacity="0.9"/>' if area else "")
    return (f'<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none"><defs><linearGradient id="gf" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{color}" stop-opacity="0.35"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
            f'{fill}<path d="{d}" fill="none" stroke="{color}" stroke-width="2.2"/>'
            f'<circle cx="{x[-1]:.1f}" cy="{y[-1]:.1f}" r="3.5" fill="{color}"/></svg>')


def seg_svg(counts, w=300, h=78):
    """Three rounded segments (positive / neutral / negative) sized by count."""
    tot = sum(counts.values()); x = 0; out = []
    for k in ["positive", "neutral", "negative"]:
        ww = counts[k] / tot * (w - 8)
        out.append(f'<rect x="{x:.1f}" y="26" width="{max(ww-4,2):.1f}" height="26" rx="8" fill="{SENT[k]}"/>')
        x += ww + 4
    return f'<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none">{"".join(out)}</svg>'


def bars_svg(values, labels_hl, w=300, h=78):
    """Mini bar chart; highlighted bars in cyan."""
    v = np.asarray(values, float)
    n, gap = len(v), 8
    bw = (w - gap * (n + 1)) / n
    lo = v.min() * 0.97
    out = []
    for i, (val, hl) in enumerate(zip(v, labels_hl)):
        bh = 10 + (val - lo) / ((v.max() - lo) or 1) * (h - 24)
        x = gap + i * (bw + gap)
        col = CYAN if hl else "#1E4A44"
        out.append(f'<rect x="{x:.1f}" y="{h-bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="5" fill="{col}"/>')
    return f'<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none">{"".join(out)}</svg>'


HERO_ART = f"""
<svg class="art" viewBox="0 0 360 260" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0.45"/></linearGradient>
    <radialGradient id="coin" cx="0.4" cy="0.35" r="0.75"><stop offset="0" stop-color="#7CFFF1"/><stop offset="0.55" stop-color="{CYAN}"/>
      <stop offset="1" stop-color="#0B6F66"/></radialGradient>
    <filter id="glow"><feGaussianBlur stdDeviation="6"/></filter>
  </defs>
  <polygon points="150,0 300,0 262,190 196,190" fill="url(#beam)" opacity="0.55"/>
  <g opacity="0.95">
    <rect x="160" y="22" width="58" height="40" rx="7" fill="#0E3A35" stroke="{CYAN}" stroke-opacity="0.7" transform="rotate(-14 189 42)"/>
    <rect x="168" y="32" width="34" height="4" rx="2" fill="{CYAN}" opacity="0.8" transform="rotate(-14 189 42)"/>
    <rect x="168" y="42" width="24" height="4" rx="2" fill="{CYAN}" opacity="0.5" transform="rotate(-14 189 42)"/>
    <rect x="236" y="56" width="50" height="34" rx="7" fill="#0E3A35" stroke="{CYAN}" stroke-opacity="0.7" transform="rotate(12 261 73)"/>
    <rect x="243" y="64" width="30" height="4" rx="2" fill="{CYAN}" opacity="0.8" transform="rotate(12 261 73)"/>
    <rect x="243" y="73" width="20" height="4" rx="2" fill="{CYAN}" opacity="0.5" transform="rotate(12 261 73)"/>
    <rect x="196" y="96" width="44" height="30" rx="6" fill="#0E3A35" stroke="{CYAN}" stroke-opacity="0.7" transform="rotate(-6 218 111)"/>
    <rect x="202" y="104" width="26" height="4" rx="2" fill="{CYAN}" opacity="0.8" transform="rotate(-6 218 111)"/>
  </g>
  <ellipse cx="229" cy="214" rx="64" ry="22" fill="{CYAN}" opacity="0.35" filter="url(#glow)"/>
  <ellipse cx="229" cy="206" rx="58" ry="20" fill="#0B5E56"/>
  <ellipse cx="229" cy="198" rx="58" ry="20" fill="url(#coin)"/>
  <polyline points="190,198 208,198 216,186 226,208 236,190 244,198 266,198" fill="none" stroke="#043A34" stroke-width="5"
     stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""


def topbar():
    st.markdown(f"""
    <div class="topbar">
      <div class="who"><div class="avatar">D</div><div><div class="n">Dahya<small>Batch 26</small></div>
        <div class="h">Data Scientist · portfolio project</div></div></div>
      <div class="chips"><div class="chip">Filter model <b>TF-IDF + LR</b></div><div class="chip">Threshold <b>{THR:.2f}</b></div>
        <div class="chip">Sentiment <b>Hybrid LR</b></div>{link("Test News", "Test an article", "cta")}</div>
    </div>""", unsafe_allow_html=True)


# ================================================================== OVERVIEW
def page_overview():
    topbar()
    st.markdown(f"""
    <div class="hero">{HERO_ART}
      <h1>Read the market from the news</h1>
      <p>MarketPulse scans Indonesian news, keeps only the articles that move the market, and tells you whether each one is
         good or bad news for investors.</p>
      <div class="btns">{link("Workflow", "How it works")}{link("Data Source", "Browse the news data")}</div>
    </div>""", unsafe_allow_html=True)

    st.markdown(f'<div class="sec"><div class="h">Model highlights{info_html("A one-glance summary of the project. Card 1: how well the market news filter works on 333 locked test articles (the small bars are the 6 models; cyan is the best). Card 2: how well the sentiment model works (the bars are the 5 sentiment methods). Card 3: the result of running both models on all the news: how many market articles were found and how many were positive, neutral or negative.", True)}</div>{link("Model Results", "See all results")}</div>',
                unsafe_allow_html=True)

    test = pd.DataFrame(S1["test"], index=S1["test_columns"]).T.sort_values("f1")
    cvs = pd.DataFrame(S2["cv"]).set_index("model").sort_values("macro_f1")
    pos_share = (mk["sentiment"] == "positive").mean()
    c1, c2, c3 = st.columns(3, gap="medium")
    c1.markdown(f"""
      <div class="mcard"><div class="top"><div class="ico">S1</div><div><div class="t">Market news filter</div>
        <div class="s">TF-IDF + Logistic Regression</div></div><div class="badge">Best</div></div>
        <div class="k">Test F1 · 333 locked test articles</div><div class="v">0.905</div>
        {bars_svg(test["f1"].values, [i == "TF-IDF + Logistic Regression" for i in test.index])}
        <div class="row"><div><div class="k">Precision</div><div class="x">0.916</div></div>
          <div><div class="k">Recall @0.40</div><div class="x">0.91</div></div>
          <div><div class="k">PR-AUC</div><div class="x">0.958</div></div></div></div>""", unsafe_allow_html=True)
    c2.markdown(f"""
      <div class="mcard"><div class="top"><div class="ico">S2</div><div><div class="t">Sentiment model</div>
        <div class="s">TF-IDF + finance lexicon + LR</div></div><div class="badge">Hybrid</div></div>
        <div class="k">Macro F1 · repeated 5-fold CV</div><div class="v">{cvs.loc[S2['best'], 'macro_f1']:.3f}</div>
        {bars_svg(cvs["macro_f1"].values, [i == S2['best'] for i in cvs.index])}
        <div class="row"><div><div class="k">Keyword rules</div><div class="x">{cvs.loc['Keyword rules (baseline)', 'macro_f1']:.3f}</div></div>
          <div><div class="k">Accuracy</div><div class="x">{cvs.loc[S2['best'], 'accuracy']:.3f}</div></div>
          <div><div class="k">Labels</div><div class="x">{S2['n_labels']}</div></div></div></div>""", unsafe_allow_html=True)
    tk = pd.DataFrame(S2["top_tickers"])
    c3.markdown(f"""
      <div class="mcard"><div class="top"><div class="ico">MP</div><div><div class="t">Market mood</div>
        <div class="s">{len(mk):,} market articles found</div></div><div class="badge">Pipeline</div></div>
        <div class="k">Positive market news</div><div class="v">{pos_share:.0%}</div>
        {seg_svg(mk['sentiment'].value_counts().to_dict())}
        <div class="row"><div><div class="k">Positive</div><div class="x">{(mk['sentiment']=='positive').sum()}</div></div>
          <div><div class="k">Neutral</div><div class="x">{(mk['sentiment']=='neutral').sum()}</div></div>
          <div><div class="k">Negative</div><div class="x">{(mk['sentiment']=='negative').sum()}</div></div></div></div>""",
                unsafe_allow_html=True)

    st.markdown(f'<div class="sec"><div class="h">Trending stocks in the news{info_html("The stock codes that appear in the most market articles. A code is found when the text says PT ... Tbk (XXXX). The percentage is the share of those articles that are positive; the bar shows positive, neutral and negative. Company names and the BUMN badge were added by hand. Click a card to open the Stock Profile.", True)}</div>{link("Market Map", "Open the Market Map →")}</div>', unsafe_allow_html=True)
    names = {"BBCA": "Bank Central Asia", "ANTM": "Aneka Tambang", "BMRI": "Bank Mandiri", "BBRI": "Bank Rakyat Indonesia",
             "TLKM": "Telkom Indonesia", "MDKA": "Merdeka Copper Gold", "BBNI": "Bank Negara Indonesia", "MAPI": "Mitra Adiperkasa"}
    bumn = {"ANTM", "BMRI", "BBRI", "TLKM", "BBNI"}
    cols = st.columns(4, gap="medium")
    for col, (_, r) in zip(cols * 2, tk.head(8).iterrows()):
        tot = r["total"]
        seg = "".join(f'<div style="width:{r[s]/tot*100:.1f}%;background:{SENT[s]}"></div>' for s in ["positive", "neutral", "negative"])
        col.markdown(f"""
          <a class="tlink" href="?page=Stock+Profile&stock={r['ticker']}" target="_self"><div class="tick" style="margin-bottom:14px"><div class="top"><div class="ava">{r['ticker']}</div><div>
            <div class="n">{r['ticker']}</div><div class="c">{names.get(r['ticker'], '')}</div></div>
            {'<div class="bumn">BUMN</div>' if r['ticker'] in bumn else ''}</div>
            <div class="p">{r['positive']/tot:.0%}<small>positive · {int(tot)} articles</small></div>
            <div class="bar3">{seg}</div></div></a>""", unsafe_allow_html=True)
    st.markdown(f'<div class="legend"><span><i style="background:{SENT["positive"]}"></i>positive</span>'
                f'<span><i style="background:{SENT["neutral"]}"></i>neutral</span><span><i style="background:{SENT["negative"]}"></i>negative</span></div>',
                unsafe_allow_html=True)


# ================================================================== WORKFLOW
PHASES = ["Data", "Stage 1 · Market filter", "Stage 2 · Sentiment", "Stage 3 · Market map", "Dashboard"]
# (phase, short name, title, what, method, why, result, result note, how to say it)
STEPS = [
    # ---------------------------------------------------------------- DATA
    ("Data", "Crawl news", "Collect the news",
     "Open the front pages of five Indonesian news portals, open every article link and save the title, text, date and link.",
     "Selenium (opens pages like a real browser) · BeautifulSoup (reads the HTML) · Elasticsearch (stores each article) · Excel export",
     "A real news feed is exactly what an investor or analyst faces every day.", "5,000", "articles from 5 outlets",
     "I crawled 5,000 real articles from five Indonesian news portals with Selenium and BeautifulSoup."),
    ("Data", "EDA", "Look at the data first",
     "Check the data with charts before any modelling: missing values, duplicates, articles per outlet, dates and article length.",
     "pandas · bar charts · histograms · box plots",
     "Find quality problems early instead of building a model on broken data.", "27.7%", "of the rows are duplicates",
     "Before modelling I explored the data and found that more than a quarter of the rows were duplicates."),
    ("Data", "Cleaning", "Clean the data",
     "Remove duplicate articles and website text that is not news, such as 'Baca Juga', 'Bisnis.com, JAKARTA —' or copyright lines.",
     "drop_duplicates · regular expressions",
     "Duplicates make test scores look too good; website signatures let a model guess the website instead of the topic.",
     "3,616", "unique, clean articles",
     "I removed 1,384 duplicates and all website signatures, so 3,616 clean articles remain."),
    # ---------------------------------------------------------------- STAGE 1
    ("Stage 1 · Market filter", "URL labels", "Create labels from the website section",
     "Articles from market sections (e.g. market.bisnis.com, finance.detik.com) get label 1, articles from clearly different sections "
     "(sport, entertainment) get label 0. Mixed sections stay unlabeled.",
     "Weak supervision: rules on the section part of each link",
     "Editors already sorted every article, so we reuse their decision instead of labeling thousands of articles by hand. "
     "The URL is only used for the answer key: the model never sees it.",
     "1,662", "labeled articles · 25.5% market",
     "The labels come from the website section; this is called weak supervision. The model itself only reads the text."),
    ("Stage 1 · Market filter", "Text prep", "Prepare the text",
     "Join title and content, make everything lowercase, keep only letters and remove very common words (yang, dan, di …) and outlet names.",
     "Regular expressions · Indonesian stopword list",
     "The model should learn topic words such as saham or harga, not noise or the name of the website.",
     "3,616", "texts ready for the model",
     "Every article becomes one clean text: title plus content, lowercase, without stopwords and outlet names."),
    ("Stage 1 · Market filter", "Split 80/20", "Train / test split",
     "Lock away 20% of the labeled articles as a final exam. The models never see them while learning.",
     "Stratified split 80 / 20 (same share of market news in both parts)",
     "Testing on articles the model already studied would say nothing about new news.", "1,329 / 333", "training / test articles",
     "I locked 20% of the data away as a final exam, so the test is fair."),
    ("Stage 1 · Market filter", "Features", "Turn text into numbers",
     "Represent every article in two ways: TF-IDF word weights, and IndoBERT embeddings (768 numbers per article).",
     "TfidfVectorizer (1–2 word phrases) · IndoBERT frozen, not fine-tuned (mean pooling of the first 256 tokens)",
     "Compare a classic and a deep-learning way of reading text with the same models.", "2", "feature sets",
     "A model only reads numbers, so I turned the text into numbers in two ways: TF-IDF and IndoBERT."),
    ("Stage 1 · Market filter", "6 models", "Train and compare 6 models",
     "Train Naive Bayes, Logistic Regression and XGBoost on both feature sets: 6 combinations.",
     "5-fold cross-validation on the training set only",
     "A fair and stable comparison that never touches the test set.", "0.901", "best CV F1 · TF-IDF + LR",
     "I compared six models with cross-validation; TF-IDF with Logistic Regression was the best."),
    ("Stage 1 · Market filter", "Threshold", "Choose the threshold",
     "The model gives a probability. Choose the cut-off from which we say 'market news' so that at least 90% of market news is found.",
     "Precision–recall curve on out-of-fold predictions of the training set (the test set is not used)",
     "For an investor, missing market news is worse than one false alarm.", "0.40", "threshold (default is 0.50)",
     "I lowered the threshold to 0.40 so the model misses less market news; I chose it on training data only."),
    ("Stage 1 · Market filter", "Final test", "The final exam",
     "Every model predicts the 333 locked test articles once.",
     "Precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix",
     "Shows performance on news the model has never seen. CV ≈ test means no overfitting.", "0.905", "test F1 · TF-IDF + LR",
     "On 333 locked test articles the best model reaches F1 0.905, almost the same as in cross-validation, so it does not overfit."),
    ("Stage 1 · Market filter", "Per outlet", "Check every outlet",
     "Look at the test results inside each news outlet separately.",
     "Recall and precision per outlet",
     "Shows whether the model learned the topic or only the style of a website.", "0.73", "recall inside Detik",
     "The model is weaker inside Detik; that is the honest limitation of using URL labels."),
    ("Stage 1 · Market filter", "Predict", "Use the model on unlabeled news",
     "Re-train the best model on all 1,662 labeled articles and predict the 1,954 articles without a label.",
     "TF-IDF + Logistic Regression · threshold 0.40",
     "This is the real use: finding market news that nobody labeled.", "967", "market articles (423 labeled + 544 found)",
     "The model found 544 extra market articles, so Stage 2 has 967 market articles to analyse."),
    # ---------------------------------------------------------------- STAGE 2
    ("Stage 2 · Sentiment", "Pick 300", "Pick 300 market headlines",
     "Take 300 of the market articles that have a URL label (headline + first paragraph) for manual labeling.",
     "Sample stratified by outlet from the 423 URL-labeled market articles (about 71% of each outlet)",
     "There were no sentiment labels at all. 300 is enough to train a small model and can be labeled by one person.",
     "300", "market headlines",
     "There were no sentiment labels, so I picked 300 market headlines to label myself."),
    ("Stage 2 · Sentiment", "Labeling", "Label by hand",
     "Label every headline positive, neutral or negative from an investor's point of view, following a written guideline.",
     "Excel with a dropdown and a guideline sheet · a keyword suggestion that was checked and corrected",
     "These labels are the answer key: the model learns from my judgment.", "155 / 80 / 65", "positive / neutral / negative",
     "I labeled the 300 headlines with a written guideline. The model learns from these labels."),
    ("Stage 2 · Sentiment", "Text prep", "Prepare the text",
     "Use only the headline and the first paragraph (up to 400 characters), lowercase, letters only.",
     "Regular expressions",
     "Journalists put the main news in the headline and first paragraph; the rest mixes good and bad details. "
     "Stopwords are kept here, because small words like 'tidak' can change the meaning.",
     "300", "short texts",
     "For sentiment I use only the headline and the first paragraph, because that is where the main news is."),
    ("Stage 2 · Sentiment", "Features", "Two kinds of features",
     "TF-IDF turns the words and word pairs into numbers. A finance word list adds 8 numbers: positive signals, negative signals, "
     "positive minus negative, 'more positive?' and 'more negative?' for the whole text, plus positive, negative and their difference "
     "for the headline alone. The word list first looks for phrases such as 'laba … melemah' "
     "or 'rekor terburuk' (negative) and 'rugi … menyusut' (positive), and only then counts single words.",
     "TfidfVectorizer + finance word list, joined with FeatureUnion",
     "TF-IDF learns from the data; the word list adds finance knowledge that 300 examples are too few to teach.",
     "12,789", "features (12,781 TF-IDF + 8 word list)",
     "The model gets two kinds of features: TF-IDF from the text and eight numbers from a finance word list."),
    ("Stage 2 · Sentiment", "Baseline", "A simple baseline to beat",
     "Keyword rules without any learning: count positive and negative finance words (headline counts double) and take the larger side.",
     "Rule: 2 × (positive − negative in the headline) + (positive − negative in the first paragraph)",
     "A model is only worth it if it beats the simple solution.", "0.511", "macro F1 · agrees with me 53%",
     "First I built simple keyword rules as a baseline. They agree with my labels only about half of the time."),
    ("Stage 2 · Sentiment", "5 models", "Train and compare 5 methods",
     "Compare keyword rules, TF-IDF + Naive Bayes, TF-IDF + Logistic Regression, TF-IDF + XGBoost and the Hybrid.",
     "Repeated stratified 5-fold cross-validation (5 × 3 = 15 rounds) · macro F1 · class_weight='balanced'",
     "With only 300 labels, repeating the cross-validation gives a stable score. Macro F1 treats the small negative class as equally important.",
     "0.598", "macro F1 · Hybrid (rules 0.511)",
     "I compared five methods; the Hybrid model, TF-IDF plus the finance word list with Logistic Regression, was the best."),
    ("Stage 2 · Sentiment", "Test 80/20", "The final exam for sentiment",
     "Lock away 60 headlines (20%), run cross-validation on the other 240, train on the 240 and predict the 60 once.",
     "Stratified split 80 / 20 · same check as Stage 1",
     "A locked test set is the fair final exam. With only 60 headlines it is small, so one headline more or less moves the score by about "
     "two points; the 15-round cross-validation stays the main number.", "0.609 / 0.523", "CV / test macro F1 · Hybrid",
     "On 60 unseen headlines the Hybrid model is still the best, with 0.523 against 0.472 for the rules; the test set is small, "
     "so cross-validation stays my main number."),
    ("Stage 2 · Sentiment", "Final model", "Train the final model and predict",
     "Train the Hybrid model on all 300 labels and predict the sentiment of every market article. For the 300 labeled ones my label is kept.",
     "Logistic Regression learns one weight for each of the 12,789 features",
     "Uses every label for the final model; the earlier steps already showed how well it works.", "61%", "of market news is positive",
     "The final model gives a sentiment to all 967 market articles: 61% positive, 20% neutral, 19% negative."),
    # ---------------------------------------------------------------- STAGE 3
    ("Stage 3 · Market map", "Topics", "Find the news topics with K-Means",
     "Group the 967 market articles into topics that use similar words, without any label. Try k = 2 … 14 groups and compare them.",
     "TF-IDF (TV-programme words removed) → LSA, 100 dimensions → K-Means · elbow, silhouette and a stability check with 5 random starts",
     "Investors want to know what the market news is about. Clustering is unsupervised learning: it needs no labels at all.",
     "8", "topics · silhouette 0.081 · stability 0.73",
     "Without any labels, K-Means found eight topics in the market news. The silhouette is low because news topics overlap, so I chose k as a "
     "balance between the numbers and topics that can be read clearly."),
    ("Stage 3 · Market map", "Name topics", "Read and name the topics",
     "Read the strongest words and example headlines of each group and give it a name, e.g. 'gram, emas, antam, buyback' = Gold price (Antam).",
     "Average TF-IDF weight per cluster · fixed naming rules in market_map.py",
     "The algorithm only gives numbers; a human has to check that each group makes sense before it is shown.",
     "8", "named topics, from Government & economy (368) to Rupiah (44)",
     "K-Means only gives group numbers, so I read the top words and headlines of every group and named it."),
    ("Stage 3 · Market map", "Network", "Build the stock network",
     "Link two stocks when they appear in the same market article. Measure importance with PageRank and find groups with Louvain.",
     "networkx · co-mention graph · PageRank · Louvain communities",
     "Shows which stocks are at the centre of the news and which stocks are discussed together. It measures attention, not prices.",
     "133", "stocks · 907 links · BMRI is the most central",
     "I linked stocks that appear in the same article. PageRank shows the banks and Telkom at the centre of the news."),
    # ---------------------------------------------------------------- DASHBOARD
    ("Dashboard", "Dashboard", "Put all models in a dashboard",
     "The app loads the answers saved by the notebooks, so it starts in a few seconds, and trains the models only when Test News needs them. "
     "A new article goes through Stage 1 first; market news then gets a sentiment, a topic and its stock codes, which link to the Stock Profile.",
     "Streamlit · Plotly · link reader with requests + BeautifulSoup",
     "A model is only useful when people can use it.", "9", "pages, with live Test News",
     "Finally I put everything in a Streamlit dashboard where anyone can test a news link and explore the market map."),
]

# Detailed sub-flows per step: a list of stages; a stage with several nodes is drawn as parallel branches
SUBFLOWS = [
    [[("Antara", "front page"), ("Detik", "front page"), ("CNBC Indonesia", "front page"), ("Kontan", "front page"), ("Bisnis", "front page")],
     [("Selenium", "open front pages, collect article links")], [("Open each article", "Selenium loads the page")],
     [("BeautifulSoup", "extract title, content, date, link")], [("Elasticsearch", "store each article (es_id)")],
     [("Export to Excel", "data_full.xlsx · 5,000 rows")]],
    [[("data_full.xlsx", "5,000 rows · 5 columns")],
     [("Missing values", "none found"), ("Duplicates", "27.7% of content"), ("Articles per outlet", "Antara & Detik dominate"),
      ("Publication dates", "99% on 4–5 Aug 2026"), ("Article length", "median ≈ 347 words")],
     [("Findings", "remove duplicates, no time features")]],
    [[("5,000 rows", "raw data")], [("Drop duplicates", "same content or link: −1,384 → 3,616")],
     [("Remove images & URLs", "markdown images, links")], [("Remove boilerplate", "Baca Juga, Sumber, Editor, Copyright")],
     [("Remove outlet signatures", "'Bisnis.com, JAKARTA —', KONTAN.CO.ID")], [("Clean text", "title + body")]],
    [[("Clean article", "3,616")], [("Read the link", "domain + first path part")], [("Website section", "e.g. market.bisnis.com")],
     [("Market / finance section", "label 1 · 423 articles"), ("Clearly other topic", "label 0 · 1,239 articles"),
      ("Mixed section", "unlabeled · 1,954")]],
    [[("Title + content", "clean article")], [("Lowercase", "IHSG → ihsg")], [("Letters only", "numbers and symbols removed")],
     [("Remove stopwords", "yang, dan, di, ke …")], [("Text for the model", "e.g. 'ihsg menguat saham bank …'")]],
    [[("Labeled data", "1,662 · 25.5% market")], [("Stratified split", "same market share in both")],
     [("Training set", "1,329 articles · 80%"), ("Test set", "333 articles · locked until the end")]],
    [[("Clean text", "training articles")],
     [("TF-IDF", "word and word-pair weights"), ("IndoBERT (frozen)", "first 256 tokens, mean pooling")],
     [("TF-IDF matrix", "one column per word or pair"), ("Embeddings", "768 numbers per article")]],
    [[("Training set", "1,329 articles")],
     [("TF-IDF + Multinomial NB", "CV F1 0.892"), ("TF-IDF + Logistic Regression", "CV F1 0.901"), ("TF-IDF + XGBoost", "CV F1 0.882"),
      ("IndoBERT + Gaussian NB", "CV F1 0.878"), ("IndoBERT + Logistic Regression", "CV F1 0.881"), ("IndoBERT + XGBoost", "CV F1 0.884")],
     [("5-fold cross-validation", "average of 5 rounds")], [("Best model", "TF-IDF + LR")]],
    [[("Training set", "out-of-fold probabilities")], [("Precision–recall curve", "all possible cut-offs")],
     [("Rule", "keep recall ≥ 90%, best precision")], [("Threshold", "0.397 ≈ 0.40")]],
    [[("Trained models", "fit on all 1,329")], [("Predict the test set", "333 locked test articles")],
     [("Precision · recall · F1", "0.916 · 0.894 · 0.905 at 0.50"), ("With threshold 0.40", "precision 0.91 · recall 0.91"),
      ("Confusion matrix", "76 caught · 9 missed · 7 false alarms")],
     [("CV ≈ test", "0.901 vs 0.905: no overfitting")]],
    [[("Test predictions", "threshold 0.40")], [("Group by outlet", "4 outlets in the test set")],
     [("Bisnis", "recall 0.97"), ("CNBC Indonesia", "recall 0.88"), ("Detik", "recall 0.73 · precision 0.58"), ("Kontan", "recall 0.96")],
     [("Finding", "weaker inside Detik: outlet style")]],
    [[("All labeled", "1,662 articles")], [("Re-train best model", "TF-IDF + LR")], [("Unlabeled articles", "1,954")],
     [("Probability ≥ 0.40", "544 market"), ("Probability < 0.40", "1,410 not market")], [("Market news", "967 = 423 + 544")]],
    [[("Market articles", "URL label 1 · 423")], [("Remove repeated headlines", "419 unique")],
     [("Sample per outlet", "Bisnis 113 · Kontan 67 · CNBC 64 · Detik 56")], [("300 headlines", "labeling file in Excel")]],
    [[("Guideline", "positive · neutral · negative")], [("Keyword suggestion", "shown as a hint")],
     [("My judgment", "check and correct every row")],
     [("Positive", "155 · good for investors"), ("Neutral", "80 · information only"), ("Negative", "65 · bad for investors")]],
    [[("Headline", "e.g. 'Laba BRMS Melemah'")], [("First paragraph", "up to 400 characters")],
     [("Join + lowercase", "headline. paragraph")], [("Letters only", "stopwords kept")], [("Text for the model", "300 short texts")]],
    [[("Short text", "headline + first paragraph")],
     [("TF-IDF", "12,781 word and word-pair columns"), ("Finance word list", "phrases first, then single words")],
     [("TF-IDF numbers", "learned from the 300 labels"), ("8 word-list numbers", "whole text (5) + headline alone (3)")],
     [("Joined features", "12,789 per headline")]],
    [[("Headline + paragraph", "300 labeled")], [("Count finance words", "positive and negative lists")],
     [("Score", "2 × headline + paragraph")],
     [("Score > 0", "positive"), ("Score = 0", "neutral"), ("Score < 0", "negative")], [("Baseline", "macro F1 0.511")]],
    [[("300 labels", "headline + first paragraph")],
     [("Keyword rules", "macro F1 0.511"), ("TF-IDF + Multinomial NB", "0.367"), ("TF-IDF + Logistic Regression", "0.555"),
      ("TF-IDF + XGBoost", "0.368"), ("Hybrid: TF-IDF + word list + LR", "0.598")],
     [("Repeated 5-fold CV", "5 folds × 3 repeats")], [("Best", "Hybrid LR")]],
    [[("300 labels", "155 · 80 · 65")], [("Stratified split", "same class share")],
     [("Training", "240 headlines · 80%"), ("Test", "60 headlines · locked")],
     [("CV on the 240", "Hybrid 0.609"), ("Exam on the 60", "Hybrid 0.523 · rules 0.472")],
     [("Hybrid still best", "small test · negative is weakest")]],
    [[("All 300 labels", "answer key")], [("Train Hybrid LR", "one weight per feature")], [("Market articles", "967")],
     [("Labeled by me", "my label is kept"), ("Not labeled", "model predicts")], [("Sentiment", "593 · 191 · 183")]],
    [[("Market articles", "967")], [("TF-IDF", "TV-programme words removed")], [("LSA", "100 dimensions · 44% variance")],
     [("K-Means k = 2 … 14", "elbow + silhouette"), ("5 random starts", "stability: ARI 0.73")], [("k = 8", "readable topics")]],
    [[("8 clusters", "numbers only")], [("Strongest words", "average TF-IDF per cluster"), ("Example headlines", "3 per cluster")],
     [("Naming rules", "e.g. antam + gram → Gold price")],
     [("8 topics", "Government · Prices · OJK · Earnings · Stock market · Autos · Gold · Rupiah")]],
    [[("Market articles", "967")], [("Stock codes", "136 articles name a stock")], [("Co-mention links", "42 articles with 2+ stocks")],
     [("PageRank", "importance"), ("Louvain", "groups of stocks")], [("Stock network", "133 stocks · 907 links")]],
    [[("All articles", "3,616")], [("Stage 1 filter", "967 market articles")], [("Stage 2 sentiment", "593 · 191 · 183")],
     [("Stage 3 topic", "8 topics"), ("Stock codes", "'Tbk. (ANTM)' → ANTM")], [("Streamlit dashboard", "9 pages · live Test News")]],
]


def _wrap(text, n):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    return lines[:3]


def subflow_svg(stages):
    """Orthogonal (straight-line) flow: stages left to right, parallel nodes stacked with a vertical bus."""
    W, pad, gap = 1180, 6, 44
    n = len(stages)
    nw = min(210, (W - 2 * pad - (n - 1) * gap) / n)
    nh, vg = 66, 10
    tallest = max(len(st_) for st_ in stages)
    H = tallest * nh + (tallest - 1) * vg + 2 * pad + 4
    cy = H / 2
    chars = int(nw / 7.2)
    out = [f'<svg class="wf-svg" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"><defs>'
           f'<marker id="ar2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
           f'<path d="M0,0 L10,5 L0,10 z" fill="{CYAN}"/></marker></defs>']
    centers = []
    for i, st_ in enumerate(stages):
        x = pad + i * (nw + gap)
        k = len(st_)
        top = cy - (k * nh + (k - 1) * vg) / 2
        ys = []
        for j, (title, sub_) in enumerate(st_):
            y = top + j * (nh + vg)
            ys.append(y + nh / 2)
            last = i == n - 1
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{nw:.1f}" height="{nh}" rx="12" fill="{"#123C36" if last else "#0A1714"}" '
                       f'stroke="{CYAN if last else "#24514A"}" stroke-width="1.3"/>')
            tl = _wrap(title, chars)[:2]
            sl = _wrap(sub_, int(chars * 1.15))[:2]
            block = len(tl) * 15 + len(sl) * 13
            ty = y + (nh - block) / 2 + 11
            for m, line in enumerate(tl):
                out.append(f'<text x="{x+nw/2:.1f}" y="{ty+m*15:.1f}" text-anchor="middle" fill="{TEXT}" font-size="12.5" font-weight="700">{line}</text>')
            for m, line in enumerate(sl):
                out.append(f'<text x="{x+nw/2:.1f}" y="{ty+len(tl)*15+1+m*13:.1f}" text-anchor="middle" fill="{MUTED}" font-size="10.5">{line}</text>')
        centers.append((x, ys))
    for i in range(n - 1):
        (xa, ya), (xb, yb) = centers[i], centers[i + 1]
        x1, x2 = xa + nw, xb
        bus = (x1 + x2) / 2
        if len(ya) == len(yb) and len(ya) > 1:
            for a, b in zip(ya, yb):
                out.append(f'<line x1="{x1:.1f}" y1="{a:.1f}" x2="{x2-2:.1f}" y2="{b:.1f}" stroke="{CYAN}" stroke-width="1.6" marker-end="url(#ar2)"/>')
            continue
        for a in ya:
            out.append(f'<line x1="{x1:.1f}" y1="{a:.1f}" x2="{bus:.1f}" y2="{a:.1f}" stroke="{CYAN}" stroke-width="1.6"/>')
        span = ya + yb
        out.append(f'<line x1="{bus:.1f}" y1="{min(span):.1f}" x2="{bus:.1f}" y2="{max(span):.1f}" stroke="{CYAN}" stroke-width="1.6"/>')
        for b in yb:
            out.append(f'<line x1="{bus:.1f}" y1="{b:.1f}" x2="{x2-2:.1f}" y2="{b:.1f}" stroke="{CYAN}" stroke-width="1.6" marker-end="url(#ar2)"/>')
    out.append("</svg>")
    return "".join(out)


def pipeline_svg():
    """Overview of all 21 steps: four straight lanes, every connector horizontal or vertical."""
    W, H = 1260, 700
    nw, nh, gap, x0 = 120, 58, 17, 14
    out = [f'<svg class="wf-svg" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"><defs>'
           f'<marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
           f'<path d="M0,0 L10,5 L0,10 z" fill="{CYAN}"/></marker></defs>']

    def node(x, y, w, h, title, sub, hl=False):
        fill, stroke = ("#123C36", CYAN) if hl else ("#0C1C1A", "#24514A")
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>'
                   f'<text x="{x+w/2}" y="{y+h/2-3}" text-anchor="middle" fill="{TEXT}" font-size="12.5" font-weight="700">{title}</text>'
                   f'<text x="{x+w/2}" y="{y+h/2+14}" text-anchor="middle" fill="{MUTED}" font-size="10.5">{sub}</text>')

    def line(x1, y1, x2, y2, arrow=False, dash=False, color=CYAN):
        out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.8"'
                   f'{" stroke-dasharray=" + chr(34) + "5 4" + chr(34) if dash else ""}{" marker-end=" + chr(34) + "url(#ar)" + chr(34) if arrow else ""}/>')

    def lane(y, label, right=True):
        x_, anchor = (W - x0, "end") if right else (x0, "start")
        out.append(f'<text x="{x_}" y="{y}" text-anchor="{anchor}" fill="{CYAN}" font-size="11" font-weight="700" letter-spacing="2">{label}</text>')

    def row(items, y, first_no, hl_last=False):
        xs = []
        for i, (t, s_) in enumerate(items):
            x = x0 + i * (nw + gap)
            node(x, y, nw, nh, f"{first_no + i:02d} · {t}", s_, hl=hl_last and i == len(items) - 1)
            if i:
                line(x - gap, y + nh / 2, x - 2, y + nh / 2, arrow=True)
            xs.append(x)
        return xs

    sub = {i: STEPS[i] for i in range(len(STEPS))}
    short = [s[1] for s in STEPS]
    y1, y2, y3, y4, y5 = 40, 160, 290, 420, 586
    lane(y1 - 12, "DATA")
    r1 = row([(short[0], "5,000 articles"), (short[1], "quality check"), (short[2], "3,616 unique")], y1, 1)
    lane(y2 - 12, "STAGE 1 · MARKET NEWS FILTER")
    r2 = row([(short[3], "1,662 labeled"), (short[4], "clean text"), (short[5], "1,329 / 333"), (short[6], "TF-IDF · IndoBERT"),
              (short[7], "5-fold CV"), (short[8], "0.40"), (short[9], "F1 0.905"), (short[10], "Detik 0.73"), (short[11], "967 market")],
             y2, 4, hl_last=True)
    lane(y3 - 12, "STAGE 2 · SENTIMENT")
    r3 = row([(short[12], "300 headlines"), (short[13], "155 · 80 · 65"), (short[14], "headline + lead"), (short[15], "TF-IDF + word list"),
              (short[16], "rules 0.511"), (short[17], "Hybrid 0.598"), (short[18], "0.609 / 0.523"), (short[19], "Hybrid LR")],
             y3, 13, hl_last=True)
    # elbow connectors between lanes (down, across, down)
    def elbow(xa, ya, xb, yb):
        mid = (ya + yb) / 2
        line(xa, ya, xa, mid); line(xa, mid, xb, mid); line(xb, mid, xb, yb - 2, arrow=True)
    elbow(r1[2] + nw / 2, y1 + nh, r2[0] + nw / 2, y2)
    elbow(r2[8] + nw / 2, y2 + nh, r3[0] + nw / 2, y3)

    # Stage 3 lane: placed so that step 23 sits right above the 'Topic' node of the last lane
    lane(y4 - 12, "STAGE 3 · MARKET MAP")
    r4 = []
    for i, (t, s_) in enumerate([(short[20], "K-Means · 8 topics"), (short[21], "from top words"), (short[22], "PageRank")]):
        x = x0 + (i + 3) * (nw + gap)
        node(x, y4, nw, nh, f"{21 + i:02d} · {t}", s_, hl=i == 2)
        if i:
            line(x - gap, y4 + nh / 2, x - 2, y4 + nh / 2, arrow=True)
        r4.append(x)
    elbow(r3[7] + nw / 2, y3 + nh, r4[0] + nw / 2, y4)

    lane(y5 - 30, "24 · DASHBOARD · USING THE MODELS ON A NEW ARTICLE", right=False)
    node(x0, y5, nw, nh, "New article", "link or text")
    dx, dy, dw, dh = x0 + nw + 50 + 80, y5 + nh / 2, 160, 90
    line(x0 + nw, dy, dx - dw / 2 - 2, dy, arrow=True)
    out.append(f'<polygon points="{dx},{dy-dh/2} {dx+dw/2},{dy} {dx},{dy+dh/2} {dx-dw/2},{dy}" fill="#0C1C1A" stroke="{CYAN}" stroke-width="1.4"/>'
               f'<text x="{dx}" y="{dy-3}" text-anchor="middle" fill="{TEXT}" font-size="12.5" font-weight="700">Market news?</text>'
               f'<text x="{dx}" y="{dy+14}" text-anchor="middle" fill="{MUTED}" font-size="10.5">Stage 1 · p ≥ 0.40</text>')
    tx = r4[2]                                     # topic node sits right under step 23
    line(dx + dw / 2, dy, tx - 2, dy, arrow=True)
    out.append(f'<text x="{dx + dw/2 + 30}" y="{dy-8}" text-anchor="middle" fill="{CYAN}" font-size="12" font-weight="700">yes</text>')
    node(tx, y5, nw, nh, "Topic · stocks", "Stage 3", hl=True)
    line(r4[2] + nw / 2, y4 + nh, r4[2] + nw / 2, y5 - 2, arrow=True, dash=True)
    sx = r3[7]                                     # sentiment node sits right under step 20
    line(tx + nw, dy, sx - 2, dy, arrow=True)
    node(sx, y5, nw, nh, "Sentiment", "pos / neu / neg", hl=True)
    out.append(f'<line x1="{r3[7] + nw / 2}" y1="{(y3 + nh + y4) / 2}" x2="{r3[7] + nw / 2}" y2="{y5 - 2}" stroke="{CYAN}" stroke-width="1.8" '
               f'stroke-dasharray="5 4" marker-end="url(#ar)"/>')
    xd = sx + nw + gap
    line(sx + nw, dy, xd - 2, dy, arrow=True)
    node(xd, y5, nw, nh, "Dashboard", "per article & stock")
    line(dx, dy + dh / 2, dx, H - 18, dash=True, color=MUTED)
    out.append(f'<text x="{dx+10}" y="{H-20}" fill="{MUTED}" font-size="12"><tspan font-weight="700">no</tspan>  → no topic or sentiment needed</text>')
    out.append(f'<text x="{W-14}" y="{H-20}" text-anchor="end" fill="{MUTED}" font-size="11">dashed line: the trained model is used here</text>')
    out.append("</svg>")
    return "".join(out)


def page_workflow():
    topbar()
    st.markdown('<div class="sec"><div class="h">How MarketPulse was built</div><span>24 steps · 5 phases</span></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="wf-wrap">{pipeline_svg()}</div>', unsafe_allow_html=True)

    st.markdown('<div class="sec"><div class="h">Step by step</div><span>Choose a phase, then a step</span></div>', unsafe_allow_html=True)
    phase = choose("Phase", PHASES, "wf_phase")
    idx = [i for i, s in enumerate(STEPS) if s[0] == phase]
    labels = [f"{i+1:02d} · {STEPS[i][1]}" for i in idx]
    if hasattr(st, "pills"):
        choice = st.pills("Step", labels, default=labels[0], label_visibility="collapsed", key=f"wf_step_{phase}")
    else:  # older Streamlit versions
        choice = st.radio("Step", labels, horizontal=True, label_visibility="collapsed", key=f"wf_step_{phase}")
    k = idx[labels.index(choice)] if choice else idx[0]
    if len(idx) > 1:
        w_ = 100 / len(idx)
        dots = "".join(f'<div class="st {"on" if i == k else "done" if i < k else ""}" style="width:{w_:.1f}%"><div class="dot">{i+1:02d}</div>'
                       f'<div class="lab">{STEPS[i][1]}</div></div>' for i in idx)
        st.markdown(f'<div class="stepper">{dots}</div>', unsafe_allow_html=True)
    ph, short, title, what, method, why, big, sm, say = STEPS[k]
    st.markdown(f'<div class="wf-wrap" style="margin-top:12px"><div class="num" style="color:{CYAN};font-weight:800;'
                f'font-size:.8rem;letter-spacing:.12em;margin:2px 0 10px 4px">STEP {k+1:02d} · DETAILED FLOW</div>'
                f'{subflow_svg(SUBFLOWS[k])}</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="detail"><div><div class="num">STEP {k+1:02d} OF {len(STEPS)} · {ph.upper()}</div><div class="ttl">{title}</div>
      <div class="g"><div class="k">What</div><div class="v">{what}</div><div class="k">How</div><div class="v">{method}</div>
      <div class="k">Why</div><div class="v">{why}</div>
      <div class="k">Say it</div><div class="v"><i>“{say}”</i></div></div></div>
      <div class="stat"><div class="sm">Result</div><div class="big">{big}</div><div class="sm">{sm}</div></div></div>""",
                unsafe_allow_html=True)


# ================================================================== shared page pieces
import plotly.graph_objects as go
from plotly.subplots import make_subplots

TEAL_SEQ = [CYAN, "#7C9CFF", "#F5B84B", "#B48CFF", "#FF6B81", "#5F7B77"]


def ptitle(eye, title, desc):
    st.markdown(f'<div class="ptitle"><div class="eye">{eye}</div><div class="t">{title}</div><div class="d">{desc}</div></div>',
                unsafe_allow_html=True)


def kpis(items):
    html = "".join(f'<div class="kpi2 {"hl" if hl else ""}"><div class="l">{l}</div><div class="v">{v}</div><div class="s">{s_}</div></div>'
                   for l, v, s_, hl in items)
    st.markdown(f'<div class="kpis">{html}</div>', unsafe_allow_html=True)


def note(text):
    st.markdown(f'<div class="note">{text}</div>', unsafe_allow_html=True)


def style(fig, h=340, legend=True):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=h, template="plotly_dark",
                      margin=dict(l=10, r=10, t=46, b=70 if legend else 10), font=dict(family="Plus Jakarta Sans, sans-serif", color="#C9DAD7", size=12),
                      title_font=dict(size=15, color=TEXT), showlegend=legend,
                      legend=dict(orientation="h", y=-0.22, yanchor="top", x=0, bgcolor="rgba(0,0,0,0)"))
    fig.update_xaxes(gridcolor="#16302B", zerolinecolor="#1E4A44", linecolor="#16302B")
    fig.update_yaxes(gridcolor="#16302B", zerolinecolor="#1E4A44", linecolor="#16302B")
    return fig


def heat(m, labels, title, h=300):
    m = np.array(m)
    share = m / m.sum(axis=1, keepdims=True)          # colour = share of each actual class, text = count
    fig = go.Figure(go.Heatmap(z=share, x=labels, y=labels, showscale=False, zmin=0, zmax=1,
                               colorscale=[[0, "#0A1714"], [0.5, "#11665D"], [1, "#1FCFBC"]],
                               text=m, texttemplate="%{text}", textfont=dict(size=17, color=TEXT)))
    fig.update_layout(title=title, xaxis_title="Predicted", yaxis_title="Actual", yaxis=dict(autorange="reversed"))
    return style(fig, h, False)


# ================================================================== DATA SOURCE
OUTLET_NAME = {"antaranews": "Antara", "detik": "Detik", "cnbcindonesia": "CNBC Indonesia", "kontan": "Kontan", "bisnis": "Bisnis"}


def label_chip(r):
    if r["url_label"] == 1:
        return f'<span class="lab" style="background:{CYAN};color:#03201C">MARKET</span>'
    if r["url_label"] == 0:
        return '<span class="lab" style="background:#1E3A36;color:#BFD3D0">NOT MARKET</span>'
    if r["is_market"]:
        return f'<span class="lab" style="background:rgba(34,229,208,0.18);color:{CYAN};border:1px solid {CYAN}">MARKET · MODEL</span>'
    return '<span class="lab" style="background:#16201E;color:#8AA3A0">UNLABELED</span>'


def sent_chip(r):
    s_ = r["sentiment"]
    if not s_:
        return ""
    return f'<span class="sent" style="background:{SENT[s_]}22;color:{SENT[s_]};border:1px solid {SENT[s_]}66">{s_}</span>'


def thumb_style(r):
    grad = "linear-gradient(135deg, #0F3A35 0%, #0A1F1C 60%, #0B2A26 100%)"
    if isinstance(r["img"], str) and r["img"].startswith("http"):
        return f"background-image: url('{r['img']}'), {grad};"
    return f"background-image: {grad};"



def nice_day(d):
    return f"{int(d[8:])} Aug 2026" if isinstance(d, str) and d.startswith("2026-08") else "date unknown"


def news_library(d, key, title="News library"):
    """Browsable article cards. Every date is the article's published_at date."""
    st.markdown(f'<div class="sec"><div class="h">{title}</div><span>dates = published_at</span></div>', unsafe_allow_html=True)
    c1, c2, c3, c4, c5, c6 = st.columns([2.2, 1.1, 1.1, 1.4, 1.1, 0.8])
    q = c1.text_input("Search", placeholder="Search title or summary…", label_visibility="collapsed", key=f"{key}_q")
    outlets = ["All outlets"] + [OUTLET_NAME[o] for o in ["antaranews", "detik", "cnbcindonesia", "kontan", "bisnis"]]
    o_sel = c2.selectbox("Outlet", outlets, label_visibility="collapsed", key=f"{key}_o")
    days = sorted(d["pub_date"].astype(str).unique(), key=lambda x: (x == "unknown", x))
    day_sel = c3.selectbox("Published", ["All dates"] + days, label_visibility="collapsed", key=f"{key}_d",
                           format_func=lambda x: x if x == "All dates" else nice_day(x))
    l_sel = c4.selectbox("Label", ["All labels", "Market (URL label)", "Not market (URL label)", "Market (found by model)", "Unlabeled"],
                         label_visibility="collapsed", key=f"{key}_l")
    s_sel = c5.selectbox("Sentiment", ["Any sentiment (predicted)", "positive", "neutral", "negative"], label_visibility="collapsed", key=f"{key}_s")
    view = c6.selectbox("View", ["Grid", "List"], label_visibility="collapsed", key=f"{key}_v")
    if q:
        d = d[d["title"].str.contains(q, case=False, na=False) | d["lead"].astype(str).str.contains(q, case=False, na=False)]
    if o_sel != "All outlets":
        d = d[d["outlet"] == {v: k for k, v in OUTLET_NAME.items()}[o_sel]]
    if day_sel != "All dates":
        d = d[d["pub_date"].astype(str) == day_sel]
    if l_sel == "Market (URL label)":
        d = d[d["url_label"] == 1]
    elif l_sel == "Not market (URL label)":
        d = d[d["url_label"] == 0]
    elif l_sel == "Market (found by model)":
        d = d[d["url_label"].isna() & d["is_market"]]
    elif l_sel == "Unlabeled":
        d = d[d["url_label"].isna()]
    if s_sel != "Any sentiment (predicted)":
        d = d[d["sentiment"] == s_sel]
    d = d.assign(has_img=d["img"].astype(str).str.startswith("http")).sort_values(["pub_date", "has_img"], ascending=[True, False])
    per = 24
    pages_n = max(1, int(np.ceil(len(d) / per)))
    a, b = st.columns([4, 1])
    a.markdown(f'<div style="color:{MUTED};font-family:ui-monospace,monospace;padding-top:8px">{len(d):,} documents</div>', unsafe_allow_html=True)
    pg = b.number_input("Page", 1, pages_n, 1, label_visibility="collapsed", key=f"{key}_p")
    chunk = d.iloc[(pg - 1) * per: pg * per]
    if view == "Grid":
        cards = []
        for _, r in chunk.iterrows():
            ph = "" if r["has_img"] else f'<span class="ph">{OUTLET_NAME.get(r["outlet"], r["outlet"])}</span>'
            cards.append(f'''<div class="ncard"><div class="thumb" style="{thumb_style(r)}">{ph}{label_chip(r)}<span class="tag">NEWS</span></div>
              <div class="body"><div class="tt">{escape_html(str(r["title"]))}</div><div class="src">{r["domain"]}</div>
              <details><summary>Summary</summary>{escape_html(str(r["lead"])[:300])}…</details>
              <div class="foot"><span class="date" title="published_at">{nice_day(r["pub_date"])}</span>{sent_chip(r)}<a class="open" href="{r["link"]}" target="_blank">Open ↗</a></div></div></div>''')
        st.markdown(f'<div class="ngrid">{"".join(cards)}</div>', unsafe_allow_html=True)
    else:
        rows = []
        for _, r in chunk.iterrows():
            rows.append(f'''<div class="nrow"><div class="th" style="{thumb_style(r)}"></div><div><div class="tt">{escape_html(str(r["title"]))}</div>
              <div class="m">{r["domain"]}</div></div><div class="m">{nice_day(r["pub_date"])}</div><div class="m">{"market" if r["is_market"] else "not market"}</div>
              <div>{sent_chip(r)}</div><a class="open" style="color:{CYAN};text-decoration:none" href="{r["link"]}" target="_blank">Open ↗</a></div>''')
        st.markdown("".join(rows), unsafe_allow_html=True)


def page_data_source():
    topbar()
    ptitle("Training data", "Data Source", "The training crawl: 4–5 August 2026, five portals.")
    kpis([("Raw rows", f"{EDA['raw_rows']:,}", "crawled articles", False), ("Unique articles", f"{EDA['unique_rows']:,}",
          f"{EDA['dup_content']:,} duplicates removed", True), ("News portals", "5", "Antara · Detik · CNBC · Kontan · Bisnis", False),
          ("Publication window", "2 days", "4–5 August 2026 (99%)", False)])
    st.markdown('<div class="sec"><div class="h">How the news was collected</div><span>Selenium · BeautifulSoup · Elasticsearch</span></div>',
                unsafe_allow_html=True)
    st.markdown(f'<div class="wf-wrap">{subflow_svg(SUBFLOWS[0])}</div>', unsafe_allow_html=True)

    news_library(art, "lib_train")

    with st.expander("Columns in the raw data and how Stage 1 labels were created"):
        table(pd.DataFrame({"Column": ["content", "title", "link", "published_at", "es_id"],
                            "Type": ["Text", "Text", "URL", "Date", "ID"],
                            "Use": ["Main model input", "Added to the content", "Outlet + Stage 1 label (website section)",
                                    "Not used (almost all on two days)", "Elasticsearch ID; joins labels and predictions"]}), index=False)
        st.markdown("**Label 1 · market news:** market.bisnis.com, finansial.bisnis.com, ekonomi.bisnis.com, investasi / keuangan / finansial / "
                    "industri.kontan.co.id, finance.detik.com, cnbcindonesia.com/market, /research, /syariah  \n"
                    "**Label 0 · not market:** sport, celebrity, lifestyle, food, travel, health, automotive and technology sections, "
                    "news.detik.com and Detik's regional sections, cnbcindonesia.com/lifestyle  \n"
                    "**Unlabeled:** mixed sections such as general Antara news or cnbcindonesia.com/news")


# ================================================================== EDA
FILLER = set("sebesar per sementara satu jadi salah sama langsung melalui melakukan sekitar tahun hari kata ujar jelas "
             "menjadi tersebut juga bahwa pihak hingga masih baru lebih dua tiga kali bagian dapat akan telah sisi lain periode".split())


@st.cache_data
def top_phrases(texts, n=15):
    """Most frequent two-word phrases, without filler words."""
    from sklearn.feature_extraction.text import CountVectorizer
    cv_ = CountVectorizer(ngram_range=(2, 2), min_df=5)
    X = cv_.fit_transform(texts)
    s_ = pd.Series(np.asarray(X.sum(0)).ravel(), cv_.get_feature_names_out())
    s_ = s_[[not (set(k.split()) & FILLER) for k in s_.index]]
    return s_.nlargest(n)


@st.cache_data
def typical_words(labels_, n=10):
    """Log-odds: words that appear much more in positive than in negative headlines (and the reverse)."""
    from sklearn.feature_extraction.text import CountVectorizer
    txt = [tu.normalise_for_tfidf(f"{t} {d}") for t, d in zip(labels_["title"], labels_["lead"])]
    cv_ = CountVectorizer(min_df=3, binary=True)
    X = cv_.fit_transform(txt)
    pos_, neg_ = (labels_["label"] == "positive").values, (labels_["label"] == "negative").values
    a_ = np.asarray(X[pos_].sum(0)).ravel(); b_ = np.asarray(X[neg_].sum(0)).ravel()
    lo = pd.Series(np.log((a_ + 1) / (pos_.sum() + 1)) - np.log((b_ + 1) / (neg_.sum() + 1)), cv_.get_feature_names_out())
    return pd.concat([lo.nsmallest(n), lo.nlargest(n)]).sort_values()


def cloud(col, file, title, info, key):
    path = ASSETS / (file.replace(".png", "_light.png") if is_light() else file)
    with col, card_box(key):
        st.markdown(info_html(info), unsafe_allow_html=True)
        if path.exists():
            b64 = base64.b64encode(path.read_bytes()).decode()
            st.markdown(f'<div class="cloud"><div class="t">{title}</div><img src="data:image/png;base64,{b64}"/></div>', unsafe_allow_html=True)
        else:
            st.info("Word cloud image not found. Run notebook 02 (section 8b) to create it.")


def page_eda():
    topbar()
    ptitle("Training data", "EDA", "A visual look at the training data before any modelling. Hover (i) for details.")
    tab = section_tabs(["Articles", "Market vs not market", "Companies", "Sentiment labels"], "eda_tab")  # only the chosen section is built: much faster than st.tabs
    lab_ = art[art["url_label"].notna()]
    if tab == 0:
        l, r = st.columns(2)
        with l, card_box("eda1"):
            fig = go.Figure(go.Histogram(x=art["n_words"].clip(upper=1500), nbinsx=60, marker_color=CYAN, marker_line_width=0))
            fig.update_layout(title="Article length (words, capped at 1,500)", bargap=0.05)
            plot(style(fig, 340, False), f"Each bar counts how many articles have that many words. Most articles are {EDA['words_desc']['25%']:.0f}–"
                 f"{EDA['words_desc']['75%']:.0f} words long. A few very long articles are cut at 1,500 so the chart stays readable.")
        with r, card_box("eda2"):
            fig = go.Figure()
            for o in art["outlet"].value_counts().index:
                fig.add_box(x=art.loc[art["outlet"] == o, "n_words"], name=OUTLET_NAME.get(o, o), boxpoints=False,
                            marker_color=CYAN, fillcolor="rgba(34,229,208,0.15)")
            fig.update_layout(title="Article length per outlet", xaxis=dict(range=[0, 1200]))
            plot(style(fig, 340, False), "Each box holds the middle half of the article lengths of one outlet; the line inside is the median. "
                 "Every outlet has its own writing style, an early warning that a model could learn the outlet instead of the topic.")
        l, r = st.columns(2)
        with l, card_box("eda3"):
            o = art["outlet"].map(OUTLET_NAME).value_counts().iloc[::-1]
            fig = go.Figure(go.Bar(x=o.values, y=o.index, orientation="h", marker_color=CYAN, text=o.values, textposition="outside"))
            fig.update_layout(title="Unique articles per outlet", xaxis=dict(range=[0, o.max() * 1.18]))
            plot(style(fig, 320, False), "Number of articles per outlet after removing duplicates. Antara and Detik provide most of the data, "
                 "so the dataset is not balanced across sources.")
        with r, card_box("eda4"):
            dd = pd.Series(EDA["dates"])
            fig = go.Figure(go.Bar(x=dd.index, y=dd.values, marker_color="#7C9CFF", text=dd.values, textposition="outside"))
            fig.update_layout(title="Raw articles per publication date", xaxis=dict(type="category"), yaxis=dict(range=[0, 4400]))
            plot(style(fig, 320, False), "How many articles were published on each date. Almost all come from 4–5 August 2026, so the data is a "
                 "snapshot of two days and cannot show trends over time.")
        note(f"Median length is about {EDA['words_desc']['50%']:.0f} words. Almost all articles are from 4–5 August 2026, so the data is a "
             "snapshot rather than a time series; the few month-end dates in the future look like scraping errors.")
    if tab == 1:
        l, r = st.columns([1, 1.4])
        with l, card_box("eda5"):
            cnt = lab_["url_label"].map({1: "Market", 0: "Not market"}).value_counts()
            fig = go.Figure(go.Pie(labels=cnt.index, values=cnt.values, hole=.65, sort=False,
                                   marker=dict(colors=[CYAN if i == "Market" else "#1E4A44" for i in cnt.index], line=dict(color="#0A1715", width=3))))
            fig.update_layout(title=f"Class balance ({len(lab_):,} labeled)")
            plot(style(fig, 330), "Share of market and not-market news among the articles that got a label from their URL section. Market news "
                 "is only about 1 in 4, so a model that always says 'not market' would already be 75% accurate. That is why we use F1, not accuracy.")
        with r, card_box("eda6"):
            ct = pd.crosstab(lab_["outlet"].map(OUTLET_NAME), lab_["url_label"].map({1: "Market", 0: "Not market"}))
            fig = go.Figure()
            fig.add_bar(y=ct.index, x=ct["Market"], name="Market", orientation="h", marker_color=CYAN)
            fig.add_bar(y=ct.index, x=ct["Not market"], name="Not market", orientation="h", marker_color="#1E4A44")
            fig.update_layout(barmode="stack", title="Labels per outlet")
            plot(style(fig, 330), "Labeled articles per outlet, split by class. Bisnis and Kontan are almost only market news, Detik almost only "
                 "not market. The label partly follows the outlet, so outlet names and signatures were removed from the text before training.")
        note("Only 25.5% of labeled articles are market news, so precision, recall and F1 are used instead of accuracy. The label is also "
             "linked to the outlet (most non-market examples come from Detik), which is why outlet signatures were removed.")
        st.markdown('<div class="sec"><div class="h">Word clouds</div><span>bigger word = used more often</span></div>', unsafe_allow_html=True)
        l, r = st.columns(2)
        cloud(l, "wordcloud_market.png", "Market news", "The most frequent words in market news: harga, saham, pasar, triliun, emas. "
              "Bigger words appear more often. Filler words such as 'sebesar' or 'satu' were removed.", "wc1")
        cloud(r, "wordcloud_not_market.png", "Not market news", "The most frequent words in all other news: korban, warga, anak, masyarakat. "
              "The two clouds share almost no topic words, which is why a simple word-based model (TF-IDF) can separate them so well.", "wc2")
        l, r = st.columns(2)
        for col, key, name, color in [(l, "top_words_market", "Market news", CYAN), (r, "top_words_not_market", "Not market news", "#7F9A96")]:
            w = pd.Series(EDA[key]).iloc[::-1]
            fig = go.Figure(go.Bar(x=w.values, y=w.index, orientation="h", marker_color=color))
            fig.update_layout(title=f"Most frequent words · {name}")
            with col, card_box("eda_w" + key):
                plot(style(fig, 440, False), f"The 15 most frequent words in {name.lower()}, counted after cleaning and removing stopwords. "
                     "This is the same information as the word cloud, but with exact counts.")
        l, r = st.columns(2)
        with l, card_box("eda_len"):
            fig = go.Figure()
            for v_, name, color in [(1, "Market", CYAN), (0, "Not market", "#5F7B77")]:
                fig.add_box(x=lab_.loc[lab_["url_label"] == v_, "n_words"], name=name, boxpoints=False, marker_color=color)
            fig.update_layout(title="Article length · market vs not market", xaxis=dict(range=[0, 1100]))
            med = lab_.groupby("url_label")["n_words"].median()
            plot(style(fig, 360, False), f"Both classes have almost the same length (median {med[1]:.0f} vs {med[0]:.0f} words). "
                 "So length alone cannot tell market news apart: the model has to read the words.")
        with r, card_box("eda_bi"):
            ph = top_phrases(art_raw.loc[art_raw["url_label"] == 1, "text_market"]).iloc[::-1]
            fig = go.Figure(go.Bar(x=ph.values, y=ph.index, orientation="h", marker_color=CYAN))
            fig.update_layout(title="Most frequent two-word phrases · market news")
            plot(style(fig, 360, False), "Pairs of words that often appear together in market news, such as 'harga emas' or 'laba bersih'. "
                 "The TF-IDF model also uses two-word phrases (ngram 1–2), so it understands these terms, not only single words.")
    if tab == 2:
        tick = mk["tickers"].replace("", np.nan).dropna().str.split(", ").explode()
        n_with = int((mk["tickers"] != "").sum())
        kpis([("Market articles", f"{len(mk):,}", "after the market filter", False),
              ("Mention a stock code", f"{n_with:,}", f"{n_with / len(mk):.0%} of market articles", True),
              ("Different stock codes", f"{tick.nunique():,}", "found with 'Tbk (XXXX)'", False),
              ("Most mentioned", tick.value_counts().index[0], f"{tick.value_counts().iloc[0]} articles", False)])
        l, r = st.columns([1.3, 1])
        with l, card_box("eda_tk"):
            tc = tick.value_counts().head(15).iloc[::-1]
            fig = go.Figure(go.Bar(x=tc.values, y=tc.index, orientation="h", marker_color=CYAN, text=tc.values, textposition="outside"))
            fig.update_layout(title="Most mentioned stock codes in market news", xaxis=dict(range=[0, tc.max() * 1.15]))
            plot(style(fig, 440, False), "How many market articles mention each stock code. A code is found when the text says "
                 "'PT ... Tbk (XXXX)', the way Indonesian news writes listed companies. Banks (BBCA, BMRI, BBRI, BBNI) and mining companies (ANTM, MDKA) dominate.")
        with r, card_box("eda_tko"):
            t_ = mk.assign(has=mk["tickers"] != "").groupby(mk["outlet"].map(OUTLET_NAME))["has"].mean().sort_values()
            fig = go.Figure(go.Bar(x=t_.values, y=t_.index, orientation="h", marker_color="#7C9CFF", text=[f"{v:.0%}" for v in t_.values],
                                   textposition="outside"))
            fig.update_layout(title="Market articles that name a stock code", xaxis=dict(tickformat=".0%", range=[0, min(1, t_.max() * 1.25)]))
            plot(style(fig, 440, False), "Per outlet, the share of market articles that mention at least one stock code. Outlets that write "
                 "about specific companies are more useful for investors than outlets that write about the economy in general.")
        note("Stock codes are the bridge to investors: they turn 'positive news' into 'positive news about BBCA'. "
             "The Overview page uses them for the trending stocks cards.")
    if tab == 3:
        l, r = st.columns(2)
        with l, card_box("eda7"):
            c = pd.Series(S2["label_counts"])
            fig = go.Figure(go.Bar(x=c.index, y=c.values, marker_color=[SENT[x] for x in c.index], text=c.values, textposition="outside"))
            fig.update_layout(title=f"Sentiment labels · {S2['n_labels']} market headlines", yaxis=dict(range=[0, 180]))
            plot(style(fig, 340, False), "The 300 market headlines that were labeled by hand. Positive is the largest class (155), "
                 "so the classes are not balanced; the models use class weights to compensate.")
        with r, card_box("eda8"):
            plot(heat(S2["confusion_rules"], ["positive", "neutral", "negative"],
                      f"Human label vs keyword rule (agreement {S2['rule_agreement']:.0%})", 340),
                 "Rows are the human labels, columns the answer of the simple keyword rules. The diagonal is where they agree. "
                 "64 of the 155 positive headlines are called neutral by the rules, because they use no word from the keyword list.")
        with card_box("eda9"):
            tw = typical_words(labels)
            fig = go.Figure(go.Bar(x=tw.values, y=tw.index, orientation="h",
                                   marker_color=[SENT["positive"] if v > 0 else SENT["negative"] for v in tw.values]))
            fig.update_layout(title="Words typical of positive (green) vs negative (red) headlines", xaxis_title="log-odds")
            plot(style(fig, 460, False), "For each word: how much more often it appears in positive headlines than in negative ones (log-odds). "
                 "Green words such as 'ihsg', 'menguat', 'perbankan' lean positive. Red words such as 'antam', 'gram', 'buyback' lean negative, "
                 "because in this period many headlines reported falling Antam gold prices.")
        note("More than half of the market headlines are positive. Keyword rules agree with the human labels only about half of the time: "
             "they miss positive news that uses no obvious finance keyword.")


# ================================================================== TOOLS
TOOLS = [
    ("travel_explore", "Selenium", "Crawling", "Opens the front pages of five news portals and every article link, like a real browser.", ["Crawl"]),
    ("data_object", "BeautifulSoup", "HTML parsing", "Reads the HTML of each article and extracts title, content, date and link.", ["Crawl"]),
    ("database", "Elasticsearch", "Storage", "Stores every crawled article with its own ID (es_id) before export to Excel.", ["Crawl"]),
    ("code", "Python · Jupyter · Anaconda", "Analysis", "The language and notebooks used for every step from EDA to modelling.", ["All steps"]),
    ("table_view", "pandas · NumPy · regex", "Data processing", "Loading the data, removing duplicates and boilerplate, building labels.", ["EDA", "Cleaning", "Labeling"]),
    ("functions", "scikit-learn", "Classic machine learning", "TF-IDF, Naive Bayes, Logistic Regression, cross-validation, metrics and pipelines.", ["Features", "Models", "Sentiment"]),
    ("forest", "XGBoost", "Gradient boosting", "A strong non-linear benchmark: does a complex model beat linear models on text?", ["Models"]),
    ("psychology", "IndoBERT · Transformers", "Deep-learning features", "Pre-trained Indonesian language model used as a feature extractor (768 numbers per article).", ["Features"]),
    ("bar_chart", "Matplotlib · Seaborn · Plotly", "Visualization", "EDA and evaluation charts in the notebooks and the interactive charts here.", ["EDA", "Results"]),
    ("edit_note", "Microsoft Excel", "Labeling", "Labeling 300 headlines with a dropdown, a guideline sheet and a progress counter.", ["300 labels"]),
    ("hub", "K-Means · LSA · networkx", "Clustering & networks", "Finds news topics without labels and builds the stock network with PageRank.", ["Topics", "Network"]),
    ("dashboard", "Streamlit", "Deployment", "Turns the two models into this interactive web dashboard.", ["Dashboard"]),
    ("cloud_upload", "GitHub · Streamlit Cloud", "Publishing", "Stores the code and runs the dashboard online with a public link.", ["Delivery"]),
]


def page_tools():
    topbar()
    ptitle("Built with", "Tools", "One job per tool.")
    html = "".join(f'<div class="tool"><div class="ic"><span class="msr">{ic}</span></div><div class="n">{n}</div><div class="r">{r_}</div>'
                   f'<div class="w">{w}</div><div class="u">{"".join(f"<span>{u}</span>" for u in us)}</div></div>'
                   for ic, n, r_, w, us in TOOLS)
    st.markdown(f'<div class="tools">{html}</div>', unsafe_allow_html=True)


# ================================================================== MODEL RESULTS
def page_results():
    topbar()
    ptitle("Training data · evaluation", "Model Results", "Stage 1, Stage 2 and Stage 3 on the training crawl.")
    tab = section_tabs(["Stage 1 · Market news filter", "Robustness", "Stage 2 · Sentiment", "Stage 3 · Market map"], "res_tab")  # only the chosen section is built: much faster than st.tabs
    if tab == 3:
        results_stage3_tab()
    cv = pd.DataFrame(S1["cv"], index=S1["cv_columns"]).T
    test = pd.DataFrame(S1["test"], index=S1["test_columns"]).T
    order = test.sort_values("f1", ascending=False).index.tolist()
    if tab == 0:
        kpis([("Best model", "TF-IDF + LR", "highest CV and test F1", True), ("Test F1", "0.905", "333 locked test articles", False),
              ("Test PR-AUC", "0.958", "ranking quality", False), ("Tuned threshold", f"{THR:.2f}", "precision 0.91 · recall 0.91", False)])
        with card_box("r1"):
            o_ = order[::-1]
            fig = go.Figure()
            fig.add_bar(y=o_, x=cv.loc[o_, "f1"], name="Cross-validation F1 (training set)", orientation="h", marker_color="#1E6B62",
                        error_x=dict(type="data", array=cv.loc[o_, "f1_std"], color=MUTED), text=cv.loc[o_, "f1"].round(3), textposition="inside")
            fig.add_bar(y=o_, x=test.loc[o_, "f1"], name="Test F1 (unseen articles)", orientation="h", marker_color=CYAN,
                        text=test.loc[o_, "f1"].round(3), textposition="inside", textfont=dict(color="#03201C"))
            fig.update_layout(barmode="group", title="All six models: cross-validation vs test F1", xaxis=dict(range=[0.8, 0.95]))
            plot(style(fig, 430), "Dark bars: F1 from 5-fold cross-validation on the training set (the thin line shows how much it changed between folds). Cyan bars: F1 on 333 test articles the model never saw. F1 is one score from 0 to 1 that combines precision and recall. When the two bars are close, the model is not overfitting.")
        note("CV and test scores are almost the same for the winner (0.901 vs 0.905), so it does not overfit. All models fall between 0.86 and 0.91.")
        st.markdown('<div class="sec"><div class="h">Confusion matrices · all six models</div><span>test set, threshold 0.5</span></div>',
                    unsafe_allow_html=True)
        names = list(S1["confusion_all"].keys())
        for row in range(2):
            cols = st.columns(3)
            for col, name in zip(cols, names[row * 3: row * 3 + 3]):
                with col, card_box("cm" + name):
                    plot(heat(S1["confusion_all"][name], ["Not market", "Market"], name, 290), "Counts of the 333 test articles. Rows are the true answer, columns the model answer. The diagonal (top-left, bottom-right) is correct. Top-right = false alarm (normal news called market). Bottom-left = missed market news. The colour shows the share of each row.")
        l, r = st.columns(2)
        with l, card_box("pr"):
            fig = go.Figure()
            for (name, c), color in zip(S1["curves_tfidf"].items(), [CYAN, "#7C9CFF", "#F5B84B"]):
                fig.add_scatter(x=c["recall"], y=c["precision"], mode="lines", name=f"{name} ({c['pr_auc']:.3f})", line=dict(color=color, width=2.5))
            fig.add_hline(y=0.255, line=dict(color=MUTED, dash="dot"), annotation_text="random guess", annotation_font_color=MUTED)
            fig.update_layout(title="Precision–recall curves (TF-IDF models)", xaxis_title="Recall", yaxis_title="Precision", yaxis=dict(range=[0.2, 1.02]))
            plot(style(fig, 380), "Each line shows what happens when we move the cut-off. Moving right catches more market news (recall); moving down means more false alarms (lower precision). The closer a line stays to the top-right corner, the better. The number in the legend is the area under the line (PR-AUC). The dotted line is random guessing (25.5% market news).")
        with r, card_box("prauc"):
            pa = test.loc[order[::-1]]
            fig = go.Figure()
            fig.add_bar(y=pa.index, x=pa["pr_auc"], name="PR-AUC", orientation="h", marker_color=CYAN, text=pa["pr_auc"].round(3), textposition="inside")
            fig.add_bar(y=pa.index, x=pa["roc_auc"], name="ROC-AUC", orientation="h", marker_color="#1E6B62", text=pa["roc_auc"].round(3), textposition="inside")
            fig.update_layout(barmode="group", title="Ranking quality · all six models (test)", xaxis=dict(range=[0.85, 1.0]))
            plot(style(fig, 380), "Two scores for how well each model ranks market news above other news, for every possible cut-off at once. 1.0 is perfect. PR-AUC is stricter when the class we look for is rare, so it is the main ranking score here.")
        note("Curves are recomputed here for the TF-IDF models (IndoBERT curves are in notebook 01); the PR-AUC and ROC-AUC bars come from the notebook run. "
             "Gaussian NB has the weakest ranking (PR-AUC 0.894): correlated IndoBERT features break its independence assumption.")
        l, r = st.columns(2)
        with l, card_box("feat"):
            fig = go.Figure()
            for feat, color in [("TF-IDF", CYAN), ("IndoBERT", "#7C9CFF")]:
                vals = [S1["test"][f"{feat} + Logistic Regression"][2], S1["test"][f"{feat} + XGBoost"][2]]
                fig.add_bar(x=["Logistic Regression", "XGBoost"], y=vals, name=feat, marker_color=color, text=[f"{v:.3f}" for v in vals], textposition="outside")
            fig.update_layout(barmode="group", title="Same model, different features (test F1)", yaxis=dict(range=[0.8, 0.95]))
            plot(style(fig, 340), "The same classifier with two ways of turning text into numbers. With Logistic Regression TF-IDF is a bit better (0.905 vs 0.893); with XGBoost IndoBERT is better (0.881 vs 0.855). The best overall is TF-IDF + Logistic Regression, which is also faster and easier to explain.")
        with r, card_box("thr"):
            th = S1["threshold"]
            fig = go.Figure()
            for i, (m_, color) in enumerate([("Precision", "#5F7B77"), ("Recall", CYAN), ("F1", "#7C9CFF")]):
                fig.add_bar(x=["Default 0.50", f"Tuned {THR:.2f}"], y=[th["default"][i], th["tuned"][i]], name=m_, marker_color=color,
                            text=[f"{th['default'][i]:.2f}", f"{th['tuned'][i]:.2f}"], textposition="outside")
            fig.update_layout(barmode="group", title="Threshold tuning (test set)", yaxis=dict(range=[0.8, 0.97]))
            plot(style(fig, 340), "The model gives a probability between 0 and 1; the threshold decides from which value we say market news. Lowering it from 0.50 to 0.40 finds more market news (recall 0.89 → 0.91) and loses almost no precision (0.92 → 0.91).")
        with card_box("words"):
            market_model, sent_model = models()
            vocab = market_model.named_steps["tfidf"].get_feature_names_out()
            coef = pd.Series(market_model.named_steps["clf"].coef_[0], index=vocab)
            w = pd.concat([coef.nsmallest(12), coef.nlargest(12)]).sort_values()
            fig = go.Figure(go.Bar(x=w.values, y=w.index, orientation="h", marker_color=[CYAN if v > 0 else "#2A4A45" for v in w.values]))
            fig.update_layout(title="Words that push an article towards 'Market' (cyan) and away (dark)")
            plot(style(fig, 560, False), "The weights the Logistic Regression learned. A cyan word raises the chance that an article is market news; a dark word lowers it. The words make sense for finance, which shows the model learned the topic and not random noise.")
    if tab == 1:
        o = pd.DataFrame(S1["outlet"], index=S1["outlet_columns"]).T
        o.index = [OUTLET_NAME.get(i, i) for i in o.index]
        l, r = st.columns([1.5, 1])
        with l, card_box("rob"):
            fig = go.Figure()
            for m_, color in [("recall", CYAN), ("precision", "#7C9CFF")]:
                fig.add_bar(x=o.index, y=o[m_], name=m_, marker_color=color, text=o[m_].round(2), textposition="outside")
            fig.update_layout(barmode="group", title="Recall and precision per outlet (test set)", yaxis=dict(range=[0, 1.15]))
            plot(style(fig, 400), "The test set split by outlet. Recall: the share of real market news the model found. Precision: the share of its market answers that were right. A robust model should score well for every outlet, not only on average.")
        with r:
            for h_, t_ in [("Precision 1.00 is not a miracle", "Bisnis and Kontan test articles are all market news, so false alarms were impossible there."),
                           ("Detik is the real test", "258 articles, only 15 market news: 11 caught and 8 false alarms (recall 0.73, precision 0.58)."),
                           ("Accuracy can mislead", "Detik accuracy is 0.95, but answering 'not market' for every Detik article would already score 0.94.")]:
                st.markdown(f'<div class="answer" style="margin-bottom:12px;height:auto"><div class="q">{h_}</div><div class="e" style="margin-top:6px">{t_}</div></div>',
                            unsafe_allow_html=True)
    if tab == 2:
        cvs = pd.DataFrame(S2["cv"]).set_index("model")
        best = S2["best"]
        kpis([("Labeled headlines", f"{S2['n_labels']}", "155 positive · 80 neutral · 65 negative", False),
              ("Best model", "Hybrid LR", "TF-IDF + finance lexicon", True),
              ("Macro F1", f"{cvs.loc[best, 'macro_f1']:.3f}", f"accuracy {cvs.loc[best, 'accuracy']:.3f}", False),
              ("Keyword rules", f"{cvs.loc['Keyword rules (baseline)', 'macro_f1']:.3f}", "macro F1 baseline", False)])
        l, r = st.columns([1.3, 1])
        with l, card_box("s2a"):
            p_ = cvs.sort_values("macro_f1")
            colors = [CYAN if "Hybrid" in i else "#5F7B77" if "rules" in i else "#1E6B62" for i in p_.index]
            fig = go.Figure(go.Bar(x=p_["macro_f1"], y=p_.index, orientation="h", marker_color=colors,
                                   error_x=dict(type="data", array=p_["macro_f1_std"], color=MUTED), text=p_["macro_f1"].round(3), textposition="inside"))
            fig.update_layout(title="Macro F1 · repeated 5-fold cross-validation (5 × 3)", xaxis=dict(range=[0, 0.8]))
            plot(style(fig, 360, False), "Macro F1 of each sentiment method, averaged over 15 runs (5-fold cross-validation repeated 3 times); the thin line shows the spread. Macro F1 gives positive, neutral and negative the same weight. Random guessing scores about 0.3, the keyword rules 0.51, the hybrid model 0.60.")
        with r, card_box("s2b"):
            plot(heat(S2["confusion"], ["positive", "neutral", "negative"], "Hybrid model (out-of-fold)", 360), "Rows are the human labels, columns the hybrid model answers. Every headline was predicted by a model that did not train on it (out-of-fold). The diagonal is correct. The most common mistake is a neutral headline called positive (34 times).")
        rep = pd.DataFrame(S2["report"]).T[["precision", "recall", "f1-score", "support"]]
        st.markdown('<div style="color:#E8F3F1;font-weight:700;font-size:.95rem;margin-top:6px">Scores per class (hybrid model)' + info_html("Scores per class. Precision: when the model says this class, how often it is right. Recall: how many headlines of this class it finds. F1 combines both. Support: the number of labeled headlines. Neutral has the lowest recall (0.38): it is the hardest class.", True) + '</div>', unsafe_allow_html=True)
        table(rep, {"precision": "{:.2f}", "recall": "{:.2f}", "f1-score": "{:.2f}", "support": "{:.0f}"})
        note("Combining domain knowledge (the finance word list) with machine learning beats both on their own. Neutral is the hardest class.")
        if "holdout" in S2:
            n_tr, n_te = S2["holdout_sizes"]
            st.markdown(f'<div class="sec"><div class="h">Fixed test set · 80 / 20</div><span>{n_tr} training · {n_te} test headlines</span></div>',
                        unsafe_allow_html=True)
            ho = pd.DataFrame(S2["holdout"]).set_index("model").sort_values("test_f1")
            l, r = st.columns([1.4, 1])
            with l, card_box("s2ho"):
                fig = go.Figure()
                fig.add_bar(y=ho.index, x=ho["cv_f1_train"], name=f"CV macro F1 ({n_tr} training headlines)", orientation="h",
                            marker_color="#1E6B62", text=ho["cv_f1_train"].round(3), textposition="inside")
                fig.add_bar(y=ho.index, x=ho["test_f1"], name=f"Test macro F1 ({n_te} unseen headlines)", orientation="h", marker_color=CYAN,
                            text=ho["test_f1"].round(3), textposition="inside", textfont=dict(color="#03201C"))
                fig.update_layout(barmode="group", title="Cross-validation vs fixed test set", xaxis=dict(range=[0, 0.8]))
                plot(style(fig, 380), f"The same check as Stage 1. {n_te} headlines were locked away; the models were cross-validated and trained on "
                     f"the other {n_tr} and predicted the {n_te} only once. The Hybrid model is still the best on the test set (0.523, rules 0.472), but "
                     "it scores lower than in cross-validation (0.609). With only 60 test headlines one headline moves macro F1 by about two points, "
                     "so the 15-round cross-validation stays the main number. Plain TF-IDF + Logistic Regression drops even more (0.564 → 0.451).")
            with r, card_box("s2hocm"):
                plot(heat(S2["holdout_confusion"], ["positive", "neutral", "negative"], f"Hybrid model on the {n_te} test headlines", 380),
                     "Rows are my labels, columns the model answers, for the locked test headlines. Positive news is found well (27 of 31). "
                     "Negative news is the weakness: only 4 of 13 are found and 7 are called positive, because words like 'laba' or 'rekor' "
                     "look positive even in 'laba melemah' or 'rekor terburuk'.")
            note(f"With only {n_te} test headlines (16 neutral, 13 negative), one headline more or less moves the score a lot, so the repeated "
                 "cross-validation on all 300 stays the main number. The fixed test confirms the ranking (Hybrid is best) and shows the part to "
                 "improve: negative news. More labeled headlines, especially negative ones, are the clearest next step.")
        market_model, sent_model = models()
        feat_names = sent_model.named_steps["features"].get_feature_names_out()
        lexname = {"lex_pos_count": "[lexicon] # positive words", "lex_neg_count": "[lexicon] # negative words", "lex_balance": "[lexicon] pos − neg",
                   "lex_more_pos": "[lexicon] more positive", "lex_more_neg": "[lexicon] more negative",
                   "lex_head_pos": "[lexicon] headline positive", "lex_head_neg": "[lexicon] headline negative",
                   "lex_head_balance": "[lexicon] headline pos − neg"}
        cols = st.columns(3)
        classes = list(sent_model.named_steps["clf"].classes_)
        for col, s_ in zip(cols, ["positive", "neutral", "negative"]):
            k = classes.index(s_)
            w = pd.Series(sent_model.named_steps["clf"].coef_[k], index=[lexname.get(f.split("__")[-1], f.split("__")[-1]) for f in feat_names])
            w = w.nlargest(10).sort_values()
            fig = go.Figure(go.Bar(x=w.values, y=w.index, orientation="h", marker_color=SENT[s_]))
            fig.update_layout(title=f"Strongest features · {s_}")
            with col, card_box("sf" + s_):
                plot(style(fig, 380, False), f"The 10 features with the largest weight for {s_} in the hybrid model. Names starting with [lexicon] come from the finance word list; the rest are words or two-word phrases from TF-IDF. Some words (like dates) are noise, because the model learned from only 300 headlines.")
        l, r = st.columns(2)
        with l, card_box("s2c"):
            ct = pd.crosstab(mk["outlet"].map(OUTLET_NAME), mk["sentiment"], normalize="index").reindex(columns=["positive", "neutral", "negative"])
            fig = go.Figure()
            for s_ in ["positive", "neutral", "negative"]:
                fig.add_bar(y=ct.index, x=ct[s_], name=s_, orientation="h", marker_color=SENT[s_])
            fig.update_layout(barmode="stack", title=f"Sentiment share per outlet · {len(mk):,} market articles", xaxis=dict(tickformat=".0%"))
            plot(style(fig, 340), "For each outlet, the share of positive, neutral and negative news among its market articles. The labels are the 300 human labels plus the hybrid model predictions for the other market articles.")
        with r, card_box("s2d"):
            tt = pd.DataFrame(S2["top_tickers"]).head(12).iloc[::-1]
            fig = go.Figure()
            for s_ in ["positive", "neutral", "negative"]:
                fig.add_bar(y=tt["ticker"], x=tt[s_], name=s_, orientation="h", marker_color=SENT[s_])
            fig.update_layout(barmode="stack", title="Sentiment per stock code")
            plot(style(fig, 340), "Number of market articles that mention each stock code, coloured by sentiment. This is the same data as the trending stocks cards on the Overview page.")


# ================================================================== TEST NEWS
TUTORIAL = [("travel_explore", "Find an article", "Open an Indonesian news site, e.g. cnbcindonesia.com/market, kontan.co.id, bisnis.com or detik.com."),
            ("link", "Copy the link", "Click the browser address bar (Ctrl + L) and copy the article link (Ctrl + C)."),
            ("play_circle", "Paste and analyze", "Choose Paste a link, paste it (Ctrl + V) and click Read and analyze. The app downloads the article for you."),
            ("content_paste", "Blocked? Paste text", "Some sites block automatic reading. Then choose Paste text and copy the headline and the first paragraphs."),
            ("fact_check", "Read two answers", "Answer 1: is it market news? Answer 2 (only if yes): positive, neutral or negative.")]


def load_example():
    pick = st.session_state.get("ex_pick")
    if pick and pick != "—":
        row = examples.iloc[int(pick.split(".")[0]) - 1]
        st.session_state["title"], st.session_state["content"] = row["title"], row["body"]


def explain_market(text):
    market_model, _ = models()
    tfidf, clf = market_model.named_steps["tfidf"], market_model.named_steps["clf"]
    vec = tfidf.transform([text])
    idx = vec.nonzero()[1]
    vocab = tfidf.get_feature_names_out()
    return pd.Series(vec.toarray()[0, idx] * clf.coef_[0, idx], index=vocab[idx]).sort_values()


def choose(label, options, key):
    if hasattr(st, "segmented_control"):
        return st.segmented_control(label, options, default=options[0], key=key) or options[0]
    return st.radio(label, options, horizontal=True, key=key)


@st.cache_data(show_spinner=False, ttl=3600)
def read_link(url):
    return tu.fetch_article(url)


def page_test():
    topbar()
    ptitle("Try it", "Test News", "Paste a news link or text. All three engines answer.")
    st.markdown('<div class="sec"><div class="h">How to test an article</div><span>5 steps</span></div>', unsafe_allow_html=True)
    html = "".join(f'<div class="s"><div class="nn">{i}</div><span class="msr ic">{ic}</span><div class="h">{h_}</div><div class="d">{d_}</div></div>'
                   for i, (ic, h_, d_) in enumerate(TUTORIAL, 1))
    st.markdown(f'<div class="tut">{html}</div>', unsafe_allow_html=True)
    note("Tips: use Indonesian news · more text gives a more reliable answer · sentiment is judged on the headline and first paragraph, "
         "like the 300 labeled examples.")

    mode = choose("How do you want to add the article?", ["Paste a link", "Paste text"], "mode")
    if mode == "Paste a link":
        url = st.text_input("Article link", key="url", placeholder="https://www.cnbcindonesia.com/market/…")
        if not st.button("Read and analyze", type="primary", icon=":material/link:"):
            return
        if not url.strip():
            st.warning("Please paste a link first.")
            return
        try:
            with st.spinner("Reading the article …"):
                title, content = read_link(url.strip())
        except Exception as e:  # blocked, timeout, wrong link …
            st.error(f"This site could not be read automatically ({e}). Choose **Paste text** above and copy the headline "
                     "and the first paragraphs instead.")
            return
        if len(content.split()) < 40:
            st.error("The page was downloaded, but no article text was found (the site may load its text with JavaScript or block bots). "
                     "Choose **Paste text** above and copy the headline and the first paragraphs instead.")
            return
        from urllib.parse import urlparse
        from html import escape
        st.markdown(f'<div class="fetched"><div class="q">Article read from {urlparse(url if "://" in url else "https://" + url).netloc}</div>'
                    f'<div class="h">{escape(title)}</div><div class="m">{len(content.split()):,} words found</div></div>', unsafe_allow_html=True)
        with st.expander("Show the text the app read"):
            st.write(content[:4000] + (" …" if len(content) > 4000 else ""))
    else:
        opts = ["—"] + [f"{i}. {r.title[:90]} · {OUTLET_NAME.get(r.outlet, r.outlet)} · {r.kind}" for i, r in enumerate(examples.itertuples(), 1)]
        st.selectbox("No article at hand? Load a real article from the dataset", opts, key="ex_pick", on_change=load_example)
        title = st.text_input("Headline", key="title", placeholder="e.g. IHSG Ditutup Menguat, Asing Catat Net Buy …")
        content = st.text_area("Article text", key="content", height=180, placeholder="Paste the article body here …")
        if not st.button("Analyze article", type="primary", icon=":material/play_arrow:"):
            return
        if not (title or "").strip() and not (content or "").strip():
            st.warning("Please paste a headline or an article text first.")
            return
    analyze(title or "", content or "")


def analyze(title, content):
    """Up to four answers for one article, shown as pairs of cards that always have the same size."""
    text = tu.market_text(title or "", content or "")
    market_model, sent_model = models()
    p_m = float(market_model.predict_proba([text])[0, 1])
    is_m = p_m >= THR
    col = CYAN if is_m else "#BFD3D0"
    a1 = (f'<div class="answer"><div class="q">Answer 1 · Is it market news?</div>'
          f'<div class="a" style="color:{col}">{"Yes, market news" if is_m else "No, not market news"}</div>'
          f'<div class="e">Probability of market news: <b style="color:{TEXT}">{p_m:.0%}</b> (cut-off {THR:.2f}).</div>'
          f'<div class="pbar"><div class="lb">market</div><div class="tr"><div style="width:{p_m*100:.0f}%;height:100%;background:{CYAN}"></div></div>'
          f'<div class="pc">{p_m:.0%}</div></div></div>')
    if is_m:
        lead = tu.lead_paragraph(content) if content else ""
        proba = sent_model.predict_proba([tu.sentiment_text(title or "", lead or (content or "")[:400])])[0]
        probs = pd.Series(proba, index=sent_model.named_steps["clf"].classes_).reindex(["positive", "neutral", "negative"])
        lab_ = probs.idxmax()
        bars = "".join(f'<div class="pbar"><div class="lb">{k}</div><div class="tr"><div style="width:{v*100:.0f}%;height:100%;background:{SENT[k]}"></div></div>'
                       f'<div class="pc">{v:.0%}</div></div>' for k, v in probs.items())
        a2 = (f'<div class="answer"><div class="q">Answer 2 · Predicted sentiment</div>'
              f'<div class="a" style="color:{SENT[lab_]}">{lab_.capitalize()}</div><div class="e">How sure the model is for each class:</div>{bars}</div>')
    else:
        a2 = ('<div class="answer"><div class="q">Answer 2 · Predicted sentiment</div><div class="a" style="color:#5F7B77">Skipped</div>'
              '<div class="e">Sentiment is only measured for market news, because the mood of a football or crime story says nothing to an investor.</div></div>')
    st.markdown(f'<div class="pair">{a1}{a2}</div>', unsafe_allow_html=True)

    if is_m:
        tpc = predict_topic(text)
        m_, _, sizes_, pr_, _ = market_map()
        codes_ = tu.extract_tickers((title or "") + " " + (content or ""))
        known = set(m_["codes"].explode().dropna())
        chips = " &nbsp; ".join(stock_link(c, f"{c} ↗") if c in known else f'<span style="color:{MUTED}">{c}</span>' for c in codes_) or "none found"
        a3 = (f'<div class="answer"><div class="q">Answer 3 · Topic</div><div class="a" style="color:{TEXT};font-size:1.5rem">{tpc}</div>'
              f'<div class="e">The K-Means topic with the closest words (Stage 3). {sizes_.get(tpc, 0)} market articles in the data share this topic. '
              f'<a href="?page=Market+Map" target="_self" style="color:{CYAN};text-decoration:none;font-weight:700">See all topics →</a></div></div>')
        a4 = (f'<div class="answer"><div class="q">Answer 4 · Stocks in this article</div><div class="a" style="font-size:1.5rem">{chips}</div>'
              f'<div class="e">Stock codes written as "Tbk (XXXX)". Click one to open its profile: importance, topics, neighbours and mood.</div></div>')
        st.markdown(f'<div class="pair">{a3}{a4}</div>', unsafe_allow_html=True)

    # words that drove Answer 1, drawn as simple bars so the card has exactly the same size as its neighbour
    c = explain_market(text)
    top = pd.concat([c.tail(8), c.head(6)]).drop_duplicates()
    top = top[top != 0].sort_values(ascending=False)
    m = max(top.abs().max(), 1e-9) if len(top) else 1
    rows = "".join(
        f'<div class="wrow"><div class="wl">{escape_html(w)}</div><div class="wneg">'
        f'{f"<i style=width:{abs(v)/m*100:.0f}%></i>" if v < 0 else ""}</div><div class="wpos">'
        f'{f"<i style=width:{v/m*100:.0f}%></i>" if v > 0 else ""}</div></div>' for w, v in top.items())
    why_info = info_html("Each bar is a word from this article multiplied by its weight in the model. Cyan words pushed the answer towards market news, "
                         "grey words pushed it away. The longer the bar, the stronger the push.", True)
    a5 = (f'<div class="answer"><div class="q">Words that drove Answer 1 {why_info}</div>'
          f'<div class="wlegend"><span>← away from market news</span><span>towards market news →</span></div>{rows}</div>')
    lowered = ((title or "") + " " + tu.lead_paragraph(content or "")).lower()
    pos_w, neg_w = sorted(set(tu.POS_RE.findall(lowered))), sorted(set(tu.NEG_RE.findall(lowered)))
    tick = tu.extract_tickers((title or "") + " " + (content or ""))
    phr = tu.find_phrases(tu.sentiment_text(title or "", tu.lead_paragraph(content or "")))
    phr_html = ", ".join(f'<span style="color:{SENT[d]}">“{" ".join(t_.split())}” → {d}</span>' for t_, d in phr) or "none found"
    a6 = (f'<div class="answer"><div class="q">What else the models saw</div>'
          f'<div class="e" style="margin-top:10px"><b style="color:{SENT["positive"]}">Positive finance words:</b> {", ".join(pos_w) or "–"}</div>'
          f'<div class="e" style="margin-top:6px"><b style="color:{SENT["negative"]}">Negative finance words:</b> {", ".join(neg_w) or "–"}</div>'
          f'<div class="e" style="margin-top:6px"><b style="color:{CYAN}">Phrase rules:</b> {phr_html}</div>'
          f'<div class="e" style="margin-top:6px"><b style="color:{CYAN}">Stock codes:</b> {", ".join(tick) or "none found"}</div>'
          f'<div class="e" style="margin-top:14px">The market model is TF-IDF + Logistic Regression (test F1 0.905). The sentiment model is the hybrid '
          f'TF-IDF + finance word list with phrase rules + Logistic Regression (macro F1 0.598), so treat sentiment as a helpful hint, not a certainty.</div></div>')
    st.markdown(f'<div class="pair">{a5}{a6}</div>', unsafe_allow_html=True)


# ================================================================== STAGE 3 · MARKET MAP (topics + stock network)
STOCK_NAMES = {
    "BBCA": "Bank Central Asia", "BBRI": "Bank Rakyat Indonesia", "BMRI": "Bank Mandiri", "BBNI": "Bank Negara Indonesia",
    "BBTN": "Bank Tabungan Negara", "BRIS": "Bank Syariah Indonesia", "TLKM": "Telkom Indonesia", "ISAT": "Indosat",
    "TOWR": "Sarana Menara Nusantara", "ANTM": "Aneka Tambang", "MDKA": "Merdeka Copper Gold", "AMMN": "Amman Mineral Internasional",
    "INCO": "Vale Indonesia", "TINS": "Timah", "BRMS": "Bumi Resources Minerals", "BUMI": "Bumi Resources", "MEDC": "Medco Energi Internasional",
    "INDY": "Indika Energy", "PGAS": "Perusahaan Gas Negara", "PGEO": "Pertamina Geothermal Energy", "ASII": "Astra International",
    "UNTR": "United Tractors", "INDF": "Indofood Sukses Makmur", "ICBP": "Indofood CBP", "CPIN": "Charoen Pokphand Indonesia",
    "MAPI": "Mitra Adiperkasa", "TPIA": "Chandra Asri Pacific", "BREN": "Barito Renewables Energy", "BRPT": "Barito Pacific",
    "GOTO": "GoTo Gojek Tokopedia", "UNVR": "Unilever Indonesia", "HMSP": "HM Sampoerna", "GGRM": "Gudang Garam"}
BUMN_SET = {"BBRI", "BMRI", "BBNI", "BBTN", "BRIS", "TLKM", "ANTM", "TINS", "PGAS", "PGEO", "PTBA", "SMGR", "JSMR", "WIKA", "PTPP", "ADHI", "KRAS"}


@st.cache_resource(show_spinner="Finding the news topics with K-Means (only the first time)…")
def topic_model():
    """Fitted once per server start and then kept in memory for every visitor and every page."""
    return mm.fit_topics(art_raw.loc[art.index[art["is_market"]], "text_market"].tolist())


@st.cache_resource(show_spinner=False)
def market_map(src="real", day=None):
    """Topic of every market article + the stock co-mention network (same functions as notebooks 04 and 05).
    src='real': unseen articles of the second crawl (Real case pages). src='train': the training crawl (Model Results)."""
    if src == "real":
        rc_, _ = realcase()
        m_ = rc_[rc_["is_market"]].copy()
        if day:
            m_ = m_[m_["pub_date"].astype(str) == day]
        m_["codes"] = m_["tickers"].apply(mm.codes_list)
        G = mm.co_mention_graph(m_["codes"])
        return m_, R["stage3"]["topic_words"], m_["topic"].value_counts(), mm.importance(G), G
    m_ = art[art["is_market"]].copy()
    if "topic" in m_ and m_["topic"].astype(str).str.len().gt(0).all() and R.get("stage3", {}).get("topic_words"):
        words_ = R["stage3"]["topic_words"]                       # saved by notebook 04
    else:
        vec, km, words, names = topic_model()
        m_["topic"] = [names[c] for c in km.labels_]
        words_ = {names[c]: words[c] for c in names}
    m_["codes"] = m_["tickers"].apply(mm.codes_list)
    G = mm.co_mention_graph(m_["codes"])
    pr = mm.importance(G)
    sizes = m_["topic"].value_counts()
    return m_, words_, sizes, pr, G


@st.cache_resource(show_spinner=False)
def network_layout(src="real", day=None):
    """Stock-topic graph and its layout, computed once (the layout is the slowest part of the Market Map page)."""
    import networkx as nx
    m_, words, sizes, pr, G = market_map(src, day)
    cnt = m_["codes"].explode().dropna().value_counts()
    keep = set(cnt[cnt >= 2].index) if (cnt >= 2).sum() >= 10 else set(cnt.index)   # small days: keep every stock
    B = nx.Graph()
    B.add_nodes_from("T:" + t for t in sizes.index)
    for t_, cs in zip(m_["topic"], m_["codes"]):
        for c in set(cs) & keep:
            B.add_edge(c, "T:" + t_, weight=B["T:" + t_][c]["weight"] + 1 if B.has_edge(c, "T:" + t_) else 1)
    tops = [t for t in sizes.index if "T:" + t in B]
    ang = np.linspace(0, 2 * np.pi, len(tops), endpoint=False) + 0.3
    fixed = {"T:" + t: (np.cos(a_) * 1.6, np.sin(a_) * 1.6) for t, a_ in zip(tops, ang)}
    pos = nx.spring_layout(B, pos=fixed, fixed=list(fixed), weight="weight", seed=4, k=0.32, iterations=300)
    pos_share = m_.explode("codes").groupby("codes")["sentiment"].apply(lambda s_: (s_ == "positive").mean())
    return B, pos, tops, fixed, ang, cnt, pos_share


@st.cache_resource(show_spinner=False)
def topic_predictor():
    """Light topic model saved by notebook 04 (plain numpy, no K-Means at runtime)."""
    path = ASSETS / "topic_model.npz"
    return mm.TopicPredictor(path) if path.exists() else None


def predict_topic(text):
    tp = topic_predictor()
    if tp is not None:
        return tp.predict(text)
    vec, km, words, names = topic_model()            # fallback: fit K-Means here (slow, only if the file is missing)
    return names[int(km.predict(vec.transform([text]))[0])]


def stock_link(code, text=None):
    return (f'<a href="?page=Stock+Profile&stock={code}" target="_self" '
            f'style="color:{CYAN};text-decoration:none;font-weight:700">{text or code}</a>')



def day_filter(key):
    """Published-date filter of the Real case pages (published_at of the unseen articles)."""
    rc_, _ = realcase()
    days = sorted(d_ for d_ in rc_.loc[rc_["is_market"], "pub_date"].astype(str).unique() if d_ != "unknown")
    labels_ = ["All days"] + [day_label(d_) for d_ in days]
    if "rc_day" not in st.session_state:
        st.session_state["rc_day"] = "All days"
    if hasattr(st, "segmented_control"):
        ch = st.segmented_control("Published", labels_, default=st.session_state["rc_day"] if st.session_state["rc_day"] in labels_ else "All days",
                                  key=key, label_visibility="collapsed") or "All days"
    else:
        ch = st.radio("Published", labels_, horizontal=True, key=key, label_visibility="collapsed")
    st.session_state["rc_day"] = ch
    return None if ch == "All days" else days[labels_.index(ch) - 1]


def page_market_map():
    topbar()
    st.markdown('<div style="height:2px"></div>', unsafe_allow_html=True)
    ptitle("Real case · unseen data · Stage 3", "Market Map", "Unseen market news in the 8 training topics, and the stocks that connect them.")
    day = day_filter("mm_day")
    m_, words, sizes, pr, G = market_map("real", day)
    if len(pr) == 0:
        note("No two stocks are mentioned together on this day.")
        return
    kpis([("Market articles", f"{len(m_):,}", "found by Stage 1", False), ("Topics", f"{len(sizes)}", "found by K-Means in training", True),
          ("Stocks in the news", f"{G.number_of_nodes():,}", f"{(m_['codes'].str.len() > 0).sum()} articles name a stock code", False),
          ("Most central stock", pr.index[0], f"PageRank {pr.iloc[0]:.3f}", False)])
    l, r = st.columns([1.25, 1])
    with l, card_box("tp"):
        ct = pd.crosstab(m_["topic"], m_["sentiment"]).reindex(columns=["positive", "neutral", "negative"]).fillna(0)
        ct = ct.loc[ct.sum(1).sort_values().index]
        fig = go.Figure()
        for s_ in ["positive", "neutral", "negative"]:
            fig.add_bar(y=ct.index, x=ct[s_], name=s_, orientation="h", marker_color=SENT[s_])
        fig.update_layout(barmode="stack", title="Topics · articles and predicted sentiment")
        plot(style(fig, 410), "Every unseen market article is placed in the nearest of the 8 topics that K-Means found in the training data (no new "
             "clustering). The colours show the sentiment predicted by Stage 2.")
    with r:
        cards = "".join(f'<div class="tool" style="padding:12px 14px"><div class="r">{t}</div><div class="w" style="margin-top:4px">'
                        f'{", ".join(words[t][:6])}</div><div class="u"><span>{sizes[t]} articles</span></div></div>' for t in sizes.index)
        st.markdown(f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">{cards}</div>', unsafe_allow_html=True)

    st.markdown('<div class="sec"><div class="h">Network · stocks and topics</div><span>size = importance (PageRank) · colour = news mood</span></div>',
                unsafe_allow_html=True)
    B, pos, tops, fixed, ang, cnt, pos_share = network_layout("real", day)
    l, r = st.columns([2.3, 1])
    with l, card_box("bip"):
        fig = go.Figure()
        ex, ey = [], []
        for a_, b_ in B.edges():
            ex += [pos[a_][0], pos[b_][0], None]; ey += [pos[a_][1], pos[b_][1], None]
        fig.add_scatter(x=ex, y=ey, mode="lines", hoverinfo="skip", showlegend=False, line=dict(color="rgba(34,229,208,0.22)", width=1))
        sn = [n for n in B if not n.startswith("T:")]
        top_codes = set(pr.head(25).index)               # label only the 25 most important stocks; hover shows the rest
        fig.add_scatter(x=[pos[n][0] for n in sn], y=[pos[n][1] for n in sn], mode="markers+text",
                        text=[n if n in top_codes else "" for n in sn], textposition="bottom center",
                        textfont=dict(size=9.5, color="#BFD3D0"), hoverinfo="text", showlegend=False,
                        hovertext=[f"<b>{n}</b> {STOCK_NAMES.get(n, '')}<br>{cnt[n]} articles · {pos_share.get(n, 0):.0%} positive"
                                   f"<br>importance #{list(pr.index).index(n) + 1 if n in pr.index else '–'}" for n in sn],
                        marker=dict(size=[7 + pr.get(n, 0) * 560 for n in sn], line=dict(color="#07110F", width=1.2),
                                    color=[pos_share.get(n, 0.5) for n in sn], cmin=0, cmax=1,
                                    colorscale=[[0, SENT["negative"]], [0.5, "#5F7B77"], [1, SENT["positive"]]]))
        fig.add_scatter(x=[fixed["T:" + t][0] for t in tops], y=[fixed["T:" + t][1] for t in tops], mode="markers+text", text=tops,
                        textposition=["top center" if np.sin(a_) >= 0 else "bottom center" for a_ in ang], hoverinfo="text",
                        hovertext=[f"<b>{t}</b><br>{sizes[t]} articles" for t in tops], showlegend=False,
                        textfont=dict(size=12, color=TEXT),
                        marker=dict(symbol="square", size=[16 + sizes[t] ** 0.5 * 1.2 for t in tops], color="#123C36", line=dict(color=CYAN, width=2)))
        fig.update_layout(title="Stocks (dots) around the topics (squares) they appear in", xaxis=dict(visible=False, range=[-2.3, 2.3]),
                          yaxis=dict(visible=False, range=[-2.1, 2.1]), dragmode="pan")
        plot(style(fig, 640, False), "Squares are the K-Means topics, dots are stocks with at least 2 market articles. A line means the stock appears in that "
             "topic. Dot size is importance in the stock network (PageRank: linked to other important stocks). Dot colour is the share of good news "
             "(green) or bad news (red). Hover a dot for details; drag to move around.")
    with r:
        rows = "".join(f'<div style="display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid {BORDER}">'
                       f'<span>{i}. {stock_link(c)} <span style="color:{MUTED};font-size:.8rem">{STOCK_NAMES.get(c, "")}</span></span>'
                       f'<span style="color:{MUTED}">{v:.3f}</span></div>' for i, (c, v) in enumerate(pr.head(10).items(), 1))
        pr_info = info_html("PageRank is the original Google idea: a stock gets a high score when it is mentioned together with other stocks "
                            "that are themselves often mentioned. It measures attention in the news, not price.", True)
        st.markdown(f'<div class="answer" style="height:auto"><div class="q">Most important stocks · PageRank {pr_info}</div>'
                    f'<div class="e" style="margin-top:8px">{rows}</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="answer" style="height:auto;margin-top:12px"><div class="q">How to read it</div><div class="e" style="margin-top:6px">'
                    'A stock between many topics is discussed in many contexts; a stock next to one topic is discussed in one context. '
                    'Only articles that write a stock code (Tbk …) appear here.</div></div>',
                    unsafe_allow_html=True)


def page_stock():
    topbar()
    ptitle("Real case · unseen data · Stage 3", "Stock Profile", "One stock in the unseen market news.")
    day = day_filter("sp_day")
    m_, words, sizes, pr, G = market_map("real", day)
    cnt = m_["codes"].explode().dropna().value_counts()
    if not len(cnt):
        note("No stock codes in the market news of this day.")
        return
    options = list(cnt.index)
    q = st.query_params.get("stock")
    default = q if q in options else ("BBCA" if "BBCA" in options else options[0])
    code = st.selectbox("Choose a stock", options, index=options.index(default),
                        format_func=lambda c: f"{c} · {STOCK_NAMES.get(c, '')} ({cnt[c]} articles)".replace(" ·  (", " ("))
    sub = m_[m_["codes"].apply(lambda cs: code in cs)]
    rank = list(pr.index).index(code) + 1 if code in pr.index else None
    st.markdown(f"""<div class="hero" style="min-height:0;padding:22px 26px"><div style="display:flex;align-items:center;gap:16px">
      <div style="width:62px;height:62px;flex-shrink:0;border-radius:50%;background:#0A1412;border:2px solid {CYAN};display:flex;align-items:center;
        justify-content:center;color:{CYAN};font-weight:800;font-size:.85rem">{code}</div>
      <div><h1 style="margin:0">{code}{" · " + STOCK_NAMES[code] if code in STOCK_NAMES else ""}</h1>
      <p style="margin:2px 0 0 0">{"BUMN · " if code in BUMN_SET else ""}{len(sub)} market articles ·
      {"importance rank #" + str(rank) + " of " + str(len(pr)) if rank else "never mentioned together with another stock"}</p></div></div></div>""",
                unsafe_allow_html=True)
    st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
    tc = sub["topic"].value_counts()
    pos_ = (sub["sentiment"] == "positive").mean()
    kpis([("Market articles", f"{len(sub)}", "mentioning this stock code", False),
          ("Main topic", tc.index[0], f"{tc.iloc[0] / len(sub):.0%} of its articles", True),
          ("Importance", f"#{rank}" if rank else "–", "PageRank in the stock network", False),
          ("Positive (predicted)", f"{pos_:.0%}", f"all market news: {(m_['sentiment'] == 'positive').mean():.0%}", False)])
    l, r = st.columns(2)
    with l, card_box("st_m"):
        c = sub["sentiment"].value_counts().reindex(["positive", "neutral", "negative"]).fillna(0)
        allc = m_["sentiment"].value_counts(normalize=True).reindex(["positive", "neutral", "negative"])
        fig = go.Figure()
        fig.add_bar(x=c.index, y=c / max(c.sum(), 1), name=code, marker_color=[SENT[k] for k in c.index], text=[f"{v:.0%}" for v in c / max(c.sum(), 1)],
                    textposition="outside")
        fig.add_scatter(x=allc.index, y=allc.values, mode="markers", name="all market news", marker=dict(symbol="line-ew-open", size=40, color=TEXT,
                                                                                                     line=dict(width=2)))
        fig.update_layout(title=f"Predicted mood of the news about {code}", yaxis=dict(tickformat=".0%", range=[0, 1.1]))
        plot(style(fig, 330), "Bars: the share of positive, neutral and negative articles about this stock (Stage 2 model, my own labels where they exist). "
             "The white lines show the same shares for all market news, so you can see if this stock gets better or worse news than average.")
    with r, card_box("st_t"):
        t_ = tc.iloc[::-1]
        fig = go.Figure(go.Bar(x=t_.values, y=t_.index, orientation="h", marker_color=CYAN, text=t_.values, textposition="outside"))
        fig.update_layout(title=f"In which topics does {code} appear?", xaxis=dict(range=[0, t_.max() * 1.25]))
        plot(style(fig, 330, False), "The K-Means topics of the market articles that mention this stock. One dominant topic means the stock is discussed "
             "in one context only.")
    l, r = st.columns([1, 1.3])
    with l, card_box("st_n"):
        nb = sub["codes"].explode().value_counts().drop(code, errors="ignore").head(8).iloc[::-1]
        if len(nb):
            fig = go.Figure(go.Bar(x=nb.values, y=nb.index, orientation="h", marker_color="#7C9CFF", text=nb.values, textposition="outside"))
            fig.update_layout(title=f"Mentioned together with {code}", xaxis=dict(range=[0, nb.max() * 1.25]))
            plot(style(fig, 330, False), "Stocks that appear in the same market article as this stock, and how often. These are its links in the "
                 "network on the Market Map page.")
            st.markdown("Open: " + " · ".join(stock_link(n) for n in nb.index[::-1]), unsafe_allow_html=True)
        else:
            note(f"{code} is never mentioned in the same article as another stock code.")
    with r:
        rows = "".join(f'<div class="nrow" style="grid-template-columns:1fr 120px 76px 56px"><div class="tt">{escape_html(t_)}</div>'
                       f'<div class="m">{tp}</div><div><span style="font-size:.74rem;font-weight:700;color:{SENT.get(s_, MUTED)}">{s_}</span></div>'
                       f'<div><a href="{lk}" target="_blank" style="color:{CYAN};text-decoration:none">Open ↗</a></div></div>'
                       for t_, tp, s_, lk in sub[["title", "topic", "sentiment", "link"]].head(8).itertuples(index=False))
        st.markdown(f'<div class="sec" style="margin-top:4px"><div class="h" style="font-size:1.1rem">Headlines</div><span>{len(sub)} articles</span></div>{rows}',
                    unsafe_allow_html=True)


def results_stage3_tab():
    s3 = R.get("stage3")
    if not s3:
        note("Run notebook 04 to create the Stage 3 results.")
        return
    m_, words, sizes, pr, G = market_map("train")
    kpis([("Topics (k)", f"{s3['k']}", "chosen from elbow, silhouette and readability", True), ("Silhouette at k=8", f"{s3['silhouette_k']:.3f}", "low: news topics overlap", False),
          ("Stability (ARI)", f"{s3['ari_mean']:.2f}", f"5 random starts · lowest {s3['ari_min']:.2f}", False),
          ("Stock network", f"{s3['n_stocks']} · {s3['n_links']}", "stocks · links", False)])
    l, r = st.columns(2)
    with l, card_box("elb"):
        fig = go.Figure(go.Scatter(x=s3["k_range"], y=s3["inertia"], mode="lines+markers", line=dict(color=CYAN, width=2.5)))
        fig.add_vline(x=s3["k"], line=dict(color=SENT["negative"], dash="dash"))
        fig.update_layout(title="Elbow · inertia per number of topics", xaxis_title="k (number of topics)")
        plot(style(fig, 340, False), "Inertia is how far articles are from the centre of their group. It always falls when k grows; an 'elbow' would show "
             "where adding groups stops helping. Here it falls almost evenly, so there is no clear elbow.")
    with r, card_box("sil"):
        fig = go.Figure(go.Scatter(x=s3["k_range"], y=s3["silhouette"], mode="lines+markers", line=dict(color="#7C9CFF", width=2.5)))
        fig.add_vline(x=s3["k"], line=dict(color=SENT["negative"], dash="dash"))
        fig.update_layout(title="Silhouette score per number of topics", xaxis_title="k (number of topics)")
        plot(style(fig, 340, False), "From −1 to 1: how much closer an article is to its own group than to the next group. Values below 0.1 mean the topics "
             "overlap, which is normal for news (one article can be about the rupiah and about stocks). It keeps rising slowly, so k = 8 is chosen as a "
             "compromise: 8 groups that can each be read and named clearly.")
    l, r = st.columns([1.2, 1])
    with l, card_box("tsz"):
        t_ = sizes.iloc[::-1]
        fig = go.Figure(go.Bar(x=t_.values, y=t_.index, orientation="h", marker_color=CYAN, text=t_.values, textposition="outside"))
        fig.update_layout(title="Articles per topic", xaxis=dict(range=[0, t_.max() * 1.18]))
        plot(style(fig, 360, False), "How many of the 967 market articles fall into each topic. The large 'Government & economy' group collects general "
             "economic news without one clear subject.")
    with r:
        for h_, t_ in [("Why unsupervised?", "There are no topic labels. K-Means finds groups of articles that use similar words; a human only names them afterwards."),
                       ("Why LSA first?", f"TF-IDF has thousands of sparse columns, so every article looks far from every other. LSA compresses it to 100 "
                        f"dimensions ({s3['lsa_variance']:.0%} of the variance) before K-Means."),
                       ("Honest limit", "The silhouette is low and the choice of k is partly a judgement. The network only uses the "
                        f"{s3['articles_with_two']} articles that name two or more stocks, and it shows attention, not prices.")]:
            st.markdown(f'<div class="answer" style="margin-bottom:12px;height:auto"><div class="q">{h_}</div><div class="e" style="margin-top:6px">{t_}</div></div>',
                        unsafe_allow_html=True)


# Stage 3 data is cheap now (topics come from notebooks 04 and 05); K-Means itself is only fitted if the saved topic model is missing


# ================================================================== REAL CASE · unseen data of the second crawl (notebook 05)
OUTLET_SHORT = {"antaranews": "Antara", "detik": "Detik", "bisnis": "Bisnis", "cnbcindonesia": "CNBC", "kontan": "Kontan", "other": "Other"}


def day_label(d):
    return f"{int(d[8:])} Aug" if isinstance(d, str) and d.startswith("2026-08") else d


def page_unseen():
    topbar()
    rc_, RC = realcase()
    f = RC["funnel"]
    ptitle("Real case · new data", "Unseen Data", "1–4 Aug 2026 · not used in training · models applied, not retrained.")
    flow = [("crawled", f["crawled"], False), ("unique", f["unique"], False), ("already in training", -f["already in training"], False),
            ("unseen", f["unseen"], True), ("market news", RC["market_articles"], False)]
    steps = '<span style="color:#3d5b6c;font-size:1.2rem">›</span>'.join(
        f'<div style="flex:1;background:rgba(255,255,255,0.03);border:1px solid {BORDER};border-radius:12px;padding:12px 14px">'
        f'<div style="font-size:1.35rem;font-weight:700;color:{CYAN if hl else TEXT}">{"−" if v < 0 else ""}{abs(v):,}</div><div style="font-size:.78rem;color:{MUTED}">{k}</div></div>'
        for k, v, hl in flow)
    st.markdown(f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:16px">{steps}</div>', unsafe_allow_html=True)
    sent = RC["sentiment"]
    kpis([("Unseen articles", f"{f['unseen']:,}", f"{len(RC['outlets'])} outlets · {len(RC['days'])} days", False),
          ("Market news", f"{RC['market_articles']:,}", f"{RC['market_articles'] / f['unseen']:.1%}", True),
          ("Positive (predicted)", f"{sent['positive'] / sum(sent.values()):.0%}", f"training: {(mk['sentiment'] == 'positive').mean():.0%}", False),
          ("Stocks", f"{RC['n_stocks']}", f"{RC['n_links']:,} links", False)])
    l, r = st.columns(2)
    with l, card_box("rc_day"):
        days = sorted(RC["days"])
        fig = go.Figure()
        fig.add_bar(y=[day_label(d) for d in days], x=[RC["days"][d]["market"] for d in days], name="market", orientation="h", marker_color=CYAN)
        fig.add_bar(y=[day_label(d) for d in days], x=[RC["days"][d]["articles"] - RC["days"][d]["market"] for d in days], name="other",
                    orientation="h", marker_color="#2A4A55")
        fig.update_layout(barmode="stack", title="Articles per day", yaxis=dict(autorange="reversed"))
        plot(style(fig, 320), "Publication date (published_at) of the unseen articles. Market = Stage 1 answer (the URL label where it exists).")
    with r, card_box("rc_out"):
        o_ = pd.Series(RC["outlets"]).sort_values()
        fig = go.Figure(go.Bar(x=o_.values, y=[OUTLET_SHORT.get(k, k) for k in o_.index], orientation="h", marker_color="#04B6CC",
                               text=[f"{v:,}" for v in o_.values], textposition="outside"))
        fig.update_layout(title="Articles per outlet", xaxis=dict(range=[0, o_.max() * 1.2]))
        plot(style(fig, 320, False), "Number of unseen articles per news portal.")
    l, r = st.columns(2)
    with l, card_box("rc_sent"):
        days = sorted(RC["sentiment_by_day"])
        fig = go.Figure()
        for s_ in ["positive", "neutral", "negative"]:
            fig.add_bar(y=[day_label(d) for d in days], x=[RC["sentiment_by_day"][d].get(s_, 0) for d in days], name=s_, orientation="h",
                        marker_color=SENT[s_])
        fig.update_layout(barmode="stack", title="Predicted sentiment per day", yaxis=dict(autorange="reversed"))
        plot(style(fig, 320), "Sentiment predicted by the Stage 2 model. These articles have no human labels, so this is a prediction, not a score.")
    with r, card_box("rc_stk"):
        t_ = pd.Series(RC["top_stocks"]).head(10).iloc[::-1]
        fig = go.Figure(go.Bar(x=t_.values, y=t_.index, orientation="h", marker_color=CYAN, text=t_.values, textposition="outside"))
        fig.update_layout(title="Most mentioned stocks", xaxis=dict(range=[0, t_.max() * 1.2]))
        plot(style(fig, 320, False), "Stock codes written as 'Tbk (XXXX)' in the unseen market news. Open the Stock Profile page for any of them.")
    news_library(rc_, "lib_real", "Unseen news library")


def page_check():
    topbar()
    rc_, RC = realcase()
    s1 = RC["stage1"]
    a_ = s1["august_test"]
    ptitle("Real case · Stage 1 on new data", "New-Data Check", f"{s1['n_labeled']:,} unseen articles with a URL label.")
    lc = s1.get("label_check")
    items = [("F1 · August test", f"{a_['f1']:.3f}", "333 articles", False),
             ("F1 · unseen · URL labels", f"{s1['f1']:.3f}", f"{s1['n_labeled']:,} articles", not lc)]
    if lc:
        items += [("F1 · after human check", f"{lc['f1']:.3f}", "upper estimate · no retraining", True),
                  ("Disagreements checked", f"{lc['model_right']} / {lc['reviewed']}", f"model right · URL right in {lc['url_right']}", False)]
    else:
        items += [("Change", f"{s1['f1'] - a_['f1']:+.3f}", f"precision {s1['precision']:.2f} · recall {s1['recall']:.2f}", False)]
    kpis(items)
    l, r = st.columns(2)
    with l, card_box("chk_cm"):
        cm_ = np.array(s1["confusion"])
        fig = go.Figure(go.Heatmap(z=cm_, x=["pred. other", "pred. market"], y=["other", "market"], text=[[f"{v:,}" for v in row] for row in cm_],
                                   texttemplate="%{text}", textfont=dict(size=16, color="#0B2420" if is_light() else "#E9F0F4"), colorscale=[[0, "#E6F4F2"], [1, "#7FD3C7"]] if is_light() else [[0, "#0E2A33"], [1, "#1F8F80"]], showscale=False))
        fig.update_layout(title="Confusion matrix", yaxis=dict(autorange="reversed"))
        plot(style(fig, 320, False), f"Rows: the URL label. Columns: the model (cut-off {THR:.2f}). {cm_[0, 1]} false alarms and {cm_[1, 0]} missed "
             f"market articles out of {cm_.sum():,}.")
    with r, card_box("chk_out"):
        o_ = pd.DataFrame(s1["outlets"]).sort_values("f1")
        fig = go.Figure(go.Bar(x=o_["f1"], y=[OUTLET_SHORT.get(k, k) for k in o_["outlet"]], orientation="h", text=[f"{v:.2f}" for v in o_["f1"]],
                               textposition="outside", marker_color=[SENT["negative"] if v < 0.8 else CYAN for v in o_["f1"]]))
        fig.update_layout(title="F1 per outlet", xaxis=dict(range=[0, 1.12]))
        plot(style(fig, 320, False), "Outlets with at least 20 market articles. Detik mixes market and non-market news on one website, so its URL labels are "
             "less reliable: the same weak spot as in training.")
    rows = [(r_["title"], f"other · {r_['domain']}", f"market {r_['prob_market']:.0%}") for r_ in s1["false_alarms"][:3]] + \
           [(r_["title"], f"market · {r_['domain']}", f"other {1 - r_['prob_market']:.0%}") for r_ in s1["missed"][:2]]
    html = "".join(f'<div class="nrow" style="grid-template-columns:1fr 210px 110px"><div class="tt">{escape_html(t_)}</div>'
                   f'<div class="m" style="color:{SENT["negative"]}">{u_}</div><div class="m" style="color:{SENT["positive"]}">{m_}</div></div>'
                   for t_, u_, m_ in rows)
    st.markdown(f'<div class="sec"><div class="h" style="font-size:1.1rem">Top “mistakes”</div><span>URL label vs model</span></div>{html}',
                unsafe_allow_html=True)
    if lc:
        note(f"Holds up on new data. The 124 Detik disagreements were checked by hand without seeing either answer: the model was right in "
             f"{lc['model_right']}, the URL label in {lc['url_right']}. With the corrected labels F1 is {lc['f1']:.3f} (Detik {lc['detik_f1']:.2f}). "
             f"Only disagreements were checked, so the true score lies between {s1['f1']:.3f} and {lc['f1']:.3f}.")
    else:
        note("Holds up on new data. The weak spot is Detik, as in training — and several top “mistakes” are wrong URL labels, not model errors.")


ROUTES = {"Overview": page_overview, "Workflow": page_workflow, "Data Source": page_data_source, "EDA": page_eda,
          "Tools": page_tools, "Market Map": page_market_map, "Stock Profile": page_stock, "Model Results": page_results, "Test News": page_test,
          "Unseen Data": page_unseen, "New-Data Check": page_check}
ROUTES[st.session_state.page]()
st.sidebar.caption(f"Page built in {time.time() - _T0:.1f} s on the server")
