"""
Product Scraper Module
======================
This module handles web scraping for Tunisian e-commerce sites.
It extracts product information (name, price, link) from any product page URL.

The scraper is designed to be generic and work with different products
without hardcoding specific product names.

USAGE:
------
For manual URL scraping:
    from scraper import scrape_multiple_urls
    results = scrape_multiple_urls(['https://...', 'https://...'])

For single product scraping:
    from scraper import ProductScraper
    scraper = ProductScraper()
    result = scraper.scrape_product('https://...')
"""

import requests
from bs4 import BeautifulSoup
import re
from typing import Dict, Optional
from urllib.parse import urlparse


class ProductScraper:
    """
    Generic product scraper that extracts product information from e-commerce sites.
    """

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept-Language': 'fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        }

    def extract_price_from_text(self, text: str) -> Optional[float]:
        """
        Extract numeric price from text string.
        Handles various formats like: "1,234.56 TND", "1234.56", "1 234,56"
        """
        if not text:
            return None

        # Remove common currency symbols and text
        text = re.sub(r'(TND|DT|dt|dinar|dinars|د\.ت)', '', text, flags=re.IGNORECASE)

        # Find all numbers with potential separators
        # Matches: 1234.56, 1,234.56, 1 234,56, etc.
        matches = re.findall(r'[\d\s,\.]+', text)

        for match in matches:
            # Clean the match
            cleaned = match.strip()

            # Replace spaces used as thousands separator
            cleaned = cleaned.replace(' ', '')

            # Detect if comma or dot is decimal separator
            # If both exist, the last one is decimal separator
            if ',' in cleaned and '.' in cleaned:
                if cleaned.rindex(',') > cleaned.rindex('.'):
                    # Comma is decimal separator
                    cleaned = cleaned.replace('.', '').replace(',', '.')
                else:
                    # Dot is decimal separator
                    cleaned = cleaned.replace(',', '')
            elif ',' in cleaned:
                # Check if comma is decimal separator or thousands separator
                parts = cleaned.split(',')
                if len(parts[-1]) == 2:  # Likely decimal separator (e.g., 1,50)
                    cleaned = cleaned.replace(',', '.')
                else:  # Likely thousands separator
                    cleaned = cleaned.replace(',', '')

            try:
                price = float(cleaned)
                if price > 0:  # Valid price
                    return price
            except ValueError:
                continue

        return None

    def scrape_product(self, url: str) -> Dict[str, any]:
        """
        Scrape product information from a given URL.

        Args:
            url: Product page URL

        Returns:
            Dictionary with keys: 'site', 'product_name', 'price', 'link', 'success', 'error'
        """
        result = {
            'site': '',
            'product_name': 'N/A',
            'price': None,
            'link': url,
            'success': False,
            'error': None
        }

        try:
            # Extract site name from URL
            parsed_url = urlparse(url)
            result['site'] = parsed_url.netloc.replace('www.', '')

            # Fetch the page
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'lxml')

            # Extract product name using multiple strategies
            product_name = self._extract_product_name(soup)
            if product_name:
                result['product_name'] = product_name

            # Extract price using multiple strategies
            price = self._extract_price(soup)
            if price:
                result['price'] = price
                result['success'] = True
            else:
                result['error'] = "Could not find price on page"

        except requests.exceptions.RequestException as e:
            result['error'] = f"Network error: {str(e)}"
        except Exception as e:
            result['error'] = f"Error: {str(e)}"

        return result

    def _extract_product_name(self, soup: BeautifulSoup) -> Optional[str]:
        """
        Extract product name using multiple strategies.
        """
        # Strategy 1: Look for common product name selectors
        selectors = [
            'h1',
            '[itemprop="name"]',
            '.product-title',
            '.product-name',
            '.product_title',
            '#product-title',
            '.page-title',
        ]

        for selector in selectors:
            element = soup.select_one(selector)
            if element and element.get_text(strip=True):
                return element.get_text(strip=True)

        # Strategy 2: Look in meta tags
        meta_tags = [
            ('property', 'og:title'),
            ('name', 'twitter:title'),
            ('itemprop', 'name'),
        ]

        for attr, value in meta_tags:
            meta = soup.find('meta', {attr: value})
            if meta and meta.get('content'):
                return meta.get('content').strip()

        # Strategy 3: Use page title as fallback
        if soup.title and soup.title.string:
            return soup.title.string.strip()

        return None

    def _extract_price(self, soup: BeautifulSoup) -> Optional[float]:
        """
        Extract price using multiple strategies.
        """
        # Strategy 1: Look for common price selectors
        selectors = [
            '[itemprop="price"]',
            '.price',
            '.product-price',
            '.current-price',
            '.sale-price',
            '#product-price',
            '.price-current',
            '.product_price',
            'span.price',
            'div.price',
        ]

        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                # Get text content
                text = element.get_text(strip=True)

                # Also check data attributes
                price_attr = element.get('content') or element.get('data-price')
                if price_attr:
                    price = self.extract_price_from_text(str(price_attr))
                    if price:
                        return price

                # Extract from text
                price = self.extract_price_from_text(text)
                if price:
                    return price

        # Strategy 2: Look in meta tags
        meta_tags = [
            ('property', 'product:price:amount'),
            ('property', 'og:price:amount'),
            ('itemprop', 'price'),
        ]

        for attr, value in meta_tags:
            meta = soup.find('meta', {attr: value})
            if meta and meta.get('content'):
                price = self.extract_price_from_text(meta.get('content'))
                if price:
                    return price

        # Strategy 3: Look for structured data (JSON-LD)
        scripts = soup.find_all('script', type='application/ld+json')
        for script in scripts:
            try:
                import json
                data = json.loads(script.string)

                # Handle both single objects and arrays
                items = [data] if isinstance(data, dict) else data if isinstance(data, list) else []

                for item in items:
                    if isinstance(item, dict) and '@type' in item:
                        if item['@type'] in ['Product', 'Offer']:
                            if 'offers' in item and isinstance(item['offers'], dict):
                                if 'price' in item['offers']:
                                    price = self.extract_price_from_text(str(item['offers']['price']))
                                    if price:
                                        return price
                            if 'price' in item:
                                price = self.extract_price_from_text(str(item['price']))
                                if price:
                                    return price
            except:
                continue

        return None


def scrape_multiple_urls(urls: list) -> list:
    """
    Scrape multiple URLs and return results.

    Args:
        urls: List of product page URLs

    Returns:
        List of dictionaries containing product information
    """
    scraper = ProductScraper()
    results = []

    for url in urls:
        url = url.strip()
        if not url:
            continue

        # Ensure URL has a scheme
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        result = scraper.scrape_product(url)
        results.append(result)

    return results
