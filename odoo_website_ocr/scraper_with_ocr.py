import scrapy
from scrapy.crawler import CrawlerProcess
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from pdf2image import convert_from_path
import pytesseract
from io import BytesIO
import os
import hashlib
import logging
import time
import re

class WebsiteSpider(scrapy.Spider):
    name = 'website_spider'
    start_urls = ['https://anchorinsurance.ng']
    allowed_domains = ['anchorinsurance.ng']
    visited_urls = set()

    def __init__(self):
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36')
        self.driver = webdriver.Chrome(options=chrome_options)

    def parse(self, response):
        if response.url in self.visited_urls:
            return
        self.visited_urls.add(response.url)

        # Only process English pages
        if self.is_english_page(response.url):
            try:
                screenshot_path = self.take_full_screenshot(response.url)
                if screenshot_path:
                    pdf_path = self.create_pdf(screenshot_path, response.url)
                    logging.info(f"Generated PDF for {response.url}: {pdf_path}")

                    extracted_text = self.extract_text_from_pdf(pdf_path)
                    if extracted_text:
                        text_file = f"text/{hashlib.md5(response.url.encode()).hexdigest()}.txt"
                        os.makedirs("text", exist_ok=True)
                        with open(text_file, 'w', encoding='utf-8') as f:
                            f.write(extracted_text)
                        logging.info(f"Saved extracted text: {text_file}")
                    else:
                        logging.warning(f"No text extracted from {pdf_path}")
            except Exception as e:
                logging.error(f"Error processing {response.url}: {e}")

        # Follow English internal links
        for href in response.xpath('//a/@href').getall():
            next_url = response.urljoin(href)
            if self.is_internal_link(next_url) and self.is_english_page(next_url) and next_url not in self.visited_urls:
                yield scrapy.Request(next_url, callback=self.parse)

    def is_english_page(self, url):
        """Check if the URL is for an English page."""
        return not re.search(r'/(fr|es|de|it|nl|pt|ja|zh|ko)/', url)

    def take_full_screenshot(self, url):
        try:
            self.driver.get(url)
            time.sleep(5)
            total_height = self.driver.execute_script("return document.body.scrollHeight")
            self.driver.set_window_size(1920, total_height)
            screenshot_path = f"screenshots/{hashlib.md5(url.encode()).hexdigest()}.png"
            os.makedirs("screenshots", exist_ok=True)
            self.driver.save_screenshot(screenshot_path)
            return screenshot_path
        except Exception as e:
            logging.error(f"Error taking screenshot for {url}: {e}")
            return None

    def create_pdf(self, image_path, url):
        pdf_path = f"pdfs/{hashlib.md5(url.encode()).hexdigest()}.pdf"
        os.makedirs("pdfs", exist_ok=True)
        c = canvas.Canvas(pdf_path, pagesize=letter)
        width, height = letter
        margin = 50
        available_width = width - 2 * margin
        available_height = height - 2 * margin
        img = Image.open(image_path)
        img_width, img_height = img.size
        page_height_pixels = 1000

        for i in range(0, img_height, page_height_pixels):
            box = (0, i, img_width, min(i + page_height_pixels, img_height))
            cropped = img.crop(box)
            buffer = BytesIO()
            cropped.save(buffer, format='PNG')
            buffer.seek(0)
            scale = available_width / cropped.width
            scaled_height = cropped.height * scale
            if scaled_height > available_height:
                scale = available_height / cropped.height
                scaled_width = cropped.width * scale
            else:
                scaled_width = available_width
                scaled_height = cropped.height * scale
            c.drawImage(
                ImageReader(buffer),
                margin,
                height - margin - scaled_height,
                width=scaled_width,
                height=scaled_height
            )
            c.showPage()
        c.save()
        return pdf_path

    def extract_text_from_pdf(self, pdf_path):
        try:
            pages = convert_from_path(pdf_path)
            text = ''
            for page in pages:
                text += pytesseract.image_to_string(page) + '\n'
            return text
        except Exception as e:
            logging.error(f"Error extracting text from {pdf_path}: {e}")
            return ""

    def is_internal_link(self, url):
        from urllib.parse import urlparse
        return urlparse(url).netloc in self.allowed_domains

    def closed(self, reason):
        self.driver.quit()

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    process = CrawlerProcess(settings={
        'LOG_LEVEL': 'INFO',
        'USER_AGENT': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36',
        'CONCURRENT_REQUESTS': 1,
        'DOWNLOAD_DELAY': 2,
    })
    process.crawl(WebsiteSpider)
    process.start()