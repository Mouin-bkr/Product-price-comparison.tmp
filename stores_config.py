"""
Store Configuration Module
===========================
This module contains configuration for each Tunisian e-commerce store.
Each store has its own class with search and scraping logic.

SUPPORTED STORES:
-----------------
- Mytek (www.mytek.tn)
- TunisiaNet (www.tunisianet.com.tn)
- SBS Informatique (www.sbsinformatique.com)

HOW TO ADD A NEW STORE:
-----------------------
1. Create a new class inheriting from BaseStore
2. Implement the search_url() method to build search URLs
3. Implement the extract_products() method to parse search results
4. Add the store to the AVAILABLE_STORES dictionary at the bottom

HOW TO UPDATE A STORE:
----------------------
1. Find the store's class below
2. Update the search_url() method if search URL format changed
3. Update the extract_products() method if HTML structure changed
4. Update selectors in the _extract_*() methods as needed
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from urllib.parse import quote_plus
import requests
from bs4 import BeautifulSoup
import re


class BaseStore(ABC):
    """
    Base class for all e-commerce stores.
    All store classes must inherit from this and implement required methods.
    """

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7,ar;q=0.6',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }

    @property
    @abstractmethod
    def name(self) -> str:
        """Store display name"""
        pass

    @property
    @abstractmethod
    def base_url(self) -> str:
        """Store base URL"""
        pass

    @abstractmethod
    def search_url(self, query: str) -> str:
        """
        Build search URL for the given query.

        Args:
            query: Product search term (e.g., "logitech wireless mouse")

        Returns:
            Complete search URL
        """
        pass

    @abstractmethod
    def extract_products(self, html_content: str, query: str) -> List[Dict]:
        """
        Extract products from search results HTML.

        Args:
            html_content: Raw HTML from search results page
            query: Original search query (for relevance filtering)

        Returns:
            List of product dictionaries with keys: name, price, url
        """
        pass

    def search_product(self, query: str) -> Dict:
        """
        Search for a product and return the cheapest matching result.

        Args:
            query: Product search term

        Returns:
            Dictionary with: store, product_name, price, link, success, error
        """
        result = {
            'store': self.name,
            'product_name': 'N/A',
            'price': None,
            'link': '',
            'success': False,
            'error': None
        }

        try:
            url = self.search_url(query)
            result['link'] = url

            response = requests.get(url, headers=self.headers, timeout=15)
            response.raise_for_status()

            products = self.extract_products(response.text, query)

            if not products:
                result['error'] = "No products found"
                return result

            cheapest = min(products, key=lambda x: x.get('price', float('inf')))

            if cheapest and cheapest.get('price'):
                result['product_name'] = cheapest['name']
                result['price'] = cheapest['price']
                result['link'] = cheapest['url']
                result['success'] = True
            else:
                result['error'] = "Could not extract price information"

        except requests.exceptions.RequestException as e:
            result['error'] = f"Network error: {str(e)}"
        except Exception as e:
            result['error'] = f"Error: {str(e)}"

        return result

    def _extract_price_from_text(self, text: str) -> Optional[float]:
        """Helper method to extract numeric price from text"""
        if not text:
            return None

        text = re.sub(r'(TND|DT|dt|dinar|dinars|د\.ت)', '', text, flags=re.IGNORECASE)

        matches = re.findall(r'[\d\s,\.]+', text)

        for match in matches:
            cleaned = match.strip().replace(' ', '')

            if ',' in cleaned and '.' in cleaned:
                if cleaned.rindex(',') > cleaned.rindex('.'):
                    cleaned = cleaned.replace('.', '').replace(',', '.')
                else:
                    cleaned = cleaned.replace(',', '')
            elif ',' in cleaned:
                parts = cleaned.split(',')
                if len(parts[-1]) == 2:
                    cleaned = cleaned.replace(',', '.')
                else:
                    cleaned = cleaned.replace(',', '')

            try:
                price = float(cleaned)
                if price > 0:
                    return price
            except ValueError:
                continue

        return None


class MytekStore(BaseStore):
    """
    Mytek.tn - Tunisian electronics store
    Search URL format: /recherche?controller=search&s=QUERY
    """

    @property
    def name(self) -> str:
        return "Mytek"

    @property
    def base_url(self) -> str:
        return "https://www.mytek.tn"

    def search_url(self, query: str) -> str:
        encoded_query = quote_plus(query)
        return f"{self.base_url}/recherche?controller=search&s={encoded_query}"

    def extract_products(self, html_content: str, query: str) -> List[Dict]:
        soup = BeautifulSoup(html_content, 'lxml')
        products = []

        product_items = soup.select('article.product-miniature')

        for item in product_items[:15]:
            try:
                name_elem = item.select_one('h2.h3.product-title a, h3.product-title a')
                if not name_elem:
                    continue

                name = name_elem.get_text(strip=True)
                url = name_elem.get('href', '')

                if not url.startswith('http'):
                    url = self.base_url + url if url.startswith('/') else f"{self.base_url}/{url}"

                price_elem = item.select_one('span.price, div.product-price-and-shipping span.price')
                price = None
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    price = self._extract_price_from_text(price_text)

                if name and price and url:
                    products.append({
                        'name': name,
                        'price': price,
                        'url': url
                    })

            except Exception:
                continue

        return products


class TunisiaNetStore(BaseStore):
    """
    TunisiaNet.com.tn - Major Tunisian electronics retailer
    Search URL format: /recherche?controller=search&s=QUERY
    """

    @property
    def name(self) -> str:
        return "TunisiaNet"

    @property
    def base_url(self) -> str:
        return "https://www.tunisianet.com.tn"

    def search_url(self, query: str) -> str:
        encoded_query = quote_plus(query)
        return f"{self.base_url}/recherche?controller=search&s={encoded_query}"

    def extract_products(self, html_content: str, query: str) -> List[Dict]:
        soup = BeautifulSoup(html_content, 'lxml')
        products = []

        product_items = soup.select('article.product-miniature, div.product-container')

        for item in product_items[:15]:
            try:
                name_elem = item.select_one('h2.product-title a, h3.product-title a, h2.h3 a')
                if not name_elem:
                    continue

                name = name_elem.get_text(strip=True)
                url = name_elem.get('href', '')

                if not url.startswith('http'):
                    url = self.base_url + url if url.startswith('/') else f"{self.base_url}/{url}"

                price_elem = item.select_one('span.price, div.product-price-and-shipping span.price')
                price = None
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    price = self._extract_price_from_text(price_text)

                if name and price and url:
                    products.append({
                        'name': name,
                        'price': price,
                        'url': url
                    })

            except Exception:
                continue

        return products


class SBSInformatiqueStore(BaseStore):
    """
    SBS Informatique (www.sbsinformatique.com) - Computer and electronics store
    Search URL format: /recherche?controller=search&s=QUERY
    """

    @property
    def name(self) -> str:
        return "SBS Informatique"

    @property
    def base_url(self) -> str:
        return "https://www.sbsinformatique.com"

    def search_url(self, query: str) -> str:
        encoded_query = quote_plus(query)
        return f"{self.base_url}/recherche?controller=search&s={encoded_query}"

    def extract_products(self, html_content: str, query: str) -> List[Dict]:
        soup = BeautifulSoup(html_content, 'lxml')
        products = []

        product_items = soup.select('article.product-miniature, div.product-container, div.js-product-miniature')

        for item in product_items[:15]:
            try:
                name_elem = item.select_one('h2.product-title a, h3.product-title a, h2.h3 a, a.product-name')
                if not name_elem:
                    continue

                name = name_elem.get_text(strip=True)
                url = name_elem.get('href', '')

                if not url.startswith('http'):
                    url = self.base_url + url if url.startswith('/') else f"{self.base_url}/{url}"

                price_elem = item.select_one('span.price, div.product-price-and-shipping span.price, span.product-price')
                price = None
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    price = self._extract_price_from_text(price_text)

                if name and price and url:
                    products.append({
                        'name': name,
                        'price': price,
                        'url': url
                    })

            except Exception:
                continue

        return products


"""
AVAILABLE_STORES Dictionary
----------------------------
This dictionary maps store IDs to their implementation classes.

TO ADD A NEW STORE:
1. Create a new store class above (inherit from BaseStore)
2. Add an entry here: 'store-id': StoreClassName()
3. The store will automatically appear in the UI

TO REMOVE A STORE:
1. Comment out or delete its entry from this dictionary
2. The store will no longer appear in the UI
"""

AVAILABLE_STORES = {
    'mytek': MytekStore(),
    'tunisianet': TunisiaNetStore(),
    'sbsinformatique': SBSInformatiqueStore(),
}


def get_store(store_id: str) -> Optional[BaseStore]:
    """
    Get a store instance by ID.

    Args:
        store_id: Store identifier (e.g., 'mytek')

    Returns:
        Store instance or None if not found
    """
    return AVAILABLE_STORES.get(store_id)


def get_all_stores() -> Dict[str, BaseStore]:
    """
    Get all available stores.

    Returns:
        Dictionary of store_id: store_instance
    """
    return AVAILABLE_STORES


def get_store_names() -> List[str]:
    """
    Get list of all store display names.

    Returns:
        List of store names for UI display
    """
    return [store.name for store in AVAILABLE_STORES.values()]
