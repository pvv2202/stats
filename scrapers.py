import time
import requests
import re
import random
import os
import json
from bs4 import BeautifulSoup, Comment

DEFAULT_YEAR = 2024 # Default year
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Accept-Language": "en-US,en;q=0.9",
}
COMPS_URL = "https://fbref.com/en/comps/"
COMP_HISTORY_HREF_RE = re.compile(r"^/en/comps/(\d+)/history/([A-Za-z0-9\-]+)$") # Format for comp history
SINGLE_YEAR_RE = re.compile(r"^/en/comps/(\d+)/(\d{4})/\2-([A-Za-z0-9\-]+)-Stats$") # Format for single year competitions (like World Cup)g
MULTI_YEAR_RE = re.compile(r"^https://fbref\.com/en/comps/(\d+)/(\d{4}-\d{4})/\2-([A-Za-z0-9\-]+)-Stats$") # Format for multi-year competitions (like Prem)
TEAM_HREF_RE = re.compile(r"^/en/squads/([0-9a-f]{8})/\d{4}-\d{4}/") # Format for teams
COMPS_PATH = "data/comps.json"
TEAMS_PATH = "data/teams.json"

class DataScraper():
    """Scrape soccer data"""
    def __init__(self, def_year=DEFAULT_YEAR):
        self.base_url = "https://fbref.com/en"
        self.headers = HEADERS
        self.timeout = 30
        self.def_year = def_year

        if not os.path.exists(COMPS_PATH):
            # Get competition history page
            soup = BeautifulSoup(requests.get(COMPS_URL).text, "lxml")
            self.competitions = self.find_links(soup, COMP_HISTORY_HREF_RE)

            # Create directory to store competition data
            os.makedirs(COMPS_PATH, exist_ok=True)
            json.dump(self.competitions, open(COMPS_PATH, "w"))
        else:
            self.competitions = json.load(open(COMPS_PATH))

    def season_string(self, start):
        return f"{start}-{start+1}"

    def hyphenate_string(self, string):
        return re.sub(r"\s+", "-", string)

    def find_links(self, soup, regex):
        """Find all links whose structure match a certain regex. Returns a dictionary of name : href"""
        links = {}
        for a in soup.find_all("a", href=True):
            m = regex.match(a["href"])  # See if this link (href) matches our team regex
            if m:  # If we have a match,
                id = m.group(1)
                name = a.get_text(strip=True)  # Get team name
                if name and name not in links:  # Add only if it's not an empty link and we haven't already added it
                    links[name] = id # Associate this id with this name
        return links

    def fetch_html(self, url, headers=None, timeout=30):
        """Fetch html from a given url"""
        r = requests.get(url, headers=headers, timeout=timeout) # Get request
        r.raise_for_status() # Raise error if response had an HTTPError
        return r.text

class TeamScraper(DataScraper):
    """Scrape team data"""
    def __init__(self, def_year=DEFAULT_YEAR):
        super().__init__(def_year)


        if not os.path.exists(TEAMS_PATH):
            self.teams = {}
            # Populate team codes for each league
            for competition, code in self.competitions.items():
                season_url = f"{self.base_url}/comps/{code}/{self.def_year}/{self.def_year}-{self.hyphenate_string(competition)}-Stats"
                try:
                    html = self.fetch_html(season_url)
                except Exception as e:
                    print(f"Skipping {competition}: could not fetch {season_url} ({e})")
                    time.sleep(random.uniform(5, 10))
                    continue  # move to next competition

                try:
                    soup = BeautifulSoup(html, features="lxml")
                    self.teams.update(self.find_links(soup, TEAM_HREF_RE))
                except Exception as e:
                    print(f"Skipping {competition}: parse error on {season_url} ({e})")
                    time.sleep(random.uniform(5, 10))
                    continue

                time.sleep(random.uniform(5, 10))

            # Create directory to store team data
            os.makedirs("data/comps", exist_ok=True)
            os.makedirs(TEAMS_PATH, exist_ok=True)
            json.dump(self.teams, open(TEAMS_PATH, "w"))
        else:
            self.teams = json.load(open(TEAMS_PATH))

    # 2) from commented blocks (FBref often puts tables there)
    # for c in soup.find_all(string=lambda t: isinstance(t, Comment)):
    #     if "<table" in c or "<a " in c:
    #         csoup = BeautifulSoup(c, "html.parser")
    #         for name, tid, href in anchors_from_soup(csoup):
    #             seen.setdefault(name, (tid, href))

ts = TeamScraper()
print(ts.teams)


