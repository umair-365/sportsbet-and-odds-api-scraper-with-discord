import time
import sys
from scrapy.crawler import CrawlerProcess
from scrapers.sportsbet_scrapy import SportsBetSpider
from scrapers.api_scraper import ApiScraper
from multiprocessing import Process


def run_sportsbet():
    process = CrawlerProcess()
    process.crawl(SportsBetSpider)
    process.start()

    while True:
        p = Process(target=run_sportsbet)  # Run spider in a separate process
        p.start()
        p.join()  # Wait for the process to finish
        time.sleep(60)


def run_oddsapi():
    while True:
        print('running api scraper')
        api_scraper_obj = ApiScraper()
        api_scraper_obj.start_scraper()
        if api_scraper_obj.nearest_match_time <= 120:
            time.sleep(60)
        else:
            time.sleep(600)


if __name__ == '__main__':

    "run command python3 main.py crawler_type"
    arguments = sys.argv[1:]

    if not arguments:
        arguments = ['sportsbet']

    if len(arguments) < 1:
        print("Usage: python main.py <crawler>")
        sys.exit(1)

    if arguments[0] == 'sportsbet':
        run_sportsbet()
    elif arguments[0] == 'odds-api':
        run_oddsapi()
    else:
        print('==>   Invalid launcher name   <==')
        print('Available launcher names are: \n- sportsbet\n- odds-api')




