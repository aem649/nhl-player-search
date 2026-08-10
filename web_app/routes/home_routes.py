from flask import Flask, render_template, request
import pandas as pd
from nhlpy import NHLClient # Import your NHL API client

# Initialize your app (or Blueprint, depending on how you set up __init__.py)
app = Flask(__name__)
client = NHLClient()

# 1. LOAD DATA ONCE AT STARTUP
# This reads the CSV into memory so it doesn't have to reload on every search
try:
    df = pd.read_csv("nhl_cap_hits.csv")
except FileNotFoundError:
    print("Warning: nhl_cap_hits.csv not found.")
    df = pd.DataFrame(columns=['player_name', 'cap_hit', 'cap_hit_num'])


@app.route('/', methods=['GET', 'POST'])
def home():
    table_html = None
    
    if request.method == 'POST':
        # 2. GET WEB FORM INPUTS
        min_goals_input = request.form.get('min_goals')
        max_cap_input = request.form.get('max_cap_hit')
        
        # Convert form inputs (which are strings) to numbers
        # If the user leaves them blank, assign default values
        min_goals = int(min_goals_input) if min_goals_input else 0
        max_cap = float(max_cap_input) if max_cap_input else float('inf')

        # 3. PULL NHL STATS
        # (Be sure to update start_season/end_season to your desired years)
        stats = client.stats.skater_stats_summary(
            start_season="20252026",
            end_season="20252026",
            limit=-1
        )

        # 4. FILTER AND MERGE WITH CSV DATA
        results_data = []
        
        for player in stats:
            goals = player.get('goals', 0)
            
            # Check minimum goals constraint
            if goals >= min_goals:
                full_name = player.get('skaterFullName')
                points = player.get('points', 0)
                
                # Check CSV for cap hit
                cap_match = df[df['player_name'].str.lower() == full_name.lower()]
                
                if not cap_match.empty:
                    cap_hit_str = cap_match.iloc[0]['cap_hit']
                    cap_hit_num = cap_match.iloc[0]['cap_hit_num']
                else:
                    cap_hit_str = "Free Agent / Unknown"
                    cap_hit_num = 0.0
                
                # Check maximum cap hit constraint
                if cap_hit_num <= max_cap:
                    results_data.append({
                        "Player": full_name,
                        "G": goals,
                        "PTS": points,
                        "Cap Hit": cap_hit_str
                    })
        
        # 5. GENERATE THE HTML TABLE
        if results_data:
            results_df = pd.DataFrame(results_data)
            results_df = results_df.sort_values(by="G", ascending=False)
            
            # Convert Pandas DataFrame directly to Bootstrap HTML
            table_html = results_df.to_html(
                classes="table table-striped table-hover table-bordered align-middle", 
                index=False
            )
        else:
            # Fallback if no players match the search
            table_html = "<div class='alert alert-warning'>No players found matching those criteria.</div>"

    return render_template('index.html', table_html=table_html)