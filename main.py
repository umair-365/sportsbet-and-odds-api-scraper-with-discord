import time
import sys
from scrapy.crawler import CrawlerProcess
from scrapers.sportsbet_scrapy import SportsBetSpider
from scrapers.api_scraper import ApiScraper
from multiprocessing import Process
import datetime
import pytz


def start_sportsbet():
    while True:
        p = Process(target=run_sportsbet)  # Run spider in a separate process
        p.start()
        p.join()  # Wait for the process to finish
        time.sleep(60)

def run_sportsbet():
    process = CrawlerProcess()
    process.crawl(SportsBetSpider)
    process.start()


def should_run():
    tz = pytz.timezone("Australia/Sydney")
    now = datetime.datetime.now(tz)
    current_day = now.strftime('%A')
    current_time = now.time()

    def in_range(start, end):
        return start <= current_time <= end

    if current_day == "Monday":
        return False, None

    if current_day == "Tuesday":
        if in_range(datetime.time(15, 50), datetime.time(17, 0)):
            return True, 60
        elif in_range(datetime.time(9, 0), datetime.time(22, 0)):
            return True, 360
        else:
            return False, None

    peak_schedule = {
        "Thursday": (datetime.time(9, 30), datetime.time(23, 30)),
        "Friday": (datetime.time(9, 0), datetime.time(23, 30)),
        "Saturday": (datetime.time(9, 0), datetime.time(23, 30)),
        "Sunday": (datetime.time(9, 0), datetime.time(23, 30)),
    }
    if current_day in peak_schedule:
        start, end = peak_schedule[current_day]
        if in_range(start, end):
            return True, 60

    offpeak_schedule = {
        "Tuesday": (datetime.time(9, 0), datetime.time(22, 0)),
        "Wednesday": (datetime.time(9, 0), datetime.time(22, 0)),
        "Thursday": (datetime.time(9, 0), datetime.time(9, 29)),
    }
    if current_day in offpeak_schedule:
        start, end = offpeak_schedule[current_day]
        if in_range(start, end):
            return True, 360

    return False, None

def run_oddsapi():
    api_scraper_obj = ApiScraper()
    while True:
        print('running api scraper')
        while True:
            run, interval = should_run()
            if run:
                now = datetime.datetime.now()
                current_day = now.strftime('%A')
                current_time = now.time()
                if current_day == "Tuesday" and datetime.time(15, 50) <= current_time <= datetime.time(17, 0):
                    leagues = ['rugbyleague_nrl']
                else:
                    leagues = ['aussierules_afl', 'rugbyleague_nrl']
                api_scraper_obj.start_scraper(leagues=leagues)
                time.sleep(interval)
            else:
                time.sleep(60)


if __name__ == '__main__':
    "run command python3 main.py crawler_type"
    arguments = sys.argv[1:]

    if not arguments:
        arguments = ['sportsbet']

    if len(arguments) < 1:
        print("Usage: python main.py <crawler>")
        sys.exit(1)

    if arguments[0] == 'sportsbet':
        start_sportsbet()
    elif arguments[0] == 'odds-api':
        run_oddsapi()
    else:
        print('==>   Invalid launcher name   <==')
        print('Available launcher names are: \n- sportsbet\n- odds-api')




