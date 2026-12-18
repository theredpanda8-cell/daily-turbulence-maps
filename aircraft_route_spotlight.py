import datetime
import os
import textwrap
import matplotlib.pyplot as plt
import matplotlib.patches as patches

# --- COLOR PALETTE (Matches hub_coffee_forecast.py) ---
BG_COLOR = "#0D1520"
CARD_BG = "#162233"
TEXT_MAIN = "#F1F5F9"
TEXT_MUTED = "#94A3B8"
ACCENT_GOLD = "#F59E0B"
ACCENT_BLUE = "#38BDF8"

# --- CURATED SPOTLIGHT LIBRARY (Alternates Aircraft & Routes) ---
SPOTLIGHTS = [
    {
        "type": "ROUTE SPOTLIGHT",
        "badge_color": ACCENT_BLUE,
        "code": "SIN → JFK",
        "title": "World's Longest Flight",
        "subtitle": "Singapore Airlines SQ24  •  Airbus A350-900ULR",
        "stats": [
            ("DISTANCE", "9,537 mi"),
            ("FLIGHT TIME", "~18h 40m"),
            ("CRUISE ALT", "41,000 ft"),
            ("SEATS", "161 (No Econ)"),
        ],
        "coffee_pairing": "Cold Brew + Double Espresso",
        "coffee_note": "Pace yourself—that's nearly two sunrises.",
        "fact": (
            "There are zero standard economy seats on this ultra-long-range jet—only "
            "Business and Premium Economy. Its modified fuel system carries enough "
            "Jet-A to stay airborne for nearly 20 hours straight."
        ),
        "window_tip": "Sit on the left side (A seats) for polar aurora views on winter night crossings.",
        "caption_hook": "18 hours and 40 minutes in the sky. Would you take a flight with no economy class?",
    },
    {
        "type": "AIRCRAFT SPOTLIGHT",
        "badge_color": ACCENT_GOLD,
        "code": "B787-9",
        "title": "Boeing 787-9 Dreamliner",
        "subtitle": "The Jet-Lag Buster  •  Widebody Twinjet",
        "stats": [
            ("MAX RANGE", "8,710 mi"),
            ("CRUISE SPEED", "Mach 0.85"),
            ("WINGSPAN", "197 ft"),
            ("CABIN ALT", "6,000 ft"),
        ],
        "coffee_pairing": "Oat Milk Flat White",
        "coffee_note": "Smooth cabin pressure keeps the flavor bright.",
        "fact": (
            "Built mostly from carbon-fiber composites, the 787 pressurizes its cabin to "
            "6,000 ft instead of the usual 8,000 ft and keeps humidity higher. That's why "
            "you step off feeling less dried out—and why its wings visibly flex upward in flight."
        ),
        "window_tip": "Its massive dimmable windows have no plastic shades—the tint darkens electronically.",
        "caption_hook": "Ever notice how much better you feel after landing on a Dreamliner? It's all about cabin pressure.",
    },
    {
        "type": "ROUTE SPOTLIGHT",
        "badge_color": ACCENT_BLUE,
        "code": "WRY → PPW",
        "title": "World's Shortest Flight",
        "subtitle": "Loganair  •  Britten-Norman BN-2 Islander",
        "stats": [
            ("DISTANCE", "1.7 mi"),
            ("FLIGHT TIME", "~90 sec"),
            ("RECORD TIME", "53 sec"),
            ("AIRCRAFT", "BN-2 (8 Seats)"),
        ],
        "coffee_pairing": "Single Espresso Shot",
        "coffee_note": "Drink it at the gate—you won't have time onboard.",
        "fact": (
            "Connecting Westray and Papa Westray in Scotland's Orkney Islands, this hop "
            "is shorter than the main runway at most major international airports. "
            "With a strong tailwind, the pilots have landed it in under one minute."
        ),
        "window_tip": "Every seat is basically a cockpit seat—you can watch the pilots fly straight over the shoulder.",
        "caption_hook": "You barely finish fastening your seatbelt before wheels touch down. 1.7 miles gate-to-gate!",
    },
    {
        "type": "AIRCRAFT SPOTLIGHT",
        "badge_color": ACCENT_GOLD,
        "code": "A350-900",
        "title": "Airbus A350-900",
        "subtitle": "The Whisper-Quiet Racer  •  Widebody Twinjet",
        "stats": [
            ("MAX RANGE", "9,500 mi"),
            ("CRUISE SPEED", "Mach 0.85"),
            ("WINGSPAN", "212 ft"),
            ("CABIN NOISE", "Whisper Quiet"),
        ],
        "coffee_pairing": "Hot Pour-Over Drip",
        "coffee_note": "Quiet enough to actually enjoy the calm.",
        "fact": (
            "Spot it instantly by its signature black 'raccoon mask' around the cockpit "
            "windshield and curved scimitar winglets. Those darkened frames actually help "
            "reduce glare and make maintenance sealing simpler around the glass."
        ),
        "window_tip": "The tail camera on the seatback screen is unbeatable during takeoff and landing.",
        "caption_hook": "Raccoon mask + curved winglets = instant runway spotter favorite. Team A350 or Team 787?",
    },
    {
        "type": "ROUTE SPOTLIGHT",
        "badge_color": ACCENT_BLUE,
        "code": "HNL → BOS",
        "title": "Marathon Domestic Hop",
        "subtitle": "Hawaiian Airlines  •  Airbus A330-200",
        "stats": [
            ("DISTANCE", "5,095 mi"),
            ("FLIGHT TIME", "~9h 45m"),
            ("TIME ZONES", "5 Crossed"),
            ("RETURN TIME", "~11h 15m"),
        ],
        "coffee_pairing": "Iced Macadamia Latte",
        "coffee_note": "One last taste of the islands before the Atlantic.",
        "fact": (
            "Connecting Honolulu to Boston, this route crosses the Pacific, the entire "
            "continental U.S., and five time zones without a single fuel stop. Eastbound "
            "flights ride the jetstream home up to 90 minutes faster than the westbound slog."
        ),
        "window_tip": "Left side eastbound gives you sweeping views of the Rockies and Great Lakes on clear days.",
        "caption_hook": "5,095 miles and you never even leave the country. Who's done the HNL–BOS marathon?",
    },
    {
        "type": "AIRCRAFT SPOTLIGHT",
        "badge_color": ACCENT_GOLD,
        "code": "A321XLR",
        "title": "Airbus A321XLR",
        "subtitle": "The Narrowbody Game-Changer  •  Single-Aisle",
        "stats": [
            ("MAX RANGE", "5,400 mi"),
            ("FLIGHT TIME", "Up to 11 hrs"),
            ("CABIN WIDTH", "Single Aisle"),
            ("SEATS", "180 – 220"),
        ],
        "coffee_pairing": "Double Americano",
        "coffee_note": "Small plane, big transatlantic energy.",
        "fact": (
            "With a permanent extra fuel tank molded directly behind the wing, this "
            "single-aisle jet unlocks nonstop flights between smaller cities across oceans "
            "that previously couldn't fill a huge widebody plane."
        ),
        "window_tip": "Check the seat map for lie-flat business pods up front—it flies like a miniature widebody.",
        "caption_hook": "Would you fly 9 hours across an ocean on a single-aisle plane?",
    },
]


