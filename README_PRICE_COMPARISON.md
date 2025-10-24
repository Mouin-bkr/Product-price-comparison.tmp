# 🛒 Tunisian E-commerce Price Comparison App

A Python-based web scraping application that helps you find the best prices for products across Tunisian e-commerce websites.

## 🌟 Features

### 🔍 Search Mode
- **Automatic Product Search**: Enter a product name and let the app search across multiple stores
- **Store Selection**: Choose which stores to search (Mytek, TunisiaNet, SBS Informatique)
- **Best Price Discovery**: Automatically finds the cheapest matching product at each store

### 🔗 Manual Mode
- **Precise Control**: Paste specific product URLs for exact comparison
- **Universal Scraping**: Works with ANY product - no hardcoded product names
- **Multi-Site Comparison**: Compare prices across multiple stores simultaneously

### 📊 Results & Export
- **Clean Interface**: Beautiful Streamlit UI with instant results
- **Smart Price Detection**: Handles various formats (TND, DT, decimals, etc.)
- **CSV Export**: Download comparison results for further analysis
- **Savings Calculator**: See exactly how much you save with the best deal

## 📋 Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

## 🚀 Installation & Setup

### Step 1: Install Dependencies

```bash
pip install -r requirements-python.txt
```

This will install:
- `streamlit` - Web application framework
- `requests` - HTTP library for fetching web pages
- `beautifulsoup4` - HTML parsing library
- `lxml` - Fast XML/HTML parser
- `pandas` - Data manipulation for results

### Step 2: Run the Application

```bash
streamlit run app.py
```

The app will open automatically in your default web browser at `http://localhost:8501`

## 📖 How to Use

### Search Mode (Recommended)

1. **Select "Search by Product Name" mode**
2. **Enter product name** (e.g., "Logitech wireless mouse", "Samsung Galaxy S23")
3. **Select stores** to search (or select all)
4. **Click "Search & Compare"**
5. **View results** showing the cheapest product found at each store
6. **Download results** as CSV if needed

**Example:**
```
Search: "wireless mouse"
Stores: Mytek, TunisiaNet, Zoom
Result: Finds cheapest wireless mouse at each store
```

### Manual Mode (For Specific Products)

1. **Select "Manual URL Entry" mode**
2. **Find products** on e-commerce sites
3. **Copy URLs** of the exact products you want to compare
4. **Paste URLs** (one per line)
5. **Click "Compare Prices"**
6. **View results** and download

**Example:**
```
https://www.mytek.tn/informatique/logitech-mouse.html
https://www.tunisianet.com.tn/peripheriques/logitech-mouse.html
https://www.zoom.com.tn/informatique/logitech-mouse.html
```

## 🏗️ Project Structure

```
project/
├── app.py                          # Streamlit UI (main entry point)
├── scraper.py                      # Product page scraper (manual mode)
├── search_engine.py                # Search orchestration (search mode)
├── stores_config.py                # Store-specific configurations
├── requirements-python.txt         # Python dependencies
└── README_PRICE_COMPARISON.md     # Documentation
```

### File Descriptions

#### `app.py` - User Interface
- Streamlit-based web interface
- Two modes: Search and Manual
- Handles user input and displays results
- CSV export functionality

#### `scraper.py` - Manual URL Scraper
- Generic product page scraper
- Extracts name and price from any product URL
- Multiple extraction strategies for robustness

#### `search_engine.py` - Search Orchestration
- Manages multi-store searching
- Parallel execution for speed
- Result comparison and ranking

#### `stores_config.py` - Store Configurations
- **THIS IS WHERE YOU ADD/MODIFY STORES**
- Each store has its own class
- Contains search URL format and parsing logic
- Easy to extend with new stores

## 🔧 Architecture & Design

### Modular Store System

Each store is implemented as a separate class inheriting from `BaseStore`:

```python
class MytekStore(BaseStore):
    @property
    def name(self) -> str:
        return "Mytek"

    @property
    def base_url(self) -> str:
        return "https://www.mytek.tn"

    def search_url(self, query: str) -> str:
        # Build search URL
        return f"{self.base_url}/recherche?s={query}"

    def extract_products(self, html_content: str, query: str) -> List[Dict]:
        # Parse search results page
        # Return list of products with name, price, url
```

### Why This Architecture?

