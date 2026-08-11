# nhl-player-search
Programming in Python project.

App that allows the user to input certain NHL player statistical parameters (ie. Forwards with 30+ goals, Goalies with Save Pct over .900, etc.) and be presented with a list of potential trade targets according to their contract efficiency.


## Setup


### Clone repo from Github and Navigate to the repo

cd ~/Desktop/nhl-player-search    (if in desktop)


### Create virtual environment

conda create -n software-dev-env python=3.11


### Activate virtual environment

conda activate software-dev-env


### Install package dependencies

pip install -r requirements.txt



## Usage

### Run Contract Scrape tool to first pull updated contract data from Spotrac

python -m app.contract_scrape


### Run Player Search app to search for players

python -m app.player_search



## Web App

nhl-player-search.onrender.com

OR run on local server:

### Mac OS:
FLASK_APP=web_app flask run

### Windows OS:
 ... if `export` doesn't work for you, try `set` instead
 
 ... or set FLASK_APP variable via ".env" file
 
export FLASK_APP=web_app

flask run

## Web App Usage

Update contract data by clicking button on top right then select position and stat filters.

Output is sorted by efficiency score to identify undervalued trade targets.

