#AI assisted with use of cloudscraper and beautifulsoup

import cloudscraper
from bs4 import BeautifulSoup
import pandas as pd
import re
from nhlpy import NHLClient
import os

#AI assisted with this section to fix SSL_CERT_FILE error on Windows

if "SSL_CERT_FILE" in os.environ:
    del os.environ["SSL_CERT_FILE"]

df = pd.read_csv('nhl_cap_hits.csv')

client = NHLClient()

# turn the cap hit into a number we can use
# kind of a wonky system to enter parameters where they "Enter" their way through each option

def parse_cap_hit(cap_val):
    if pd.isna(cap_val) or cap_val == "Free Agent":
        return None
    clean_str = re.sub(r'[^\d.]', '', str(cap_val))
    try:
        val = float(clean_str)
        return val if val > 0 else None
    except ValueError:
        return None

#  custom function that lets user skip a filter by pressing Enter
def get_stat_input(prompt_text):
    val = input(prompt_text).strip()
    if not val:
        return None
    try:
        return float(val)
    except ValueError:
        print("Invalid number. Parameter ignored.")
        return None

print("NHL PLAYER CONTRACT & STAT SEARCH")
print("(Press Enter to skip any filter)\n")

# position filter
pos_choice = input("Filter by position (F = Forward [C/LW/RW], D = Defenseman, ALL = Any): ").strip().upper()

# stats filters
min_goals = get_stat_input("Min Goals: ")
max_goals = get_stat_input("Max Goals: ")

min_assists = get_stat_input("Min Assists: ")
max_assists = get_stat_input("Max Assists: ")

min_points = get_stat_input("Min Points: ")
max_points = get_stat_input("Max Points: ")

min_cap = get_stat_input("Min Cap Hit ($): ")
max_cap = get_stat_input("Max Cap Hit ($): ")

# pull all player stats for this season from NHL API
stats = client.stats.skater_stats_summary(
    start_season="20252026",
    end_season="20252026",
    limit=-1
)

processed_players = []

#  go through each player and see if they match the filters
for p in stats:
    pos = p.get('positionCode', '')

    # position
    if pos_choice == 'F' and pos not in ['C', 'LW', 'RW']:
        continue
    elif pos_choice == 'D' and pos != 'D':
        continue

    goals = p.get('goals', 0)
    assists = p.get('assists', 0)
    pts = p.get('points', 0)

    # check the stat ranges
    if min_goals is not None and goals < min_goals: continue
    if max_goals is not None and goals > max_goals: continue

    if min_assists is not None and assists < min_assists: continue
    if max_assists is not None and assists > max_assists: continue

    if min_points is not None and pts < min_points: continue
    if max_points is not None and pts > max_points: continue

    full_name = p.get('skaterFullName')
    gp = p.get('gamesPlayed', 0)

    # check if their cap hit fits the filters
    cap_match = df[df['player_name'].str.lower().str.contains(full_name.lower(), na=False)]
    raw_cap = cap_match.iloc[0]['cap_hit'] if not cap_match.empty else "Free Agent"
    numeric_cap = parse_cap_hit(raw_cap)

    # points scored for every $1M of cap hit
    if numeric_cap is not None:
        if min_cap is not None and numeric_cap < min_cap: continue
        if max_cap is not None and numeric_cap > max_cap: continue

        value_score = pts / (numeric_cap / 1_000_000)
        cap_hit_display = f"${numeric_cap:,.0f}"
    else:
        # skip free agents if the user entered a cap filter
        if min_cap is not None or max_cap is not None:
            continue
        value_score = 0
        cap_hit_display = "Free Agent"

    processed_players.append({
        'name': full_name,
        'pos': pos,
        'gp': gp,
        'goals': goals,
        'assists': assists,
        'points': pts,
        'cap_hit_display': cap_hit_display,
        'value_score': value_score
    })

# sort by Efficiency Score (or Points)
processed_players.sort(key=lambda x: x['value_score'], reverse=True)

# display output (Top 10)
top_10 = processed_players[:10]

print(f"MATCHING PLAYERS ({len(processed_players)} found, showing top {len(top_10)})\n")
for i, p in enumerate(top_10, 1):
    score_str = f"{p['value_score']:.2f} pts/$1M" if p['value_score'] > 0 else "N/A"

    print(f"{i}. {p['name']} ({p['pos']})")
    print(f"   Points:      {p['points']} ({p['goals']}G, {p['assists']}A in {p['gp']} GP)")
    print(f"   Cap Hit:     {p['cap_hit_display']}")
    print(f"   Efficiency:  {score_str}\n")