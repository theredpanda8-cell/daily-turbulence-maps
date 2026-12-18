import datetime
import os
import textwrap
import matplotlib.pyplot as plt
import matplotlib.patches as patches

# --- COLOR PALETTE (Matches hub_coffee_forecast.py & aircraft_route_spotlight.py) ---
BG_COLOR = "#0D1520"
CARD_BG = "#162233"
TEXT_MAIN = "#F1F5F9"
TEXT_MUTED = "#94A3B8"
ACCENT_GOLD = "#F59E0B"
ACCENT_BLUE = "#38BDF8"
ACCENT_GREEN = "#22C55E"

# --- CURATED LIBRARY (Alternates Terminal Caffeine & Airport Hacks) ---
CARDS = [
    {
        "type": "TERMINAL CAFFEINE",
        "badge_color": ACCENT_GOLD,
        "code": "PDX",
        "title": "Stumptown Coffee Roasters",
        "subtitle": "Portland International  •  Concourse C & Pre-Security",
        "body_title": "WHY IT'S WORTH THE STOP",
        "body": (
            "PDX enforces 'street pricing' across the airport—meaning you pay the exact "
            "same price for a latte at the gate as you would downtown. Grab a fresh "
            "pour-over or canned cold brew without the usual airport markup."
        ),
        "pro_tip_title": "PRO TIP",
        "pro_tip": "Keep an eye out for the new mass-timber main terminal ceiling while you sip.",
        "order_label": "GO-TO ORDER",
        "order": "Hair Bender Drip or Nitro Cold Brew",
        "caption_hook": "Airport coffee that doesn't charge airport prices? Yes, please.",
    },
    {
        "type": "AIRPORT HACK",
        "badge_color": ACCENT_BLUE,
        "code": "TSA TIP",
        "title": "The Frozen Coffee Trick",
        "subtitle": "Clearing Security  •  Liquids Rule Workaround",
        "body_title": "HOW IT WORKS",
        "body": (
            "You can bring your favorite homemade iced latte or cold brew right through "
            "security—as long as it is completely frozen solid at the checkpoint. Once "
            "you're past TSA, let it thaw on the walk to your gate."
        ),
        "pro_tip_title": "WATCH OUT",
        "pro_tip": "If there's melted liquid slush at the bottom, TSA may ask you to toss it.",
        "order_label": "BEST FOR",
        "order": "Early morning departures & long layovers",
        "caption_hook": "Hate paying $8 for airport iced coffee? Freeze it solid the night before.",
    },
    {
        "type": "TERMINAL CAFFEINE",
        "badge_color": ACCENT_GOLD,
        "code": "SFO",
        "title": "Ritual Coffee Roasters",
        "subtitle": "San Francisco International  •  Terminal 2 (Post-Security)",
        "body_title": "WHY IT'S WORTH THE STOP",
        "body": (
            "Skip the long chain lines in the main food court and head to Terminal 2. "
            "Ritual pulls consistently great espresso with bright single-origin beans—"
            "a lifesaver before a long transpacific or eastbound red-eye."
        ),
        "pro_tip_title": "PRO TIP",
        "pro_tip": "T2 also has some of the cleanest water-bottle refill stations in the airport.",
        "order_label": "GO-TO ORDER",
        "order": "Cortado or Seasonal Single-Origin Pour-Over",
        "caption_hook": "Passing through SFO? Skip the big green mermaid and hit Terminal 2.",
    },
    {
        "type": "AIRPORT HACK",
        "badge_color": ACCENT_BLUE,
        "code": "GATE HACK",
        "title": "Check Your Incoming Tail",
        "subtitle": "Beat Delays Before the Board Updates",
        "body_title": "HOW IT WORKS",
        "body": (
            "Airlines sometimes wait to announce a delay until boarding time. Check the "
            "'Where is my plane?' feature in the airline app (or FlightAware / Flightradar24) "
            "to see if your aircraft has actually taken off from its previous city."
        ),
        "pro_tip_title": "PRO TIP",
        "pro_tip": "If your incoming plane hasn't departed yet, you usually have time to rebook first.",
        "order_label": "BEST FOR",
        "order": "Tight connections & bad-weather hubs",
        "caption_hook": "Know your flight is delayed before the gate agent even announces it.",
    },
    {
        "type": "TERMINAL CAFFEINE",
        "badge_color": ACCENT_GOLD,
        "code": "HNL",
        "title": "Kona Coffee Purveyors",
        "subtitle": "Daniel K. Inouye International  •  Terminal 2",
        "body_title": "WHY IT'S WORTH THE STOP",
        "body": (
            "If you want one last taste of real island coffee before heading to the "
            "mainland, skip the generic kiosks. Pair a smooth 100% Kona espresso with "
            "a flaky black sesame kouign-amann for the gate."
        ),
        "pro_tip_title": "PRO TIP",
        "pro_tip": "Lines can build quickly before evening mainland banks—give yourself 10 minutes.",
        "order_label": "GO-TO ORDER",
        "order": "Iced Kona Latte + Black Sesame Pastry",
        "caption_hook": "One last sip of Hawaiʻi before wheels up from HNL.",
    },
    {
        "type": "AIRPORT HACK",
        "badge_color": ACCENT_BLUE,
        "code": "PACKING",
        "title": "The Power-Outlet Lifesaver",
        "subtitle": "Charging at Crowded Gates",
        "body_title": "HOW IT WORKS",
        "body": (
            "Old airport wall outlets are notoriously loose and drop heavy brick chargers. "
            "Pack a lightweight, universal travel adapter or a slim 3-outlet cube—the "
            "snugger prongs grip worn outlets and let you share one plug with fellow flyers."
        ),
        "pro_tip_title": "PRO TIP",
        "pro_tip": "Always carry a short 6-inch USB-C cable for cramped seatback charging ports.",
        "order_label": "BEST FOR",
        "order": "Work trips & full-capacity holiday gates",
        "caption_hook": "Nothing ruins a layover faster than a charger that keeps falling out of the wall.",
    },
]


