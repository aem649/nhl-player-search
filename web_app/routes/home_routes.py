import os
import re
import cloudscraper
from bs4 import BeautifulSoup
import pandas as pd
from flask import Blueprint, render_template, request
from nhlpy import NHLClient

# Patch SSL cert environment variable issue on Windows
if "SSL_CERT_FILE" in os.environ:
    del os.environ["SSL_CERT_FILE"]

home_routes = Blueprint("home_routes", __name__)
client = NHLClient()

df = pd.DataFrame()


def load_cap_hits():
    """Loads the saved CSV file into memory."""
    global df
    try:
        df = pd.read_csv('nhl_cap_hits.csv')
    except FileNotFoundError:
        df = pd.DataFrame(columns=['player_name', 'cap_hit', 'cap_hit_num'])


# Load data once when the app starts
load_cap_hits()


def run_spotrac_scraper():
    """Scrapes contract data live from Spotrac and saves to CSV."""
    scraper = cloudscraper.create_scraper()
    url = "https://www.spotrac.com/nhl/rankings/player/_/year/2026/sort/cap_total"

    response = scraper.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    data = []
    rows = soup.find_all(lambda tag: tag.name in ['tr', 'li'] and '$' in tag.text)

    for row in rows:
        name_elem = row.find(['a', 'span'])
        dollars = re.findall(r'\$[\d,]+', row.get_text())

        if name_elem and dollars:
            raw_name = name_elem.get_text(strip=True)
            clean_name = re.sub(r'^\d+', '', raw_name)
            clean_name = re.sub(r'[A-Z]{3},\s*[A-Z/]+$', '', clean_name).strip()

            cap_hit_str = dollars[-1]
            cap_hit_num = float(cap_hit_str.replace('$', '').replace(',', ''))

            data.append({
                'player_name': clean_name,
                'cap_hit': cap_hit_str,
                'cap_hit_num': cap_hit_num
            })

    new_df = pd.DataFrame(data)
    new_df.to_csv('nhl_cap_hits.csv', index=False)
    return new_df


def parse_cap_hit(cap_val):
    """Translates raw cap hit strings into float values."""
    if pd.isna(cap_val) or cap_val == "Free Agent":
        return None
    clean_str = re.sub(r'[^\d.]', '', str(cap_val))
    try:
        val = float(clean_str)
        return val if val > 0 else None
    except ValueError:
        return None


def parse_stat_input(form_val):
    """Helper to convert web form inputs into numbers or None if left blank."""
    if form_val is None or form_val.strip() == "":
        return None
    try:
        return float(form_val.strip())
    except ValueError:
        return None


@home_routes.route('/refresh-data', methods=['POST'])
def refresh_data():
    """Route triggered by clicking 'Update Contract Data'."""
    global df
    try:
        df = run_spotrac_scraper()
        status_msg = f"Successfully updated {len(df)} contracts from Spotrac!"
        status_type = "success"
    except Exception as e:
        status_msg = f"Failed to update contract data: {str(e)}"
        status_type = "danger"

    return render_template('index.html', status_msg=status_msg, status_type=status_type, form_data={})


