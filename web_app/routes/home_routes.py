
import os
from flask import Blueprint, render_template, request
import pandas as pd
from nhlpy import NHLClient


if "SSL_CERT_FILE" in os.environ:
    del os.environ["SSL_CERT_FILE"]

# 1. Define the Blueprint (This is the exact variable __init__.py is trying to import!)
home_routes = Blueprint("home_routes", __name__)

client = NHLClient()

# 2. Load CSV once at startup
try:
    df = pd.read_csv("nhl_cap_hits.csv")
except FileNotFoundError:
    print("Warning: nhl_cap_hits.csv not found.")
    df = pd.DataFrame(columns=['player_name', 'cap_hit', 'cap_hit_num'])


# 3. Use @home_routes.route instead of @app.route
@home_routes.route('/', methods=['GET', 'POST'])
def home():
    table_html = None
    
    if request.method == 'POST':
        min_goals_input = request.form.get('min_goals')
        max_cap_input = request.form.get('max_cap_hit')
        
        min_goals = int(min_goals_input) if min_goals_input else 0
        max_cap = float(max_cap_input) if max_cap_input else float('inf')

        stats = client.stats.skater_stats_summary(
            start_season="20252026",
            end_season="20252026",
            limit=-1
        )

        results_data = []
        
        for player in stats:
            goals = player.get('goals', 0)
            
            if goals >= min_goals:
                full_name = player.get('skaterFullName')
                points = player.get('points', 0)
                
                cap_match = df[df['player_name'].str.lower() == full_name.lower()]
                
                if not cap_match.empty:
                    cap_hit_str = cap_match.iloc[0]['cap_hit']
                    cap_hit_num = cap_match.iloc[0]['cap_hit_num']
                else:
                    cap_hit_str = "Free Agent / Unknown"
                    cap_hit_num = 0.0
                
                if cap_hit_num <= max_cap:
                    results_data.append({
                        "Player": full_name,
                        "G": goals,
                        "PTS": points,
                        "Cap Hit": cap_hit_str
                    })
        
        if results_data:
            results_df = pd.DataFrame(results_data)
            results_df = results_df.sort_values(by="G", ascending=False)
            
            table_html = results_df.to_html(
                classes="table table-striped table-hover table-bordered align-middle", 
                index=False
            )
        else:
            table_html = "<div class='alert alert-warning'>No players found matching those criteria.</div>"

    return render_template('index.html', table_html=table_html)