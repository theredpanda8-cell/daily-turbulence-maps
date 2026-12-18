import datetime
import math
import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import requests

# --- COLOR PALETTE (Matches your other Jetstream Cafe cards) ---
BG_COLOR = "#0D1520"
CARD_BG = "#162233"
TEXT_MAIN = "#F1F5F9"
TEXT_MUTED = "#94A3B8"
ACCENT_GOLD = "#F59E0B"
ACCENT_BLUE = "#38BDF8"
ACCENT_GREEN = "#22C55E"
ACCENT_RED = "#EF4444"

# --- CORRIDORS TO SAMPLE (Name, Origin Lat/Lon, Dest Lat/Lon, Dist NM, Est Cruise TAS kt) ---
CORRIDORS = [
    {
        "route": "HNL → LAX",
        "label": "Honolulu to Los Angeles",
        "origin": (21.3187, -157.9225),
        "dest": (33.9416, -118.4085),
        "dist_nm": 2220,
        "tas_kt": 470,
    },
    {
        "route": "SFO → JFK",
        "label": "San Francisco to New York",
        "origin": (37.6213, -122.3790),
        "dest": (40.6413, -73.7781),
        "dist_nm": 2245,
        "tas_kt": 465,
    },
    {
        "route": "LAX → JFK",
        "label": "Los Angeles to New York",
        "origin": (33.9416, -118.4085),
        "dest": (40.6413, -73.7781),
        "dist_nm": 2145,
        "tas_kt": 465,
    },
    {
        "route": "HNL → HND",
        "label": "Honolulu to Tokyo Haneda",
        "origin": (21.3187, -157.9225),
        "dest": (35.5494, 139.7798),
        "dist_nm": 3340,
        "tas_kt": 480,
    },
]


