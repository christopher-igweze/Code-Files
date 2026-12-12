import json
import logging

from playwright.sync_api import sync_playwright

import agentql

logging.basicConfig(level=logging.DEBUG)
log = logging.getLogger(__name__)

website = "https://www.thomascdj.com/searchnew.aspx"
max_items = 100

if __name__ == "__main__":
    with sync_playwright() as playwright, playwright.chromium.launch(headless=False) as browser:
        page = agentql.wrap(browser.new_page())
        page.goto(website)
        page.wait_for_timeout(2000)
        
        #page.select_search_context("div.srp-inventory")

        # define the query to extract product names, prices, and features
        QUERY = """
        {
            cars[] {
                name
                price(integer)
                features(These are the features of the car)
                car_listing_url
            }
        }
        """

        cars = []
        seen_urls = set()

        while len(cars) < max_items:
            log.debug("Querying data...")
            # Query the data using AgentQL
            # This will automatically handle pagination
            # and other actions as needed
            response = page.query_data(QUERY)

            for car in response["cars"]:
                url = car["car_listing_url"]
                if url not in seen_urls:
                    seen_urls.add(url)
                    cars.append(car)
                    if len(cars) == max_items:
                        log.debug("Reached max items limit.")
                        break
            
            #page.select_pagination_context("div.srp_pagination")
            pagination_info = page.get_pagination_info()

            if not pagination_info.has_next_page:
                log.debug("No more pages available.")
                break

            pagination_info.navigate_to_next_page()

        with open(f"./cars.json", "w") as f:
            json.dump(cars, f, indent=4)