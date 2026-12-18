import datetime
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import requests

# --- HUB CONFIG (ICAO : Display Info) ---
HUBS = {
    "PHNL": {"iata": "HNL", "city": "Honolulu"},
    "KSEA": {"iata": "SEA", "city": "Seattle"},
    "KSFO": {"iata": "SFO", "city": "San Francisco"},
    "KDEN": {"iata": "DEN", "city": "Denver"},
    "KORD": {"iata": "ORD", "city": "Chicago"},
    "KATL": {"iata": "ATL", "city": "Atlanta"},
    "KJFK": {"iata": "JFK", "city": "New York"},
    "KDFW": {"iata": "DFW", "city": "Dallas"},
}

# --- COLOR PALETTE (Dark Cockpit + Aviation Accents) ---
BG_COLOR = "#0D1520"
CARD_BG = "#162233"
TEXT_MAIN = "#F1F5F9"
TEXT_MUTED = "#94A3B8"
ACCENT_GOLD = "#F59E0B"

FLIGHT_CAT_COLORS = {
    "VFR":  "#22C55E",  # Green - Smooth / Clear
    "MVFR": "#3B82F6",  # Blue  - Marginal
    "IFR":  "#EF4444",  # Red   - Low ceilings / rain / fog
    "LIFR": "#D946EF",  # Purple - Soupy / De-icing vibes
}

def c_to_f(temp_c):
    return round((temp_c * 9/5) + 32) if temp_c is not None else None

def recommend_coffee(temp_f, wx_string, wspd, flt_cat):
    """Maps live METAR weather to a Jetstream Cafe drink order."""
    wx = (wx_string or "").upper()
    if any(k in wx for k in ["SN", "FZ", "PL", "GR", "IC"]):
        return "Double Espresso Cortado", "De-icing fuel required"
    if any(k in wx for k in ["TS", "SQ"]):
        return "Quad-Shot Americano", "Brace for bumpy climbs"
    if any(k in wx for k in ["RA", "DZ", "SH"]):
        return "Hot Vanilla Latte", "Cozy gate-delay sipper"
    if flt_cat in ("IFR", "LIFR") or "FG" in wx or "BR" in wx:
        return "Cinnamon Flat White", "Burn through the fog"
    if wspd and wspd >= 18:
        return "Black Cold Brew (Lid On)", "Gusty ramp ops today"
    if temp_f is not None:
        if temp_f >= 78:
            return "Iced Caramel Macchiato", "Warm tarmac, chill brew"
        elif temp_f <= 42:
            return "Hot Dark Roast Drip", "Crisp apron morning"
        elif temp_f >= 65:
            return "Iced Oat Milk Latte", "Cruising-temp perfection"
    return "Classic House Drip", "Clear skies & smooth pours"

def fetch_hub_metars():
    ids = ",".join(HUBS.keys())
    url = f"https://aviationweather.gov/api/data/metar?ids={ids}&format=json"
    headers = {"User-Agent": "JetstreamCafe-WeatherBot/1.0"}
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return {item["icaoId"]: item for item in data}

def generate_card(output_path="latest/hub_coffee_forecast.png"):
    metars = fetch_hub_metars()

    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=BG_COLOR)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=BG_COLOR)
    ax.set_xlim(0, 1080)
    ax.set_ylim(0, 1350)
    ax.axis("off")

    # Header
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%b %d, %Y  •  %H:%MZ")
    ax.text(60, 1265, "JETSTREAM CAFE", fontsize=20, fontweight="bold", color=ACCENT_GOLD)
    ax.text(60, 1205, "Hub Weather & Coffee Forecast", fontsize=34, fontweight="bold", color=TEXT_MAIN)
    ax.text(60, 1165, f"Live METAR Report  |  {now_str}", fontsize=16, color=TEXT_MUTED)

    # Divider line
    ax.plot([60, 1020], [1135, 1135], color="#283548", linewidth=2)

    # Grid of 8 hub cards (2 columns x 4 rows)
    card_w, card_h = 460, 225
    x_positions = [60, 560]
    y_positions = [880, 625, 370, 115]

    hub_list = list(HUBS.keys())
    for idx, icao in enumerate(hub_list):
        col = idx % 2
        row = idx // 2
        x, y = x_positions[col], y_positions[row]

        info = HUBS[icao]
        m = metars.get(icao, {})

        temp_f = c_to_f(m.get("temp"))
        wspd = m.get("wspd") or 0
        wdir = m.get("wdir")
        wgst = m.get("wgst")
        wx_str = m.get("wxString", "")
        flt_cat = m.get("fltCat", "VFR")
        cat_color = FLIGHT_CAT_COLORS.get(flt_cat, "#64748B")

        drink, tagline = recommend_coffee(temp_f, wx_str, wspd, flt_cat)

        # Card background
        rect = patches.FancyBboxPatch(
            (x, y), card_w, card_h,
            boxstyle="round,pad=0,rounding_size=18",
            facecolor=CARD_BG, edgecolor="#26364D", linewidth=1.5
        )
        ax.add_patch(rect)

        # Top-left accent bar matching flight category
        bar = patches.FancyBboxPatch(
            (x + 18, y + card_h - 46), 74, 28,
            boxstyle="round,pad=0,rounding_size=6",
            facecolor=cat_color, edgecolor="none"
        )
        ax.add_patch(bar)
        ax.text(x + 55, y + card_h - 32, flt_cat, fontsize=12, fontweight="bold",
                color="#0B111A", ha="center", va="center")

        # Airport Code & City
        ax.text(x + 22, y + 132, info["iata"], fontsize=30, fontweight="bold", color=TEXT_MAIN)
        ax.text(x + 125, y + 137, info["city"], fontsize=16, color=TEXT_MUTED)

        # Temp & Wind (Right aligned)
        temp_txt = f"{temp_f}°F" if temp_f is not None else "--°F"
        ax.text(x + card_w - 22, y + 168, temp_txt, fontsize=28, fontweight="bold",
                color=TEXT_MAIN, ha="right")
        
        wind_txt = f"{wspd} kt" + (f" G{wgst}" if wgst else "")
        ax.text(x + card_w - 22, y + 135, f"Wind: {wind_txt}", fontsize=14,
                color=TEXT_MUTED, ha="right")

        # Subtle inner divider
        ax.plot([x + 22, x + card_w - 22], [y + 108, y + 108], color="#26364D", linewidth=1)

        # Coffee Prescription
        ax.text(x + 22, y + 72, "PRESCRIBED POUR:", fontsize=11, fontweight="bold", color=ACCENT_GOLD)
        ax.text(x + 22, y + 40, drink, fontsize=19, fontweight="bold", color=TEXT_MAIN)
        ax.text(x + 22, y + 16, tagline, fontsize=13, color=TEXT_MUTED)

    # Footer
    ax.text(540, 52, "Source: AviationWeather.gov METARs  •  Follow @jetstreamcafe for daily skies & brews",
            fontsize=13, color=TEXT_MUTED, ha="center")

    import os
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, facecolor=BG_COLOR, dpi=100)
    plt.close(fig)
    print(f"Saved {output_path}")

if __name__ == "__main__":
    generate_card()