def initial_bearing(lat1, lon1, lat2, lon2):
    """Returns initial bearing in degrees from origin to destination."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlon = math.radians(lon2 - lon1)
    y = math.sin(dlon) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlon)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def sample_midpoint_winds(origin, dest, samples=5):
    """Samples 250 hPa (~34,000 ft) winds along a simple linear path via Open-Meteo."""
    lats, lons = [], []
    # Handle antimeridian cleanly for Pacific routes (e.g., HNL -> HND)
    lon1, lon2 = origin[1], dest[1]
    if abs(lon2 - lon1) > 180:
        if lon2 > lon1:
            lon1 += 360
        else:
            lon2 += 360

    for i in range(1, samples + 1):
        frac = i / (samples + 1)
        lat = origin[0] + (dest[0] - origin[0]) * frac
        lon = lon1 + (lon2 - lon1) * frac
        if lon > 180:
            lon -= 360
        lats.append(round(lat, 2))
        lons.append(round(lon, 2))

    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={','.join(map(str, lats))}"
        f"&longitude={','.join(map(str, lons))}"
        "&hourly=wind_speed_250hPa,wind_direction_250hPa"
        "&wind_speed_unit=kn"
        "&forecast_hours=1"
    )
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    if isinstance(data, dict):
        data = [data]

    track = initial_bearing(origin[0], origin[1], dest[0], dest[1])
    tailwinds = []
    for pt in data:
        wspd = pt["hourly"]["wind_speed_250hPa"][0] or 0
        wdir_from = pt["hourly"]["wind_direction_250hPa"][0] or 0
        # Direction wind is blowing TO
        wdir_to = (wdir_from + 180) % 360
        angle_diff = math.radians(wdir_to - track)
        tailwinds.append(wspd * math.cos(angle_diff))

    avg_tw = round(sum(tailwinds) / len(tailwinds))
    max_wspd = round(max(pt["hourly"]["wind_speed_250hPa"][0] or 0 for pt in data))
    return avg_tw, max_wspd


def calc_time_delta_min(dist_nm, tas_kt, tailwind_kt):
    """Positive = minutes saved; negative = minutes added."""
    still_min = (dist_nm / tas_kt) * 60
    gs = max(tas_kt + tailwind_kt, 250)
    actual_min = (dist_nm / gs) * 60
    return round(still_min - actual_min)


def coffee_verdict(max_tw):
    if max_tw >= 90:
        return "Single Espresso Shot", "Jetstream is ripping—drink fast before descent!"
    if max_tw >= 45:
        return "Double Cortado", "Solid tailwind push across the corridor."
    if max_tw >= 10:
        return "Classic Drip Coffee", "Mild boost—smooth, steady cruising."
    return "Large Iced Latte", "Headwind slog today—plenty of time to sip."


def generate_card(
    output_img="latest/tailwind_express.png",
    output_caption="latest/tailwind_caption.txt",
):
    results = []
    for c in CORRIDORS:
        avg_tw, max_wspd = sample_midpoint_winds(c["origin"], c["dest"])
        delta_min = calc_time_delta_min(c["dist_nm"], c["tas_kt"], avg_tw)
        results.append({
            **c,
            "avg_tw": avg_tw,
            "max_wspd": max_wspd,
            "delta_min": delta_min,
        })

    best = max(results, key=lambda r: r["avg_tw"])
    drink, note = coffee_verdict(best["avg_tw"])

    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=BG_COLOR)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=BG_COLOR)
    ax.set_xlim(0, 1080)
    ax.set_ylim(0, 1350)
    ax.axis("off")

    # Header
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%b %d, %Y  •  %H:%MZ")
    ax.text(60, 1265, "JETSTREAM CAFE", fontsize=20, fontweight="bold", color=ACCENT_GOLD)
    ax.text(60, 1205, "Tailwind Express", fontsize=38, fontweight="bold", color=TEXT_MAIN)
    ax.text(60, 1163, f"Live 34,000 ft (250 hPa) Jetstream Winds  |  {now_str}", fontsize=16, color=TEXT_MUTED)
    ax.plot([60, 1020], [1132, 1132], color="#283548", linewidth=2)

    # 4 Corridor Cards (stacked vertically for clean readability)
    y_positions = [915, 710, 505, 300]
    for idx, r in enumerate(results):
        y = y_positions[idx]
        tw = r["avg_tw"]
        is_tailwind = tw >= 0
        accent = ACCENT_GREEN if is_tailwind else ACCENT_RED
        wind_label = f"+{tw} kt TAILWIND" if is_tailwind else f"{tw} kt HEADWIND"
        time_label = (
            f"~{abs(r['delta_min'])} min faster"
            if r["delta_min"] >= 0
            else f"~{abs(r['delta_min'])} min slower"
        )

        card = patches.FancyBboxPatch(
            (60, y), 960, 178,
            boxstyle="round,pad=0,rounding_size=18",
            facecolor=CARD_BG, edgecolor="#26364D", linewidth=1.5
        )
        ax.add_patch(card)

        # Left color bar
        bar = patches.FancyBboxPatch(
            (60, y), 14, 178,
            boxstyle="round,pad=0,rounding_size=6",
            facecolor=accent, edgecolor="none"
        )
        ax.add_patch(bar)

        # Route & City pair
        ax.text(102, y + 112, r["route"], fontsize=34, fontweight="bold", color=TEXT_MAIN)
        ax.text(102, y + 72, r["label"], fontsize=16, color=TEXT_MUTED)
        ax.text(102, y + 32, f"Peak corridor jet: {r['max_wspd']} kt", fontsize=14, color=ACCENT_BLUE)

        # Right-aligned wind badge & time delta
        badge = patches.FancyBboxPatch(
            (690, y + 102), 298, 48,
            boxstyle="round,pad=0,rounding_size=10",
            facecolor=accent, edgecolor="none"
        )
        ax.add_patch(badge)
        ax.text(839, y + 126, wind_label, fontsize=16, fontweight="bold",
                color="#0B111A", ha="center", va="center")

        ax.text(988, y + 48, time_label, fontsize=22, fontweight="bold",
                color=TEXT_MAIN, ha="right")

    # Coffee Verdict Strip
    coffee_box = patches.FancyBboxPatch(
        (60, 118), 960, 145,
        boxstyle="round,pad=0,rounding_size=16",
        facecolor="#1F1B14", edgecolor=ACCENT_GOLD, linewidth=1.5
    )
    ax.add_patch(coffee_box)
    ax.text(95, 218, f"FASTEST RIDE TODAY: {best['route']}  •  COFFEE CALL", fontsize=13,
            fontweight="bold", color=ACCENT_GOLD)
    ax.text(95, 166, drink, fontsize=25, fontweight="bold", color=TEXT_MAIN)
    ax.text(985, 170, note, fontsize=14, color=TEXT_MUTED, ha="right")

    # Footer
    ax.text(
        540, 52,
        "Data: Open-Meteo 250 hPa Winds Aloft  •  Follow @jetstreamcafe for daily skies & brews",
        fontsize=13, color=TEXT_MUTED, ha="center"
    )

    os.makedirs(os.path.dirname(output_img), exist_ok=True)
    plt.savefig(output_img, facecolor=BG_COLOR, dpi=100)
    plt.close(fig)

    # Ready-to-post caption
    lines = [
        f"• {r['route']}: {'+' if r['avg_tw'] >= 0 else ''}{r['avg_tw']} kt "
        f"({'saves' if r['delta_min'] >= 0 else 'adds'} ~{abs(r['delta_min'])} min)"
        for r in results
    ]
    caption = (
        f"💨 Tailwind Express — Live 34,000 ft Jetstream Report\n\n"
        f"Fastest ride today: {best['route']} ({'+' if best['avg_tw'] >= 0 else ''}{best['avg_tw']} kt average wind)\n\n"
        + "\n".join(lines) + "\n\n"
        f"☕ Coffee Call: {drink} — {note}\n\n"
        "#jetstream #aviation #avgeek #jetstreamcafe #tailwind #flightcrew #travelhacks"
    )
    with open(output_caption, "w", encoding="utf-8") as f:
        f.write(caption)

    print(f"Saved {output_img} and {output_caption}")


if __name__ == "__main__":
    generate_card()
