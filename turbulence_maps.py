import gzip
import io
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

# ---------------------------------------------------------------------------
# 1. Brand Theme: Jetstream Cafe Palette & Configuration
# ---------------------------------------------------------------------------
THEME = {
    "bg": "#1a1310",          # Deep espresso canvas
    "ocean": "#141d24",       # Midnight slate ocean
    "land": "#2b211c",        # Warm roasted coffee land
    "coast": "#c7a98c",       # Latte foam coastlines
    "states": "#4a3b34",      # Subtle cocoa state borders
    "mtn_fill": "#3d2f28",    # Subtle mountain shade
    "mtn_edge": "#8f715a",    # Warm sandstone ridgeline
    "route": "#e0a458",       # Caramel route arcs
    "text_main": "#fdf6ec",   # Steamed milk white
    "text_sub": "#d5bda2",    # Oat milk tan
    "accent": "#e0a458",      # Caramel gold
    "badge_bg": "#261c17",    # Espresso card fill
}

AIRPORTS = {
    # Hawaiʻi
    "LIH": (21.9760, -159.3390),
    "HNL": (21.3187, -157.9224),
    "OGG": (20.8986, -156.4305),
    "KOA": (19.7388, -156.0456),
    # Alaska
    "ANC": (61.1743, -149.9985),
    # West Coast & Southwest
    "SEA": (47.4502, -122.3088),
    "PDX": (45.5898, -122.5951),
    "SFO": (37.6213, -122.3790),
    "LAX": (33.9416, -118.4085),
    "SAN": (32.7338, -117.1933),
    "LAS": (36.0840, -115.1537),
    "PHX": (33.4342, -112.0080),
    "SLC": (40.7899, -111.9791),
    # Mountain / Midwest / South Central
    "DEN": (39.8561, -104.6737),
    "DFW": (32.8998, -97.0403),
    "IAH": (29.9902, -95.3368),
    "MSP": (44.8848, -93.2223),
    "ORD": (41.9742, -87.9073),
    "SDF": (38.1744, -85.7364),
    # East Coast & Southeast
    "ATL": (33.6407, -84.4277),
    "MCO": (28.4312, -81.3081),
    "CLT": (35.2140, -80.9431),
    "MIA": (25.7959, -80.2870),
    "RDU": (35.8801, -78.7880),
    "IAD": (38.9531, -77.4565),
    "EWR": (40.6895, -74.1745),
    "JFK": (40.6413, -73.7781),
    "BOS": (42.3656, -71.0096),
}

