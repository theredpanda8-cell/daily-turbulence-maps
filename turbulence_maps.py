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
# 1. Brand Theme: Jetstream Cafe (Cockpit Cyan & Afterburner Red)
# ---------------------------------------------------------------------------
THEME = {
    "bg": "#060b14",          # Deep cockpit black-blue
    "ocean": "#04080f",       # Midnight navy ocean
    "land": "#111c2d",        # Stealth fighter slate
    "coast": "#00d4ff",       # Electric cyan coastlines
    "states": "#1e3a5f",      # Subtle steel-blue state borders
    "mtn_fill": "#192a45",    # Dark mountain shade
    "mtn_edge": "#00b4d8",    # Cyan mountain ridgeline
    "route": "#00d4ff",       # Cyan dashed route arcs
    "text_main": "#f0f9ff",   # Crisp white-ice text
    "text_sub": "#94d2e6",    # Cool cyan-grey subtext
    "accent": "#ff2e43",      # Afterburner neon red
    "badge_bg": "#0b1628",    # Dark HUD pill fill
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

# Coffeehouse-themed severity labels & high-contrast colors
SEVERITY_MAP = {
    "NEG": ("#52b788", "Smooth Sip", 0),
    "LGT": ("#f4c95d", "Light Foam", 1),
    "MOD": ("#e77f3c", "Bumpy Brew", 2),
    "SEV": ("#ff2e43", "Spill Alert", 3),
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
    mod = counts.get("MOD", 0)
    sev = counts.get("SEV", 0) + counts.get("EXTM", 0)

    if sev > 3:
        return (
            "TODAY'S ROAST: DOUBLE-SHOT BUMPS",
            "Mother Nature brought a little extra spice to the upper levels—put a lid on your latte and keep that seatbelt low and tight!",
        )
    if mod > 25:
        return (
            "TODAY'S ROAST: MEDIUM CHOP BLEND",
            "Active sky energy across the U.S. today, with plenty of smooth pockets mixed in with a few bumpy brews.",
        )
    return (
        "TODAY'S ROAST: POUR-OVER SMOOTH",
        "Mostly mellow cruising across the board today—go ahead and trust the tray table with that hot coffee!",
    )

# ---------------------------------------------------------------------------
# 4. Draw Stylized Rocky Mountain Peaks & Shading
# ---------------------------------------------------------------------------
def draw_rocky_mountains(ax):
    rocky_poly = [
        (-115.2, 49.0), (-112.5, 49.0), (-109.5, 45.2),
        (-107.2, 42.5), (-105.0, 40.5), (-104.8, 37.5),
        (-105.8, 34.5), (-107.5, 34.2), (-108.5, 37.5),
        (-109.2, 40.5), (-111.0, 43.2), (-113.8, 46.5),
    ]
    patch = mpatches.Polygon(
        rocky_poly, closed=True,
        facecolor=THEME["mtn_fill"], edgecolor=THEME["mtn_edge"],
        linewidth=0.8, alpha=0.45,
        transform=ccrs.PlateCarree(), zorder=1,
    )
    ax.add_patch(patch)

    peaks = [
        (-113.8, 48.2), (-112.4, 46.7), (-110.8, 44.6),
        (-109.6, 43.2), (-108.1, 41.5), (-106.4, 39.8),
        (-106.2, 38.1), (-107.1, 36.6), (-106.8, 35.1),
    ]
    for lon, lat in peaks:
        xs = np.array([lon - 0.65, lon, lon + 0.65])
        ys = np.array([lat - 0.35, lat + 0.45, lat - 0.35])
        ax.fill(
            xs, ys,
            facecolor="#243b5e", edgecolor=THEME["coast"],
            linewidth=0.7, alpha=0.65,
            transform=ccrs.PlateCarree(), zorder=1.5,
        )

    ax.text(
        -109.7, 41.7, "ROCKY\nMOUNTAINS",
        ha="center", va="center", rotation=-22,
        color=THEME["text_sub"], fontsize=7.5, fontweight="bold",
        family="monospace", alpha=0.55,
        transform=ccrs.PlateCarree(), zorder=1.6,
    )

# ---------------------------------------------------------------------------
# 5. Plot a Single Branded Map (1080x1350 4:5 Portrait for Instagram)
# ---------------------------------------------------------------------------
def plot_map(cfg, df, timestamp_str, roast_badge):
    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=THEME["bg"])

    # Outer double-border HUD frame
    border_outer = mpatches.Rectangle(
        (0.018, 0.015), 0.964, 0.97,
        transform=fig.transFigure, fill=False,
        edgecolor=THEME["accent"], linewidth=1.8, alpha=0.85,
    )
    border_inner = mpatches.Rectangle(
        (0.026, 0.022), 0.948, 0.956,
        transform=fig.transFigure, fill=False,
        edgecolor=THEME["coast"], linewidth=0.6, alpha=0.45,
    )
    fig.add_artist(border_outer)
    fig.add_artist(border_inner)

    # Expanded map area
    ax = fig.add_axes([0.045, 0.165, 0.91, 0.615], projection=ccrs.PlateCarree())
    ax.set_extent(cfg["extent"], crs=ccrs.PlateCarree())

    # Base map styling
    ax.add_feature(cfeature.OCEAN, facecolor=THEME["ocean"])
    ax.add_feature(cfeature.LAND, facecolor=THEME["land"])
    ax.add_feature(cfeature.COASTLINE, edgecolor=THEME["coast"], linewidth=0.9)
    ax.add_feature(cfeature.STATES, edgecolor=THEME["states"], linewidth=0.6)
    ax.add_feature(cfeature.BORDERS, edgecolor=THEME["coast"], linewidth=0.9)

    # Optional Rocky Mountain visual texture & peaks
    if cfg.get("show_rockies"):
        draw_rocky_mountains(ax)

    for spine in ax.spines.values():
        spine.set_edgecolor(THEME["accent"])
        spine.set_linewidth(1.3)
        spine.set_alpha(0.85)

    # Cyan dashed great-circle route lines
    for orig, dest in cfg["routes"]:
        lat1, lon1 = AIRPORTS[orig]
        lat2, lon2 = AIRPORTS[dest]
        ax.plot(
            [lon1, lon2], [lat1, lat2],
            color=THEME["route"], linewidth=1.5, alpha=0.42,
            linestyle="--", transform=ccrs.Geodetic(), zorder=2,
        )

    # Plot live PIREPs with radar-style glow halos
    df_sorted = df.assign(rank=df["severity"].map(lambda s: SEVERITY_MAP[s][2])).sort_values("rank")
    for sev, group in df_sorted.groupby("severity", sort=False):
        color, _, rank = SEVERITY_MAP[sev]
        base_size = 55 + (rank * 28)

        # Outer soft glow halo
        ax.scatter(
            group["longitude"], group["latitude"],
            c=color, s=base_size * 4.5, alpha=0.18,
            edgecolors="none", transform=ccrs.PlateCarree(), zorder=3 + rank,
        )
        # Inner crisp core
        ax.scatter(
            group["longitude"], group["latitude"],
            c=color, s=base_size, alpha=0.95,
            edgecolors=THEME["text_main"], linewidths=0.7,
            transform=ccrs.PlateCarree(), zorder=4 + rank,
        )

    # Airport pins & HUD pill labels
    for code in cfg["airports"]:
        lat, lon = AIRPORTS[code]
        ax.plot(
            lon, lat, marker="o", color=THEME["text_main"],
            markeredgecolor=THEME["bg"], markersize=6,
            transform=ccrs.PlateCarree(), zorder=10,
        )
        ax.text(
            lon + 0.4, lat + 0.4, code,
            color=THEME["text_main"], fontsize=9.8, fontweight="bold",
            family="monospace",
            bbox=dict(
                boxstyle="round,pad=0.22",
                facecolor=THEME["badge_bg"],
                edgecolor=THEME["coast"],
                linewidth=0.9,
                alpha=0.94,
            ),
            transform=ccrs.PlateCarree(), zorder=11,
        )

    # Branded Top Header
    fig.text(
        0.5, 0.935, "JETSTREAM CAFE  •  DAILY SKY FORECAST",
        ha="center", va="center", color=THEME["accent"],
        fontsize=13, fontweight="bold", family="monospace",
    )
    fig.text(
        0.5, 0.892, cfg["title"],
        ha="center", va="center", color=THEME["text_main"],
        fontsize=25, fontweight="bold",
    )
    fig.text(
        0.5, 0.85, f"Live Pilot Reports (PIREPs)   |   {timestamp_str}",
        ha="center", va="center", color=THEME["text_sub"],
        fontsize=13,
    )

    # Slide Counter & Roast Badge resting right above the map
    fig.text(
        0.045, 0.802, f"  {cfg['slide']}  ",
        ha="left", va="center", color=THEME["bg"],
        fontsize=10, fontweight="bold", family="monospace",
        bbox=dict(boxstyle="round,pad=0.25", facecolor=THEME["coast"], edgecolor="none"),
    )
    fig.text(
        0.955, 0.802, f"  {roast_badge}  ",
        ha="right", va="center", color=THEME["text_main"],
        fontsize=10, fontweight="bold", family="monospace",
        bbox=dict(boxstyle="round,pad=0.25", facecolor=THEME["accent"], edgecolor="none"),
    )

    # Live PIREP Count Strip right underneath the map
    counts = df["severity"].value_counts().to_dict()
    stats_line = (
        f"RECENT U.S. REPORTS:   "
        f"Smooth: {counts.get('NEG', 0)}   •   "
        f"Light: {counts.get('LGT', 0)}   •   "
        f"Bumpy: {counts.get('MOD', 0)}   •   "
        f"Severe/Extm: {counts.get('SEV', 0) + counts.get('EXTM', 0)}"
    )
    fig.text(
        0.5, 0.132, stats_line,
        ha="center", va="center", color=THEME["text_main"],
        fontsize=10.5, fontweight="bold", family="monospace",
        bbox=dict(
            boxstyle="round,pad=0.35",
            facecolor=THEME["badge_bg"],
            edgecolor=THEME["states"],
            linewidth=1.0,
        ),
    )

    # Legend below stats strip
    handles = [
        plt.Line2D(
            [0], [0], marker="o", color="none", label=label,
            markerfacecolor=color, markeredgecolor=THEME["text_main"],
            markeredgewidth=0.6, markersize=11.5, linestyle="None",
        )
        for color, label, _ in SEVERITY_MAP.values()
    ]
    fig.legend(
        handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.068),
        ncol=5, frameon=False, labelcolor=THEME["text_main"], fontsize=11.5,
        columnspacing=1.2, handletextpad=0.4,
    )

    # Branded Footer
    fig.text(
        0.5, 0.038,
        "@jetstreamcafe  •  Live Data: NOAA Aviation Weather Center (aviationweather.gov)",
        ha="center", va="center", color=THEME["text_sub"], fontsize=10,
    )

    # Optional: Stamp your Jetstream Cafe profile photo (logo.jpg) into top-left
    try:
        logo_img = plt.imread("logo.jpg")
        logo_ax = fig.add_axes([0.045, 0.855, 0.095, 0.095], anchor="NW", zorder=20)
        logo_ax.imshow(logo_img)
        logo_ax.axis("off")
    except FileNotFoundError:
        pass

    plt.savefig(cfg["filename"], facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Saved {cfg['filename']}")

# ---------------------------------------------------------------------------
# 6. Build a Positive, Lightly Humorous Jetstream Cafe Caption
# ---------------------------------------------------------------------------
def build_caption(df, timestamp_str, roast_badge, vibe):
    counts = df["severity"].value_counts().to_dict()
    smooth = counts.get("NEG", 0)
    light = counts.get("LGT", 0)
    mod = counts.get("MOD", 0)
    sev = counts.get("SEV", 0) + counts.get("EXTM", 0)

    return f"""Jetstream Cafe Daily Sky Report — {timestamp_str}

{roast_badge}
{vibe}

Live PIREP Breakdown (recent pilot reports):
- Smooth Sip: {smooth}
- Light Foam: {light}
- Bumpy Brew: {mod}
- Spill Alert / Hold the Mug: {sev}

Swipe through all 3 maps to check your corridor:
1) Hawaiʻi & Alaska ↔ Mainland
2) West Coast ↔ Midwest
3) Midwest ↔ East Coast

Friendly Reminder: Turbulence is uncomfortable, not unsafe—just potholes in the sky. Modern airliners are built to handle way more bounce than this. Enjoy the view and grab that extra Biscoff cookie!

Where are you flying next? Drop your route below and grab a virtual coffee at the cafe!

#JetstreamCafe #AviationDaily #LiveTurbulence #HawaiiFlights #SmoothSkies #FlightReport #NervousFlyer #AvGeek
"""

# ---------------------------------------------------------------------------
# 7. Main Execution
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    now_hst = datetime.now(timezone.utc).astimezone(ZoneInfo("Pacific/Honolulu"))
    ts = now_hst.strftime("%b %d, %Y • %I:%M %p HST")

    print("Fetching live PIREPs...")
    pireps = fetch_live_pireps()
    print(f"Loaded {len(pireps)} turbulence PIREPs.")

    roast_badge, vibe = get_sky_vibe(pireps)

    for cfg in MAPS:
        plot_map(cfg, pireps, ts, roast_badge)

    caption = build_caption(pireps, ts, roast_badge, vibe)
    with open("instagram_caption.txt", "w", encoding="utf-8") as f:
        f.write(caption)

    print("\n--- INSTAGRAM CAPTION ---")
    print(caption)