@home_routes.route('/', methods=['GET', 'POST'])
def home():
    table_html = None
    form_data = {}

    if request.method == 'POST':
        pos_choice = request.form.get('pos_choice', 'ALL').strip().upper()

        # General inputs
        min_cap = parse_stat_input(request.form.get('min_cap'))
        max_cap = parse_stat_input(request.form.get('max_cap'))

        form_data = request.form
        processed_players = []

        # ==================== GOALIE BRANCH ====================
        if pos_choice == 'G':
            min_sv = parse_stat_input(request.form.get('min_sv'))
            max_sv = parse_stat_input(request.form.get('max_sv'))
            min_gaa = parse_stat_input(request.form.get('min_gaa'))
            max_gaa = parse_stat_input(request.form.get('max_gaa'))

            goalie_stats = client.stats.goalie_stats_summary(
                start_season="20252026",
                end_season="20252026",
                limit=-1
            )

            for g in goalie_stats:
                sv_pct = g.get('savePct', 0.0) or 0.0
                gaa = g.get('goalsAgainstAverage', 0.0) or 0.0
                full_name = g.get('goalieFullName', '')
                gp = g.get('gamesPlayed', 0)
                wins = g.get('wins', 0)

                if min_sv is not None and sv_pct < min_sv: continue
                if max_sv is not None and sv_pct > max_sv: continue
                if min_gaa is not None and gaa < min_gaa: continue
                if max_gaa is not None and gaa > max_gaa: continue

                cap_match = df[df['player_name'].str.lower().str.contains(full_name.lower(), na=False)] if not df.empty else pd.DataFrame()
                raw_cap = cap_match.iloc[0]['cap_hit'] if not cap_match.empty else "Free Agent"
                numeric_cap = parse_cap_hit(raw_cap)

                if numeric_cap is not None:
                    if min_cap is not None and numeric_cap < min_cap: continue
                    if max_cap is not None and numeric_cap > max_cap: continue

                    value_score = sv_pct / (numeric_cap / 1_000_000)
                    cap_hit_display = f"${numeric_cap:,.0f}"
                    efficiency_display = f"{value_score:.3f} SV%/$1M"
                else:
                    if min_cap is not None or max_cap is not None: continue
                    value_score = 0.0
                    cap_hit_display = "Free Agent"
                    efficiency_display = "N/A"

                processed_players.append({
                    'Player': full_name,
                    'Pos': 'G',
                    'GP': gp,
                    'W': wins,
                    'GAA': f"{gaa:.2f}",
                    'SV%': f"{sv_pct:.3f}",
                    'Cap Hit': cap_hit_display,
                    'Efficiency Score': efficiency_display,
                    '_score': value_score
                })

        # ==================== SKATER BRANCH (F, D, ALL) ====================
        else:
            min_goals = parse_stat_input(request.form.get('min_goals'))
            max_goals = parse_stat_input(request.form.get('max_goals'))
            min_assists = parse_stat_input(request.form.get('min_assists'))
            max_assists = parse_stat_input(request.form.get('max_assists'))
            min_points = parse_stat_input(request.form.get('min_points'))
            max_points = parse_stat_input(request.form.get('max_points'))

            skater_stats = client.stats.skater_stats_summary(
                start_season="20252026",
                end_season="20252026",
                limit=-1
            )

            for p in skater_stats:
                pos = p.get('positionCode', '')

                if pos_choice == 'F' and pos not in ['C', 'LW', 'RW']: continue
                elif pos_choice == 'D' and pos != 'D': continue

                goals = p.get('goals', 0)
                assists = p.get('assists', 0)
                pts = p.get('points', 0)

                if min_goals is not None and goals < min_goals: continue
                if max_goals is not None and goals > max_goals: continue
                if min_assists is not None and assists < min_assists: continue
                if max_assists is not None and assists > max_assists: continue
                if min_points is not None and pts < min_points: continue
                if max_points is not None and pts > max_points: continue

                full_name = p.get('skaterFullName', '')
                gp = p.get('gamesPlayed', 0)

                cap_match = df[df['player_name'].str.lower().str.contains(full_name.lower(), na=False)] if not df.empty else pd.DataFrame()
                raw_cap = cap_match.iloc[0]['cap_hit'] if not cap_match.empty else "Free Agent"
                numeric_cap = parse_cap_hit(raw_cap)

                if numeric_cap is not None:
                    if min_cap is not None and numeric_cap < min_cap: continue
                    if max_cap is not None and numeric_cap > max_cap: continue

                    value_score = pts / (numeric_cap / 1_000_000)
                    cap_hit_display = f"${numeric_cap:,.0f}"
                    efficiency_display = f"{value_score:.2f} pts/$1M"
                else:
                    if min_cap is not None or max_cap is not None: continue
                    value_score = 0.0
                    cap_hit_display = "Free Agent"
                    efficiency_display = "N/A"

                processed_players.append({
                    'Player': full_name,
                    'Pos': pos,
                    'GP': gp,
                    'G': goals,
                    'A': assists,
                    'PTS': pts,
                    'Cap Hit': cap_hit_display,
                    'Efficiency Score': efficiency_display,
                    '_score': value_score
                })

        # Sort results by Efficiency Score
        processed_players.sort(key=lambda x: x['_score'], reverse=True)

        for p in processed_players:
            del p['_score']

        if processed_players:
            results_df = pd.DataFrame(processed_players)
            table_html = results_df.to_html(
                classes="table table-striped table-hover table-bordered align-middle text-center",
                index=False
            )
        else:
            table_html = "<div class='alert alert-warning text-center fw-bold'>No players found matching those constraints.</div>"

    return render_template('index.html', table_html=table_html, form_data=form_data)