def pick_spotlight():
    """Rotates cleanly through SPOTLIGHTS based on day of the year."""
    day_of_year = datetime.datetime.now(datetime.timezone.utc).timetuple().tm_yday
    return SPOTLIGHTS[day_of_year % len(SPOTLIGHTS)]


def generate_card(
    output_img="latest/aircraft_route_spotlight.png",
    output_caption="latest/spotlight_caption.txt",
):
    item = pick_spotlight()

    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=BG_COLOR)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=BG_COLOR)
    ax.set_xlim(0, 1080)
    ax.set_ylim(0, 1350)
    ax.axis("off")

    # Header
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%b %d, %Y")
    ax.text(60, 1265, "JETSTREAM CAFE", fontsize=20, fontweight="bold", color=ACCENT_GOLD)
    ax.text(1020, 1265, now_str, fontsize=16, color=TEXT_MUTED, ha="right")

    # Spotlight type badge
    badge_w = 270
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

    # Hero Code / Route
    ax.text(60, 1070, item["code"], fontsize=64, fontweight="bold", color=TEXT_MAIN)
    ax.text(60, 1005, item["title"], fontsize=32, fontweight="bold", color=ACCENT_GOLD)
    ax.text(60, 960, item["subtitle"], fontsize=18, color=TEXT_MUTED)

    # Divider
    ax.plot([60, 1020], [925, 925], color="#283548", linewidth=2)

    # 2x2 Stats Grid
    card_w, card_h = 460, 125
    x_positions = [60, 560]
    y_positions = [765, 615]

    for idx, (label, val) in enumerate(item["stats"]):
        col = idx % 2
        row = idx // 2
        x, y = x_positions[col], y_positions[row]

        rect = patches.FancyBboxPatch(
            (x, y), card_w, card_h,
            boxstyle="round,pad=0,rounding_size=16",
            facecolor=CARD_BG, edgecolor="#26364D", linewidth=1.5
        )
        ax.add_patch(rect)
        ax.text(x + 28, y + 82, label, fontsize=13, fontweight="bold", color=TEXT_MUTED)
        ax.text(x + 28, y + 32, val, fontsize=30, fontweight="bold", color=TEXT_MAIN)

    # Fun Fact Box (widened wrap + smaller font so it stays neatly inside)
    fact_box = patches.FancyBboxPatch(
        (60, 355), 960, 225,
        boxstyle="round,pad=0,rounding_size=18",
        facecolor=CARD_BG, edgecolor="#26364D", linewidth=1.5
    )
    ax.add_patch(fact_box)
    ax.text(90, 540, "WHY IT'S COOL", fontsize=14, fontweight="bold", color=ACCENT_GOLD)
    wrapped_fact = textwrap.fill(item["fact"], width=64)
    ax.text(90, 508, wrapped_fact, fontsize=17, color=TEXT_MAIN, va="top", linespacing=1.35)

    # Seat / Window Tip Box (adjusted spacing for clean 2-line fit)
    tip_box = patches.FancyBboxPatch(
        (60, 235), 960, 95,
        boxstyle="round,pad=0,rounding_size=14",
        facecolor="#122133", edgecolor=ACCENT_BLUE, linewidth=1.5
    )
    ax.add_patch(tip_box)
    ax.text(90, 302, "PRO WINDOW / SEAT TIP", fontsize=12, fontweight="bold", color=ACCENT_BLUE)
    wrapped_tip = textwrap.fill(item["window_tip"], width=76)
    ax.text(90, 266, wrapped_tip, fontsize=15, color=TEXT_MAIN, va="center", linespacing=1.25)

    # Coffee Pairing Strip
    coffee_box = patches.FancyBboxPatch(
        (60, 105), 960, 105,
        boxstyle="round,pad=0,rounding_size=14",
        facecolor="#1F1B14", edgecolor=ACCENT_GOLD, linewidth=1.5
    )
    ax.add_patch(coffee_box)
    ax.text(90, 172, "JETSTREAM COFFEE PAIRING", fontsize=12, fontweight="bold", color=ACCENT_GOLD)
    ax.text(90, 134, item["coffee_pairing"], fontsize=22, fontweight="bold", color=TEXT_MAIN)
    ax.text(990, 138, item["coffee_note"], fontsize=14, color=TEXT_MUTED, ha="right")

    # Footer
    ax.text(
        540, 50,
        "Follow @jetstreamcafe for daily turbulence maps, hub weather & aviation brews",
        fontsize=13, color=TEXT_MUTED, ha="center"
    )

    os.makedirs(os.path.dirname(output_img), exist_ok=True)
    plt.savefig(output_img, facecolor=BG_COLOR, dpi=100)
    plt.close(fig)

    # Ready-to-post Instagram caption
    caption = (
        f"✈️ {item['type']}: {item['code']} — {item['title']}\n"
        f"{item['subtitle']}\n\n"
        f"{item['caption_hook']}\n\n"
        f"{item['fact']}\n\n"
        f"☕ Paired with: {item['coffee_pairing']} ({item['coffee_note']})\n"
        f"🪟 Seat tip: {item['window_tip']}\n\n"
        "#aviation #avgeek #jetstreamcafe #flightcrew #coffeeandplanes #travelhacks #planespotting"
    )
    with open(output_caption, "w", encoding="utf-8") as f:
        f.write(caption)

    print(f"Saved {output_img} and {output_caption}")


if __name__ == "__main__":
    generate_card()
