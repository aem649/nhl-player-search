import sys
import os
# Add root directory to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from unittest.mock import patch
from web_app import create_app  # Works now!
from web_app.routes.home_routes import parse_cap_hit, parse_stat_input

# 1. FIXTURES (Setup Flask Test Client)

@pytest.fixture
def app():
    """Creates a fresh instance of the Flask app for testing."""
    app = create_app()
    app.config.update({
        "TESTING": True,
    })
    yield app


@pytest.fixture
def client(app):
    """Provides a fake web browser client to send GET/POST requests."""
    return app.test_client()

# 2. UNIT TESTS (Helper Functions)

def test_parse_cap_hit_valid():
    """Tests converting formatted dollar strings into numbers."""
    assert parse_cap_hit("$5,000,000") == 5000000.0
    assert parse_cap_hit(" $850,000 ") == 850000.0


def test_parse_cap_hit_free_agent_or_invalid():
    """Tests that Free Agents or bad inputs return None."""
    assert parse_cap_hit("Free Agent") is None
    assert parse_cap_hit(None) is None
    assert parse_cap_hit("$0") is None


def test_parse_stat_input():
    """Tests converting web form text strings into floats or None."""
    assert parse_stat_input("35") == 35.0
    assert parse_stat_input("0.915") == 0.915
    assert parse_stat_input("   ") is None
    assert parse_stat_input("") is None
    assert parse_stat_input("invalid_string") is None



# 3. ROUTE INTEGRATION TESTS

def test_home_page_get(client):
    """Verifies that the homepage loads successfully."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"NHL Player Contract & Stat Search" in response.data
    assert b"Search Players" in response.data

# 4. MOCKED API SEARCH TESTS

@patch("web_app.routes.home_routes.client.stats.skater_stats_summary")
def test_skater_search_filtering(mock_skater_stats, client):
    """Tests searching for skaters with mock API data."""
    # Mock fake skater data returning from nhlpy
    mock_skater_stats.return_value = [
        {"skaterFullName": "Connor McDavid", "positionCode": "C", "goals": 40, "assists": 60, "points": 100, "gamesPlayed": 70},
        {"skaterFullName": "Fourth Line Guy", "positionCode": "C", "goals": 2, "assists": 3, "points": 5, "gamesPlayed": 50}
    ]

    # Perform POST request filtering for min 30 goals
    response = client.post("/", data={
        "pos_choice": "F",
        "min_goals": "30"
    })

    assert response.status_code == 200
    # Connor McDavid should match, Fourth Line Guy should be filtered out
    assert b"Connor McDavid" in response.data
    assert b"Fourth Line Guy" not in response.data


@patch("web_app.routes.home_routes.run_spotrac_scraper")
def test_refresh_data_route(mock_scraper, client):
    """Tests the /refresh-data route without actually scraping Spotrac."""
    import pandas as pd
    # Mock scraper to return a dummy DataFrame
    mock_scraper.return_value = pd.DataFrame([{"player_name": "Test Player", "cap_hit": "$1,000,000", "cap_hit_num": 1000000.0}])

    response = client.post("/refresh-data")
    assert response.status_code == 200
    assert b"Successfully updated" in response.data