MAPS = [
    {
        "filename": "map1_hawaii_mainland.png",
        "title": "HAWAIʻI & ALASKA  ↔  MAINLAND",
        "slide": "SLIDE 1 OF 3",
        "extent": [-163, -110, 17, 64],
        "show_rockies": False,
        "airports": [
            "LIH", "HNL", "OGG", "KOA", "ANC",
            "SEA", "PDX", "SFO", "LAX", "SAN", "LAS", "PHX",
        ],
        "routes": [
            ("HNL", "LAX"), ("HNL", "SFO"), ("HNL", "SEA"), ("HNL", "PDX"),
            ("HNL", "SAN"), ("HNL", "LAS"), ("HNL", "PHX"), ("HNL", "ANC"),
            ("OGG", "LAX"), ("OGG", "SFO"), ("LIH", "LAX"), ("KOA", "SFO"),
            ("ANC", "SEA"), ("ANC", "PDX"), ("ANC", "LAX"),
        ],
    },
    {
        "filename": "map2_west_midwest.png",
        "title": "WEST COAST  ↔  MIDWEST",
        "slide": "SLIDE 2 OF 3",
        "extent": [-126, -83, 27, 50],
        "show_rockies": True,
        "airports": [
            "SEA", "PDX", "SFO", "LAX", "SAN", "LAS", "PHX",
            "SLC", "DEN", "DFW", "IAH", "MSP", "ORD", "SDF",
        ],
        "routes": [
            ("SEA", "DEN"), ("SEA", "MSP"), ("SEA", "ORD"),
            ("PDX", "SLC"), ("PDX", "DEN"), ("SFO", "SLC"), ("SFO", "DEN"), ("SFO", "ORD"),
            ("LAX", "SLC"), ("LAX", "DEN"), ("LAX", "DFW"), ("LAX", "IAH"),
            ("SAN", "PHX"), ("LAS", "DEN"), ("PHX", "DFW"), ("PHX", "ORD"),
            ("SLC", "DEN"), ("DEN", "MSP"), ("DEN", "ORD"), ("DEN", "DFW"),
            ("DFW", "IAH"), ("ORD", "SDF"), ("MSP", "ORD"),
        ],
    },
    {
        "filename": "map3_midwest_east.png",
        "title": "MIDWEST  ↔  EAST COAST",
        "slide": "SLIDE 3 OF 3",
        "extent": [-100, -68, 24, 46],
        "show_rockies": False,
        "airports": [
            "MSP", "ORD", "SDF", "DFW", "IAH",
            "ATL", "CLT", "RDU", "MCO", "MIA", "IAD", "EWR", "JFK", "BOS",
        ],
        "routes": [
            ("MSP", "BOS"), ("MSP", "JFK"), ("MSP", "ATL"),
            ("ORD", "BOS"), ("ORD", "EWR"), ("ORD", "JFK"), ("ORD", "IAD"),
            ("ORD", "CLT"), ("ORD", "ATL"), ("ORD", "SDF"),
            ("SDF", "ATL"), ("SDF", "CLT"), ("SDF", "EWR"),
            ("DFW", "ATL"), ("DFW", "CLT"), ("DFW", "MIA"), ("IAH", "ATL"), ("IAH", "MIA"),
            ("ATL", "MCO"), ("ATL", "MIA"), ("ATL", "CLT"), ("ATL", "IAD"), ("ATL", "JFK"),
            ("CLT", "RDU"), ("CLT", "BOS"), ("CLT", "MCO"), ("IAD", "EWR"), ("JFK", "BOS"),
        ],
    },
]

# Coffeehouse-themed severity labels & warm, high-contrast colors
SEVERITY_MAP = {
    "NEG": ("#52b788", "Smooth Sip", 0),
    "LGT": ("#f4c95d", "Light Foam", 1),
    "MOD": ("#e77f3c", "Bumpy Brew", 2),
    "SEV": ("#d64045", "Spill Alert", 3),
    "EXTM": ("#a663cc", "Hold the Mug", 4),
}

# ---------------------------------------------------------------------------
# 2. Fetch Live PIREPs from AviationWeather.gov Cache
# ---------------------------------------------------------------------------
def fetch_live_pireps():
    url = "https://aviationweather.gov/data/cache/aircraftreports.cache.csv.gz"
    headers = {"User-Agent": "JetstreamCafeIGBot/1.0"}
    resp = requests.get(url, headers=headers, timeout=20)
    resp.raise_for_status()

    raw_text = gzip.decompress(resp.content).decode("utf-8", errors="ignore")
    lines = raw_text.splitlines()
    header_idx = next(i for i, line in enumerate(lines) if line.startswith("receipt_time"))

    df = pd.read_csv(
        io.StringIO("\n".join(lines[header_idx:])),
        on_bad_lines="skip",
        engine="python",
    )

    df = df.dropna(subset=["latitude", "longitude"])
    if "turbulence_intensity" in df.columns:
        df["turb_raw"] = df["turbulence_intensity"].fillna("").str.upper()
    else:
        df["turb_raw"] = ""

    def classify_turb(val):
        if "EXTM" in val:
            return "EXTM"
        if "SEV" in val:
            return "SEV"
        if "MOD" in val:
            return "MOD"
        if "LGT" in val:
            return "LGT"
        if "NEG" in val or "SMTH" in val:
            return "NEG"
        return None

    df["severity"] = df["turb_raw"].apply(classify_turb)
    return df.dropna(subset=["severity"]).copy()

# ---------------------------------------------------------------------------
# 3. Determine Today's Coffeehouse Sky Vibe
# ---------------------------------------------------------------------------
def get_sky_vibe(df):
    counts = df["severity"].value_counts().to_dict()
    mod =