def pick_card():
    """Rotates cleanly through CARDS based on day of the year."""
    day_of_year = datetime.datetime.now(datetime.timezone.utc).timetuple().tm_yday
    return CARDS[day_of_year % len(CARDS)]


def generate_card(
    output_img="latest/terminal_caffeine_hack.png",
    output_caption="latest/caffeine_hack_caption.txt",
):
    item = pick_card()

    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=BG_COLOR)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=BG_COLOR)
    ax.set_xlim(0, 1080)
    ax.set_ylim(0, 1350)
    ax.axis("off")

    # Header
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%b %d, %Y")
    ax.text(60, 1265, "JETSTREAM CAFE", fontsize=20, fontweight="bold", color=ACCENT_GOLD)
    ax.text(1020, 1265, now_str, fontsize=16, color=TEXT_MUTED, ha="right")

    # Type badge
    badge_w = 300
    badge = patches.FancyBboxPatch(
        (60, 1185), badge_w, 42,
        boxstyle="round,pad=0,rounding_size=10",
        facecolor=item["badge_color"], edgecolor="none"
    )
    ax.add_patch(badge)
    ax.text(
        60 + badge_w / 2, 1206, item["type"],
        fontsize=14, fontweight="bold", color="#0B111A", ha="center", va="center"
    )

    # Hero Code / Title
    ax.text(60, 1060, item["code"], fontsize=64, fontweight="bold", color=TEXT_MAIN)
    ax.text(60, 995, item["title"], fontsize=30, fontweight="bold", color=ACCENT_GOLD)
    ax.text(60, 948, item["subtitle"], fontsize=18, color=TEXT_MUTED)

    # Divider
    ax.plot([60, 1020], [910, 910], color="#283548", linewidth=2)

    # Main Explanation Card
    body_box = patches.FancyBboxPatch(
        (60, 495), 960, 380,
        boxstyle="round,pad=0,rounding_size=18",
        facecolor=CARD_BG, edgecolor="#26364D", linewidth=1.5
    )
    ax.add_patch(body_box)
    ax.text(95, 825, item["body_title"], fontsize=15, fontweight="bold", color=ACCENT_GOLD)
    wrapped_body = textwrap.fill(item["body"], width=56)
    ax.text(95, 775, wrapped_body, fontsize=21, color=TEXT_MAIN, va="top", linespacing=1.45)

    # Pro Tip Box
    tip_box = patches.FancyBboxPatch(
        (60, 305), 960, 155,
        boxstyle="round,pad=0,rounding_size=16",
        facecolor="#122133", edgecolor=ACCENT_BLUE, linewidth=1.5
    )
    ax.add_patch(tip_box)
    ax.text(95, 415, item["pro_tip_title"], fontsize=14, fontweight="bold", color=ACCENT_BLUE)
    wrapped_tip = textwrap.fill(item["pro_tip"], width=68)
    ax.text(95, 368, wrapped_tip, fontsize=18, color=TEXT_MAIN, va="center", linespacing=1.35)

    # Go-To Order / Best For Strip
    order_box = patches.FancyBboxPatch(
        (60, 125), 960, 145,
        boxstyle="round,pad=0,rounding_size=16",
        facecolor="#1F1B14", edgecolor=ACCENT_GOLD, linewidth=1.5
    )
    ax.add_patch(order_box)
    ax.text(95, 222, item["order_label"], fontsize=13, fontweight="bold", color=ACCENT_GOLD)
    ax.text(95, 170, item["order"], fontsize=24, fontweight="bold", color=TEXT_MAIN)

    # Footer
    ax.text(
        540, 55,
        "Save this for your next flight  •  Follow @jetstreamcafe for daily skies & brews",
        fontsize=13, color=TEXT_MUTED, ha="center"
    )

    os.makedirs(os.path.dirname(output_img), exist_ok=True)
    plt.savefig(output_img, facecolor=BG_COLOR, dpi=100)
    plt.close(fig)

    # Ready-to-post Instagram caption
    caption = (
        f"☕✈️ {item['type']}: {item['code']} — {item['title']}\n\n"
        f"{item['caption_hook']}\n\n"
        f"{item['body']}\n\n"
        f"💡 {item['pro_tip_title']}: {item['pro_tip']}\n"
        f"✅ {item['order_label']}: {item['order']}\n\n"
        "#travelhacks #airportcoffee #jetstreamcafe #avgeek #aviation #flightcrew #frequentflyer"
    )
    with open(output_caption, "w", encoding="utf-8") as f:
        f.write(caption)

    print(f"Saved {output_img} and {output_caption}")


if __name__ == "__main__":
    generate_card()
