import scrapy
from datetime import datetime
from utils_.helper import *
from logger.logger_setup import setup_logger


class SportsBetSpider(scrapy.Spider):
    logger = setup_logger()
    name = "sportsbet"
    base_url = 'https://www.sportsbet.com.au/'
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-language": "en-GB,en-PK;q=0.9,en-US;q=0.8,en;q=0.7",
        "cache-control": "no-cache",
        "pragma": "no-cache",
        "priority": "u=0, i",
        "sec-ch-ua": "\"Not)A;Brand\";v=\"8\", \"Chromium\";v=\"138\", \"Google Chrome\";v=\"138\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\"",
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "none",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    }
    custom_settings = {
        'DOWNLOAD_DELAY': 1,
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)...',
    }

    def start_requests(self):
        self.logger.info("Starting Sportsbet Crawler")
        yield scrapy.Request(
            url=self.base_url,
            headers=self.headers,
            callback=self.parse_leagues,
        )

    def parse_leagues(self, response):
        self.logger.info("Parsing Leagues....")
        leagues = response.css('.childList_f1a8uuml')[1].css('li')
        required_leagues = [
            v for v in leagues if v.css('span ::text').get() in ['AFL Matches', 'NRL Matches', 'NRLW Matches']
        ]

        for league in required_leagues:
            league_url = response.urljoin(league.css('a::attr(href)').get())
            league_name = league.css('span ::text').get()
            self.logger.info(f"Starting {league_name}")

            yield scrapy.Request(
                url=league_url,
                callback=self.parse_matches,
                headers=self.headers,
                meta={'league name': league_name, 'league url': league_url}
            )

    def parse_matches(self, response):
        self.logger.info(f"Parsing Matches from {response.url}")
        round_value = response.css('.tabLink_fybjayh.activeTab .size14_f7opyze ::text').get()
        all_groups = response.css('[data-automation-id="competition-matches-container"] > div')

        for group in all_groups:
            optional_date = group.css('div > .timeText_f1bxfcjc ::text').get()
            all_pre_matches = group.css('.cardOuterItem_fn8ai8t')
            all_urls = group.css('.link_ft4u1lp::attr(href)').getall() or group.css('.linkMultiMarket_fcmecz0::attr(href)').getall()

            for index, match in enumerate(all_pre_matches):
                time = match.css('.timeText_f1bxfcjc ::text').get()

                if match.css('.countdownClock_f1f1ygnm'):
                    match_url = response.urljoin(all_urls[index])

                    yield scrapy.Request(
                        url=match_url,
                        callback=self.parse_match_detail,
                        headers=self.headers,
                        meta={
                            'time': time,
                            'optional_date': optional_date,
                            'round_value': round_value,
                            'league name': response.meta['league name'],
                        }
                    )

        all_next_rounds = [
            v for v in response.css('.tabLink_fybjayh') if not v.css('.activeTab') and v.css('.size14_f7opyze')
        ]
        if all_next_rounds:

            next_round_value = all_next_rounds[0].css('::text').get()
            if int(round_value) < int(next_round_value):

                next_url = response.url.split('round-')[0] + f'/round-{next_round_value}'
                self.logger.info("Navigating to Next Round")
                yield scrapy.Request(
                    url=next_url,
                    callback=self.parse_matches,
                    headers=self.headers,
                    meta={
                        'league name': response.meta['league name'],
                        'league url': response.meta['league url'],
                    }
                )

    def parse_match_detail(self, response):
        self.logger.info(f"Parsing Complete Match Details for {response.url}")
        league_name = response.meta['league name']
        time = response.meta['time']
        optional_date = response.meta['optional_date']
        round_value = response.meta['round_value']

        match_info = dict()
        match_info['timestamp'] = datetime.now()
        match_info['league name'] = league_name
        match_info['bookmaker'] = 'Sportsbet Website'
        match_info['match name'] = ' vs '.join(
            response.css('.SF_PRO_BLD_18_24_f150vuzr.TextNormal_flbsmki ::text').getall()
        )
        date = ' '.join(response.css('.timeText_f1bxfcjc ::text').get('').split(' ')[:-1]) or optional_date
        match_info['date'] = self.fetch_correct_date(date)
        match_info['time'] = time.split(' ')[-1]
        required_markets = response.css('.roundBottomBorder_f13unv1a > div')

        for market in required_markets:
            market_name = market.css('.overflowHidden_faowcuh ::text').get('')
            both_team_values = [v for v in market.css('.accordionBody_f2xctv9 ::text').getall() if 'Includes extra time' not in v]

            if market_name == 'Head to Head':
                prices = market.css('.priceText_f71sibe ::text').getall()
                for i, val in enumerate(prices):
                    match_info[f'team{i + 1} h2h'] = float(val)

            elif market_name == 'Line' and both_team_values:
                match_info['team1 line handicap'] = float(both_team_values[0].split('(')[1].rstrip(')'))
                match_info['team2 line handicap'] = float(both_team_values[1].split('(')[1].rstrip(')'))
                for i, val in enumerate(both_team_values[2:]):
                    match_info[f'team{i + 1} line'] = float(val)

            elif market_name in ['Total Game Points - Over/Under', 'Total Match Points'] and both_team_values:
                match_info['team1 total points handicap'] = float(both_team_values[0].split('(')[1].rstrip(')'))
                match_info['team2 total points handicap'] = float(both_team_values[1].split('(')[1].rstrip(')'))
                for i, value in enumerate(both_team_values[:2]):
                    key = value.split(' ')[0].lower()
                    match_info[f'{key}'] = float(both_team_values[i+2])

        check_match_exist_and_send_notification([match_info], round_value)

    def fetch_correct_date(self, date_str):
        today = datetime.today()
        try:
            date = datetime.strptime(f"{date_str} {today.year}", '%A, %d %b %Y')
        except:
            return today.strftime('%d/%m/%Y')

        if date.month < today.month - 6:
            date = datetime.strptime(f"{date_str} {today.year + 1}", '%A, %d %b %Y')

        return date.strftime('%d/%m/%Y')
