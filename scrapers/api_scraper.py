import time
from typing import List
import requests
import json
from datetime import datetime, timezone
from utils_.helper import check_match_exist_and_send_notification
import os
from dotenv import load_dotenv
from logger.logger_setup import setup_logger

load_dotenv()


class ApiScraper:
    logger = setup_logger()
    nearest_match_time = None

    def start_scraper(self):
        self.nearest_match_time = None
        all_leagues = ['aussierules_afl', 'rugbyleague_nrl']
        self.logger.info("Starting Odds-API scrapper")

        for league in all_leagues:
            self.logger.info(f"Parsing Leagues {league}")
            scraper_api = f'https://api.the-odds-api.com/v4/sports/{league}/odds/?apiKey={os.getenv("ODDS_API_KEY")}&regions=au&markets=h2h,spreads,totals'
            resp = requests.get(url=scraper_api)

            if int(resp.headers['X-Requests-Remaining']) > 20 or resp.status_code == 200:

                all_matches = json.loads(resp.text)
                match_times = [v['commence_time'] for v in all_matches]

                earlist_time_ = self.get_remaining_minutes(match_times)
                if not self.nearest_match_time or earlist_time_ < self.nearest_match_time:
                    self.nearest_match_time = earlist_time_

                for match in all_matches:
                    all_bookmakers = match['bookmakers']
                    for bookmaker in all_bookmakers:
                        match_info = self.fetch_data(bookmaker, match)
                        check_match_exist_and_send_notification([match_info], round_value='')
            else:
                self.logger.error(f"Odd-API credits are going to end")
                self.logger.error(f"Status Code: {resp.status_code}, Message: {resp.text}")

    def fetch_data(self, bookmaker, match):
        all_markets = bookmaker['markets']
        match_info = dict()
        match_info['league name'] = match['sport_key']
        match_info['match name'] = match['home_team'] + ' vs ' + match['away_team']

        self.logger.info(f"Parsing Details from {match_info}")

        date = match['commence_time'].split('T')[0]
        dt = datetime.strptime(date, "%Y-%m-%d")
        match_info['date'] = dt.strftime("%d/%m/%Y")
        match_info['time'] = match['commence_time'].split('T')[1]
        match_info['timestamp'] = datetime.now()
        match_info['bookmaker'] = bookmaker['title'] + ' odds-api'
        for market in all_markets:
            if market['key'] == 'h2h':
                match_info['team1 h2h'] = market['outcomes'][1]['price']
                match_info['team2 h2h'] = market['outcomes'][0]['price']
            elif market['key'] == 'spreads':
                match_info['line handicap'] = market['outcomes'][1]['point']
                match_info['team1 line'] = market['outcomes'][1]['price']
                match_info['team2 line'] = market['outcomes'][0]['price']
            elif market['key'] == 'totals':
                match_info['total points handicap'] = market['outcomes'][0]['point']
                match_info[market['outcomes'][0]['name'].lower()] = market['outcomes'][0]['price']
                match_info[market['outcomes'][1]['name'].lower()] = market['outcomes'][1]['price']

        return match_info

    def get_remaining_minutes(self, datetime_strings: List[str]) -> int:
        now = datetime.now(timezone.utc)
        future_times = [
            datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            for dt_str in datetime_strings
        ]
        future_times = [dt for dt in future_times if dt > now]
        if not future_times:
            return -1
        nearest_time = min(future_times)
        delta = nearest_time - now
        return int(delta.total_seconds() // 60)
