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
        "title": "LIVE SKY REPORT (1/3): HAWAIʻI & ALASKA ↔ MAINLAND",
        "extent": [-163, -110, 17, 64],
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
        "title": "LIVE SKY REPORT (2/3): WEST COAST ↔ MIDWEST",
        "extent": [-126, -83, 27, 50],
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
        "title": "LIVE SKY REPORT (3/3): MIDWEST ↔ EAST COAST",
        "extent": [-100, -68, 24, 46],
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
            color="#a8dadc", linewidth=1.3, alpha=0.45,
            linestyle="--", transform=ccrs.Geodetic(),
        )

    # Plot live PIREPs sorted so higher severity draws on top
    df_sorted = df.assign(rank=df["severity"].map(lambda s: SEVERITY_MAP[s][2])).sort_values("rank")
    for sev, group in df_sorted.groupby("severity", sort=False):
        color, _, rank = SEVERITY_MAP[sev]
        size = 36 + (rank * 18)
        ax.scatter(
            group["longitude"], group["latitude"],
            c=color, s=size, alpha=0.85, edgecolors="white", linewidths=0.4,
            transform=ccrs.PlateCarree(), zorder=4 + rank,
        )

    # Plot airport codes
    for code in cfg["airports"]:
        lat, lon = AIRPORTS[code]
        ax.plot(lon, lat, marker="o", color="white", markersize=5, transform=ccrs.PlateCarree(), zorder=10)
        ax.text(
            lon + 0.4, lat + 0.4, code,
            color="white", fontsize=9.5, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#0b132b", edgecolor="#5bc0be", alpha=0.85),
            transform=ccrs.PlateCarree(), zorder=11,
        )

    # Title & Date Stamp
    plt.suptitle(cfg["title"], color="white", fontsize=19, fontweight="bold", y=0.95)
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
1) Hawaiʻi & Alaska ↔ Mainland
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