1. **Separation of Concerns**: UI, scraping, and search logic are separate
2. **Easy to Extend**: Add new stores by creating a new class
3. **Easy to Maintain**: Update a store by editing only its class
4. **Reusable**: Each module can be used independently
5. **Type-Safe**: Uses type hints for clarity

## 🛠️ Customization Guide

### Adding a New Store

**1. Open `stores_config.py`**

**2. Create a new store class:**

```python
class NewStoreStore(BaseStore):
    @property
    def name(self) -> str:
        return "NewStore"  # Display name

    @property
    def base_url(self) -> str:
        return "https://www.newstore.tn"

    def search_url(self, query: str) -> str:
        # Figure out the search URL format
        # Visit the site and search for something
        # Look at the URL, it might be like:
        # https://www.newstore.tn/search?q=YOURQUERY
        encoded_query = quote_plus(query)
        return f"{self.base_url}/search?q={encoded_query}"

    def extract_products(self, html_content: str, query: str) -> List[Dict]:
        soup = BeautifulSoup(html_content, 'lxml')
        products = []

        # Find product containers
        # Right-click on a product in the search results
        # Select "Inspect Element"
        # Find the CSS selector for the product container
        product_items = soup.select('div.product-item')  # Example selector

        for item in product_items[:10]:
            try:
                # Extract name
                name_elem = item.select_one('h3 a')  # Find this in inspector
                if not name_elem:
                    continue
                name = name_elem.get_text(strip=True)

                # Extract URL
                url = name_elem.get('href', '')
                if url and not url.startswith('http'):
                    url = self.base_url + url

                # Extract price
                price_elem = item.select_one('.price')  # Find this in inspector
                price = None
                if price_elem:
                    price = self._extract_price_from_text(price_elem.get_text(strip=True))

                if name and price and url:
                    products.append({
                        'name': name,
                        'price': price,
                        'url': url
                    })
            except Exception:
                continue

        return products
```

**3. Register the store in `AVAILABLE_STORES`:**

```python
AVAILABLE_STORES = {
    'mytek': MytekStore(),
    'tunisianet': TunisiaNetStore(),
    'newstore': NewStoreStore(),  # Add this line
}
```

**4. Test it!** The store will now appear in the UI automatically.

### Removing a Store

**Option 1: Comment it out**
```python
AVAILABLE_STORES = {
    'mytek': MytekStore(),
    # 'gaming': GamingTNStore(),  # Temporarily disabled
}
```

**Option 2: Delete the entry**
```python
AVAILABLE_STORES = {
    'mytek': MytekStore(),
    # GamingTNStore completely removed
}
```

### Updating a Store (When Site Changes)

If a store changes its HTML structure:

**1. Find the store class in `stores_config.py`**

**2. Update the selectors:**

```python
def extract_products(self, html_content: str, query: str) -> List[Dict]:
    soup = BeautifulSoup(html_content, 'lxml')
    products = []

    # OLD: product_items = soup.select('div.product-item')
    # NEW: They changed it to 'article.product-card'
    product_items = soup.select('article.product-card')

    for item in product_items[:10]:
        # Update name selector if needed
        name_elem = item.select_one('h3.title a')  # Updated selector

        # Update price selector if needed
        price_elem = item.select_one('span.current-price')  # Updated selector
```

**3. Test the store** to make sure it works again.

### How to Find Selectors

1. **Visit the store's website**
2. **Search for any product**
3. **Right-click on a product** in the results
4. **Select "Inspect" or "Inspect Element"**
5. **Look at the HTML structure**:
   - Find the container for each product (usually `div`, `article`, or `li`)
   - Find the element with the product name (usually `h2`, `h3`, or `a`)
   - Find the element with the price (usually has class `price`)
6. **Use CSS selectors**:
   - By class: `.product-item` or `div.product-item`
   - By ID: `#product-list`
   - By tag: `article` or `h3`
   - Combined: `article.product h3 a`

## 📊 Output Format

### Search Mode Results:
- **Store**: Name of the store
- **Product Name**: Best matching product found
- **Price (TND)**: Price in Tunisian Dinars
- **Product Link**: Direct link to the product

### Manual Mode Results:
- **Site**: Domain name
- **Product Name**: Extracted product name
- **Price (TND)**: Extracted price
- **Product Link**: Original URL

### CSV Export:
Same columns as the table, compatible with Excel and Google Sheets.

## 🚨 Troubleshooting

### "No products found"

**Search Mode Causes:**
- Search term too vague or too specific
- Store doesn't have that product
- Store's search is returning no results

