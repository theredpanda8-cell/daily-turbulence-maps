import gzip
import io
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.pyplot as plt
import pandas as pd
import requests

# ---------------------------------------------------------------------------
# 1. Configuration: Routes & Severity Styling
# ---------------------------------------------------------------------------
AIRPORTS = {
    # Hawaiʻi
    "LIH": (21.9760, -159.3390),
    "HNL": (21.3187, -157.9224),
    "OGG": (20.8986, -156.4305),
    "KOA": (19.7388, -156.0456),
    # West Coast
    "SEA": (47.4502, -122.3088),
    "PDX": (45.5898, -122.5951),
    "SFO": (37.6213, -122.3790),
    "LAX": (33.9416, -118.4085),
    "SAN": (32.7338, -117.1933),
    # Midwest / Mountain
    "DEN": (39.8561, -104.6737),
    "DFW": (32.8998, -97.0403),
    "ORD": (41.9742, -87.9073),
    # East Coast
    "ATL": (33.6407, -84.4277),
    "MIA": (25.7959, -80.2870),
    "JFK": (40.6413, -73.7781),
    "BOS": (42.3656, -71.0096),
}

MAPS = [
    {
        "filename": "map1_hawaii_mainland.png",
        "title": "LIVE SKY REPORT (1/3): HAWAIʻI ↔ MAINLAND",
        "extent": [-163, -114, 17, 50],
        "airports": ["LIH", "HNL", "OGG", "KOA", "SEA", "PDX", "SFO", "LAX", "SAN"],
        "routes": [
            ("HNL", "LAX"), ("HNL", "SFO"), ("HNL", "SEA"), ("HNL", "PDX"),
            ("OGG", "LAX"), ("OGG", "SFO"), ("LIH", "LAX"), ("KOA", "SFO"), ("HNL", "SAN"),
        ],
    },
    {
        "filename": "map2_west_midwest.png",
        "title": "LIVE SKY REPORT (2/3): WEST COAST ↔ MIDWEST",
        "extent": [-126, -85, 29, 50],
        "airports": ["SEA", "SFO", "LAX", "DEN", "DFW", "ORD"],
        "routes": [
            ("SEA", "DEN"), ("SEA", "ORD"), ("SFO", "DEN"),
            ("SFO", "ORD"), ("LAX", "DEN"), ("LAX", "DFW"), ("DEN", "ORD"), ("DEN", "DFW"),
        ],
    },
    {
        "filename": "map3_midwest_east.png",
        "title": "LIVE SKY REPORT (3/3): MIDWEST ↔ EAST COAST",
        "extent": [-100, -68, 24, 46],
        "airports": ["ORD", "DFW", "ATL", "MIA", "JFK", "BOS"],
        "routes": [
            ("ORD", "BOS"), ("ORD", "JFK"), ("ORD", "ATL"),
            ("DFW", "ATL"), ("ATL", "MIA"), ("ATL", "JFK"), ("JFK", "BOS"),
        ],
    },
]

# Severity colors & labels
SEVERITY_MAP = {
    "NEG": ("#2ecc71", "Smooth", 0),
    "LGT": ("#f1c40f", "Light Chop", 1),
    "MOD": ("#e67e22", "Moderate Bumps", 2),
    "SEV": ("#e74c3c", "Severe", 3),
    "EXTM": ("#8e44ad", "Extreme", 4),
}

