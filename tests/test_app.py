#pytest
#AI assisted with top block that fixed error with pathing
#AI assisted with using unittest.mock to mock the nhlpy API calls for testing

import sys
import os
# Add root directory to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from unittest.mock import patch
from web_app import create_app  # Works now!
from web_app.routes.home_routes import parse_cap_hit, parse_stat_input

# fixtures - this sets up a test cleint in flask

@pytest.fixture
def app():
    app = create_app()
    app.config.update({
        "TESTING": True,
    })
    yield app


@pytest.fixture
def client(app):
    return app.test_client()

# unit tests in custom functions

# ensuring cap hit correctly converts
def test_parse_cap_hit_valid():
    assert parse_cap_hit("$5,000,000") == 5000000.0
    assert parse_cap_hit(" $850,000 ") == 850000.0

#tests that is no cap hit, they are a free agent and returns None
def test_parse_cap_hit_free_agent_or_invalid():
    assert parse_cap_hit("Free Agent") is None
    assert parse_cap_hit(None) is None
    assert parse_cap_hit("$0") is None


#tests ensuring that web form inputs are converted to float or None if no entry
def test_parse_stat_input():
    assert parse_stat_input("35") == 35.0
    assert parse_stat_input("0.915") == 0.915
    assert parse_stat_input("   ") is None
    assert parse_stat_input("") is None
    assert parse_stat_input("invalid_string") is None


#tests that page loads correctly

def test_home_page_get(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"NHL Player Contract & Stat Search" in response.data
    assert b"Search Players" in response.data

#testing nhl API

@patch("web_app.routes.home_routes.client.stats.skater_stats_summary")
def test_skater_search_filtering(mock_skater_stats, client):
    mock_skater_stats.return_value = [
        {"skaterFullName": "Connor McDavid", "positionCode": "C", "goals": 40, "assists": 60, "points": 100, "gamesPlayed": 70},
        {"skaterFullName": "not a real player", "positionCode": "C", "goals": 2, "assists": 3, "points": 5, "gamesPlayed": 50}
    ]

    response = client.post("/", data={
        "pos_choice": "F",
        "min_goals": "30"
    })

    assert response.status_code == 200
    # Connor McDavid should match, not a real player should be filtered out
    assert b"Connor McDavid" in response.data
    assert b"not a real player" not in response.data

