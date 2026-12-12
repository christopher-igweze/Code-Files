import requests
import xml.etree.ElementTree as ET
import json
import logging

from playwright.sync_api import sync_playwright

import agentql

logging.basicConfig(level=logging.DEBUG)
log = logging.getLogger(__name__)


def fetch_data(website):
    with sync_playwright() as playwright, playwright.chromium.launch(headless=False) as browser:
        page = agentql.wrap(browser.new_page())
        page.goto(website)
        page.wait_for_timeout(2000)
        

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
        response = page.query_data(QUERY)
    return response 

def fetch_sitemap(url):
    """
    Fetch the sitemap XML from the provided URL.
    """
    response = requests.get(url)
    if response.status_code == 200:
        return response.content
    else:
        raise Exception(f"Error fetching sitemap. Status code: {response.status_code}")

def parse_sitemap(xml_data):
    """
    Parse the sitemap XML and extract all URLs.
    """
    # Parse the XML data
    root = ET.fromstring(xml_data)
    # Define the namespace; adjust if your sitemap uses a different one
    namespace = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
    urls = []
    # Find all <url> elements and extract the text inside their <loc> sub-element
    for url in root.findall("ns:url", namespace):
        loc = url.find("ns:loc", namespace)
        if loc is not None:
            urls.append(loc.text)
    return urls

def filter_urls(urls, allowed_prefixes=("https://www.thomascdj.com/new-Highland", "https://www.thomascdj.com/used-Highland")):
    """
    Filter the list of URLs, returning only those that start with the allowed prefixes.
    """
    return [url for url in urls if any(url.startswith(prefix) for prefix in allowed_prefixes)]

def save_to_json(urls, filename="sitemap_urls.json"):
    """
    Save the URLs to a JSON file.
    """
    data = {"urls": urls}
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

def main():
    cars = []
    sitemap_url = "https://www.thomascdj.com/sitemap.xml"
    try:
        xml_data = fetch_sitemap(sitemap_url)
        urls = parse_sitemap(xml_data)
        # Filter URLs that match the allowed prefixes before saving
        filtered_urls = filter_urls(urls)
        if filtered_urls:
            for url in filtered_urls:
                cars.append(fetch_data(url))
            save_to_json(cars)
            print(f"Filtered URLs have been saved to sitemap_urls.json")
        else:
            print("No matching URLs found in the sitemap.")
    except Exception as e:
        print("An error occurred:", e)

if __name__ == "__main__":
    main()