# ---------------------------------------------------------------------------
# 2. Fetch Live PIREPs from AviationWeather.gov Cache
# ---------------------------------------------------------------------------
def fetch_live_pireps():
    url = "https://aviationweather.gov/data/cache/aircraftreports.cache.csv.gz"
    headers = {"User-Agent": "HawaiiAviationIGBot/1.0 (contact@example.com)"}
    resp = requests.get(url, headers=headers, timeout=20)
    resp.raise_for_status()

    # The cache CSV has metadata header lines before the actual CSV header
    raw_text = gzip.decompress(resp.content).decode("utf-8", errors="ignore")
    lines = raw_text.splitlines()
    header_idx = next(i for i, line in enumerate(lines) if line.startswith("receipt_time"))

    df = pd.read_csv(
        io.StringIO("\n".join(lines[header_idx:])),
        on_bad_lines="skip",
        engine="python",
    )

    # Keep rows with valid lat/lon and turbulence info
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
# 3. Plot a Single Map (1080x1080 Square for Instagram)
# ---------------------------------------------------------------------------
def plot_map(cfg, df, timestamp_str):
    fig = plt.figure(figsize=(10.8, 10.8), dpi=100, facecolor="#0b132b")
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.set_extent(cfg["extent"], crs=ccrs.PlateCarree())

    # Base map styling
    ax.add_feature(cfeature.OCEAN, facecolor="#0f1e3a")
    ax.add_feature(cfeature.LAND, facecolor="#1c2541")
    ax.add_feature(cfeature.COASTLINE, edgecolor="#5bc0be", linewidth=0.8)
    ax.add_feature(cfeature.STATES, edgecolor="#3a506b", linewidth=0.5)
    ax.add_feature(cfeature.BORDERS, edgecolor="#5bc0be", linewidth=0.8)

    # Draw great-circle route lines
    for orig, dest in cfg["routes"]:
        lat1, lon1 = AIRPORTS[orig]
        lat2, lon2 = AIRPORTS[dest]
        ax.plot(
            [lon1, lon2], [lat1, lat2],
            color="#a8dadc", linewidth=1.6, alpha=0.55,
            linestyle="--", transform=ccrs.Geodetic(),
        )

    # Plot live PIREPs sorted so higher severity draws on top
    df_sorted = df.assign(rank=df["severity"].map(lambda s: SEVERITY_MAP[s][2])).sort_values("rank")
    for sev, group in df_sorted.groupby("severity", sort=False):
        color, _, rank = SEVERITY_MAP[sev]
        size = 38 + (rank * 18)
        ax.scatter(
            group["longitude"], group["latitude"],
            c=color, s=size, alpha=0.85, edgecolors="white", linewidths=0.4,
            transform=ccrs.PlateCarree(), zorder=4 + rank,
        )

    # Plot airport codes
    for code in cfg["airports"]:
        lat, lon = AIRPORTS[code]
        ax.plot(lon, lat, marker="o", color="white", markersize=6, transform=ccrs.PlateCarree(), zorder=10)
        ax.text(
            lon + 0.5, lat + 0.5, code,
            color="white", fontsize=11, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="#0b132b", edgecolor="#5bc0be", alpha=0.85),
            transform=ccrs.PlateCarree(), zorder=11,
        )

    # Title & Date Stamp
    plt.suptitle(cfg["title"], color="white", fontsize=20, fontweight="bold", y=0.95)
    ax.set_title(
        f"Live Pilot Reports (PIREPs)  |  {timestamp_str}",
        color="#a8dadc", fontsize=13, pad=12,
    )

    # Legend
    handles = [
        plt.Line2D([0], [0], marker="o", color="w", label=label,
                   markerfacecolor=color, markersize=10, linestyle="None")
        for color, label, _ in SEVERITY_MAP.values()
    ]
    ax.legend(
        handles=handles, loc="lower center", bbox_to_anchor=(0.5, -0.10),
        ncol=5, frameon=False, labelcolor="white", fontsize=11,
    )

    fig.text(
        0.5, 0.02,
        "Data: NOAA Aviation Weather Center (aviationweather.gov)  •  For informational/entertainment use",
        ha="center", color="#8d99ae", fontsize=9,
    )

    plt.tight_layout(rect=[0.02, 0.05, 0.98, 0.92])
    plt.savefig(cfg["filename"], facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Saved {cfg['filename']}")

# ---------------------------------------------------------------------------
# 4. Build a Positive, Lightly Humorous Caption
# ---------------------------------------------------------------------------
def build_caption(df, timestamp_str):
    counts = df["severity"].value_counts().to_dict()
    smooth = counts.get("NEG", 0)
    light = counts.get("LGT", 0)
    mod = counts.get("MOD", 0)
    sev = counts.get("SEV", 0) + counts.get("EXTM", 0)

    if sev > 3:
        vibe = "Mother Nature brought a little extra spice to the upper levels today—keep those seatbelts low and tight!"
    elif mod > 25:
        vibe = "Classic active sky energy across the U.S. today, with plenty of smooth pockets mixed in with a few bumps."
    else:
        vibe = "Mostly mellow cruising across the board today—great weather for trusting the tray table!"

    return f"""Live U.S. & Hawaiʻi Sky Report — {timestamp_str}

Sky Vibe: {vibe}

Live PIREP Breakdown (recent pilot reports):
- Smooth Sailing: {smooth}
- Light Chop: {light}
- Moderate Bumps: {mod}
- Severe / Extreme: {sev}

Swipe through all 3 maps to check your corridor:
1) Hawaiʻi ↔ U.S. Mainland
2) West Coast ↔ Midwest
3) Midwest ↔ East Coast

Friendly Reminder: Turbulence is uncomfortable, not unsafe—just potholes in the sky. Modern airliners are built to handle way more bounce than this. Enjoy the view and grab that extra Biscoff cookie!

Drop your next route below and let's see how the skies are looking!

#AviationDaily #LiveTurbulence #HawaiiFlights #SmoothSkies #FlightReport #NervousFlyer #AvGeek #TravelTips
"""

# ---------------------------------------------------------------------------
# 5. Main Execution
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    now_hst = datetime.now(timezone.utc).astimezone(ZoneInfo("Pacific/Honolulu"))
    ts = now_hst.strftime("%b %d, %Y • %I:%M %p HST")

    print("Fetching live PIREPs...")
    pireps = fetch_live_pireps()
    print(f"Loaded {len(pireps)} turbulence PIREPs.")

    for cfg in MAPS:
        plot_map(cfg, pireps, ts)

    caption = build_caption(pireps, ts)
    with open("instagram_caption.txt", "w", encoding="utf-8") as f:
        f.write(caption)

    print("\n--- INSTAGRAM CAPTION ---")
    print(caption)
