#AI assisted with use of cloudscraper and beautifulsoup
#cloudscraper is to prevent spotrac from denying access via python
#beautifulsoup allows us to read the data on Spotrac
#re is python's regular expressions library

import cloudscraper
from bs4 import BeautifulSoup
import pandas as pd
import re

#custom function

def build_master_cap_hit_db():
    scraper = cloudscraper.create_scraper()
    url = "https://www.spotrac.com/nhl/rankings/player/_/year/2026/sort/cap_total"

    print("Scraping NHL Contract Data from Spotrac...")

    # http get request to Spotrac
    # html gets put into html.parser to allow it to be searched

    response = scraper.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    # create new list for data
    # lambda filters through html to meet all conditions: tr: table row, OR li: list item
    # must have "$" in text content

    data = []
    rows = soup.find_all(lambda tag: tag.name in ['tr', 'li'] and '$' in tag.text)

    # loop to collect data
    # the idea is hyperlinked text is going to be the player's name
    # any dollar amounts goes into dollars list
    # removes leading/trailing blank spaces

    for row in rows:
        name_elem = row.find(['a', 'span'])
        dollars = re.findall(r'\$[\d,]+', row.get_text())

        if name_elem and dollars:
            raw_name = name_elem.get_text(strip=True)

            # clean up name by removing digits in name and removing team abbreviations
            clean_name = re.sub(r'^\d+', '', raw_name)
            clean_name = re.sub(r'[A-Z]{3},\s*[A-Z/]+$', '', clean_name).strip()
            # clean up cap hit by taking last dollar figure in row and removing $
            # and commas and turning into float
            cap_hit_str = dollars[-1]
            cap_hit_num = float(cap_hit_str.replace('$', '').replace(',', ''))

            #insert data into list of dictionaries
            data.append({
                'player_name': clean_name,
                'cap_hit': cap_hit_str,
                'cap_hit_num': cap_hit_num
            })

    # converting data into rows and columns
    # then putting it into a CSV file
    df = pd.DataFrame(data)
    df.to_csv('nhl_cap_hits.csv', index=False)
    print(f"Saved {len(df)} clean player cap hits to nhl_cap_hits.csv!")

build_master_cap_hit_db()

# load the saved CSV
df = pd.read_csv('nhl_cap_hits.csv')

# print the total rows and column names
print(f"Total rows: {len(df)}")
print(df.info())

# view the first 10 rows
df.head(10)