**Solutions:**
1. Try different search terms
2. Make search more specific or more general
3. Check if product exists on the store's site manually

### "Could not find price on page"

**Manual Mode Causes:**
- Wrong URL (search page instead of product page)
- Store changed its HTML structure
- JavaScript-rendered prices (not in raw HTML)

**Solutions:**
1. Verify URL is a product page
2. Update store selectors in `stores_config.py`
3. Some stores may require browser automation (advanced)

### Store Always Fails

**Causes:**
- Store is blocking automated requests
- Store changed search URL format
- Store changed HTML structure
- Network issues

**Solutions:**
1. Check if the store's website is accessible
2. Update `search_url()` method with correct format
3. Update `extract_products()` with correct selectors
4. Add delays or headers if needed

### Import Errors

**Error:** `ModuleNotFoundError: No module named 'streamlit'`

**Solution:**
```bash
pip install -r requirements-python.txt
```

## 💡 Tips & Best Practices

### For Best Search Results:

1. **Be Specific**: "Logitech MX Master 3" > "mouse"
2. **Use English or French**: Most stores support both
3. **Include Brand Names**: "Samsung Galaxy S23" > "smartphone"
4. **Select Relevant Stores**: Don't search gaming stores for phones

### For Manual Mode:

1. **Use Product Pages**: Not category or search pages
2. **Compare Similar Products**: Same brand/model for fair comparison
3. **Check Specifications**: Ensure products are identical

### Performance:

1. **Search Mode is Parallel**: Searches all stores at once (fast!)
2. **Manual Mode is Sequential**: Scrapes one URL at a time
3. **Limit Store Selection**: Only search relevant stores to save time

### Maintenance:

1. **Test Regularly**: Stores update their sites
2. **Update Selectors**: When a store breaks, update its class
3. **Check Error Messages**: They tell you what went wrong

## 🔒 Legal & Ethical Considerations

- This tool is for **personal use** and price comparison
- Respect website Terms of Service
- Don't spam requests (use reasonable delays)
- Always verify prices on actual site before purchasing
- This tool does NOT store or share scraped data
- Web scraping may be restricted by some sites

## 🤝 Sharing with Friends

### To Share This App:

**Option 1: Share Files**
1. Send them: `app.py`, `scraper.py`, `search_engine.py`, `stores_config.py`, `requirements-python.txt`
2. Share installation instructions

**Option 2: Share Instructions**
```
1. Install Python (python.org)
2. Save all files to a folder
3. Open terminal in that folder
4. Run: pip install -r requirements-python.txt
5. Run: streamlit run app.py
6. Open browser to http://localhost:8501
```

## 📞 Maintenance & Updates

### Regular Maintenance Tasks:

**Weekly:**
- Test each store to ensure it's working
- Check for broken links

**When a Store Breaks:**
1. Open `stores_config.py`
2. Find the store's class
3. Update selectors using browser inspector
4. Test and verify

**Adding New Products to Compare:**
- No maintenance needed! Just use the app

## 🎯 Advanced Usage

### Command-Line Usage

You can use the search engine directly from Python:

```python
from search_engine import quick_search, print_results

# Search all stores
results = quick_search("wireless mouse")
print_results(results)

# Search specific stores
results = quick_search("iPhone 15", ['mytek', 'zoom'])
print_results(results)
```

### Programmatic Access

```python
from stores_config import get_store

# Get a specific store
mytek = get_store('mytek')

# Search manually
result = mytek.search_product("Samsung Galaxy")
print(f"Price: {result['price']} TND")
```

## 🌐 Supported Stores

Currently supported Tunisian e-commerce stores:

- **Mytek** (www.mytek.tn) - Electronics & computers
- **TunisiaNet** (www.tunisianet.com.tn) - Electronics & appliances
- **SBS Informatique** (www.sbsinformatique.com) - Computers & accessories

### Want to Add More Stores?

See "Adding a New Store" section above. It's easy!

**Note:** We've focused on stores with reliable search functionality and consistent HTML structure to ensure accurate results.

## 🎉 Future Enhancements (Ideas)

- Price history tracking
- Email alerts for price drops
- Product recommendations
- Price trend graphs
- Mobile app version
- Browser extension
- Automated daily scans
- Store ratings & reviews

---

**Happy Shopping! 🛍️ Save Money! 💰**

Need help? Check the troubleshooting section or open the code files - they're well-commented!
