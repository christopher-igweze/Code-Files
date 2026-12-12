import scrapy
from scrapy.crawler import CrawlerProcess
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import os
import textwrap
import hashlib
import logging

class WebsiteSpider(scrapy.Spider):
    name = 'website_spider'
    start_urls = ['https://anchorinsurance.ng']  # Starting point
    allowed_domains = ['anchorinsurance.ng']  # Restrict to this domain
    visited_urls = set()  # Track visited pages to avoid duplicates

    def parse(self, response):
        """Parse each page, extract all text, and follow internal links."""
        # Skip if already visited
        if response.url in self.visited_urls:
            return
        self.visited_urls.add(response.url)

        try:
            # Extract all text within the <body> tag
            page_content = response.xpath('//body//text()').getall()
            full_text = '\n'.join([line.strip() for line in page_content if line.strip()])
            logging.info(f"Extracted {len(full_text)} characters from {response.url}")

            # Generate a PDF if there’s content
            if full_text:
                self.create_pdf(full_text, response.url)
            else:
                logging.warning(f"No content extracted from {response.url}")
        except Exception as e:
            logging.error(f"Error processing {response.url}: {e}")

        # Follow all internal links
        for href in response.xpath('//a/@href').getall():
            next_url = response.urljoin(href)  # Convert relative URLs to absolute
            if self.is_internal_link(next_url) and next_url not in self.visited_urls:
                yield scrapy.Request(next_url, callback=self.parse)

    def is_internal_link(self, url):
        """Check if the URL belongs to the allowed domain."""
        from urllib.parse import urlparse
        return urlparse(url).netloc in self.allowed_domains

    def create_pdf(self, text, url):
        """Generate a PDF with all extracted text."""
        try:
            # Create a unique filename based on URL
            url_hash = hashlib.md5(url.encode()).hexdigest()
            file_path = os.path.join("pdfs", f"{url_hash}.pdf")
            os.makedirs("pdfs", exist_ok=True)

            # Set up PDF canvas
            c = canvas.Canvas(file_path, pagesize=letter)
            width, height = letter
            margin = 72
            line_height = 14
            max_lines_per_page = int((height - 2 * margin) / line_height)

            # Wrap text for readability
            wrapped_lines = []
            for paragraph in text.split("\n"):
                wrapped_lines.extend(textwrap.wrap(paragraph, width=90))
                wrapped_lines.append("")  # Add spacing between paragraphs

            # Write text to PDF
            text_object = c.beginText(margin, height - margin)
            line_count = 0

            for line in wrapped_lines:
                if line_count >= max_lines_per_page:
                    c.drawText(text_object)
                    c.showPage()
                    text_object = c.beginText(margin, height - margin)
                    line_count = 0
                text_object.textLine(line)
                line_count += 1

            c.drawText(text_object)
            c.save()
            logging.info(f"Generated PDF: {file_path}")
        except Exception as e:
            logging.error(f"Error creating PDF for {url}: {e}")

# Run the spider
if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    process = CrawlerProcess(settings={
        'LOG_LEVEL': 'INFO',
        'USER_AGENT': 'Mozilla/5.0 (compatible; WebsiteSpider/1.0)',
        'CONCURRENT_REQUESTS': 16,  # Speed up crawling
        'DOWNLOAD_DELAY': 0.5,      # Avoid overloading the server
    })
    process.crawl(WebsiteSpider)
    process.start()