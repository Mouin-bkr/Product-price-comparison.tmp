"""
Product Search Engine Module
=============================
This module handles searching for products across multiple stores simultaneously.

Key Functions:
- search_across_stores(): Search multiple stores in parallel
- search_single_store(): Search a single store
- compare_search_results(): Process and rank results
"""

from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
from stores_config import get_store, AVAILABLE_STORES
import time


def search_single_store(store_id: str, query: str) -> Dict:
    """
    Search for a product in a single store.

    Args:
        store_id: Store identifier (e.g., 'mytek')
        query: Product search term

    Returns:
        Dictionary with search results and metadata
    """
    store = get_store(store_id)

    if not store:
        return {
            'store': store_id,
            'product_name': 'N/A',
            'price': None,
            'link': '',
            'success': False,
            'error': 'Store not found'
        }

    try:
        result = store.search_product(query)
        return result
    except Exception as e:
        return {
            'store': store.name,
            'product_name': 'N/A',
            'price': None,
            'link': '',
            'success': False,
            'error': f'Search error: {str(e)}'
        }


def search_across_stores(query: str, store_ids: List[str], max_workers: int = 5) -> List[Dict]:
    """
    Search for a product across multiple stores simultaneously.

    This function uses ThreadPoolExecutor to search multiple stores in parallel,
    which significantly speeds up the comparison process.

    Args:
        query: Product search term (e.g., "logitech wireless mouse")
        store_ids: List of store IDs to search (e.g., ['mytek', 'zoom'])
        max_workers: Maximum number of concurrent searches (default: 5)

    Returns:
        List of result dictionaries, one per store

    Example:
        >>> results = search_across_stores("wireless mouse", ['mytek', 'zoom'])
        >>> for result in results:
        ...     if result['success']:
        ...         print(f"{result['store']}: {result['price']} TND")
    """
    results = []

    # Use ThreadPoolExecutor for parallel searching
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all search tasks
        future_to_store = {
            executor.submit(search_single_store, store_id, query): store_id
            for store_id in store_ids
        }

        # Collect results as they complete
        for future in as_completed(future_to_store):
            store_id = future_to_store[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                # If a search completely fails, add error result
                store = get_store(store_id)
                store_name = store.name if store else store_id
                results.append({
                    'store': store_name,
                    'product_name': 'N/A',
                    'price': None,
                    'link': '',
                    'success': False,
                    'error': f'Critical error: {str(e)}'
                })

    return results


def compare_search_results(results: List[Dict]) -> Dict:
    """
    Analyze search results and extract comparison statistics.

    Args:
        results: List of search result dictionaries

    Returns:
        Dictionary with:
        - successful_count: Number of successful searches
        - failed_count: Number of failed searches
        - best_price: Lowest price found
        - best_store: Store with the best price
        - price_range: Difference between highest and lowest price
        - all_results: Sorted list of all results
    """
    successful_results = [r for r in results if r['success'] and r['price']]
    failed_results = [r for r in results if not r['success']]

    comparison = {
        'successful_count': len(successful_results),
        'failed_count': len(failed_results),
        'best_price': None,
        'best_store': None,
        'worst_price': None,
        'price_range': None,
        'all_results': results
    }

    if successful_results:
        # Sort by price
        sorted_results = sorted(successful_results, key=lambda x: x['price'])

        comparison['best_price'] = sorted_results[0]['price']
        comparison['best_store'] = sorted_results[0]['store']
        comparison['worst_price'] = sorted_results[-1]['price']
        comparison['price_range'] = sorted_results[-1]['price'] - sorted_results[0]['price']

    return comparison


def get_available_store_list() -> List[Dict[str, str]]:
    """
    Get a list of all available stores for UI display.

    Returns:
        List of dictionaries with 'id' and 'name' keys

    Example:
        >>> stores = get_available_store_list()
        >>> for store in stores:
        ...     print(f"{store['id']}: {store['name']}")
        mytek: Mytek
        zoom: Zoom
    """
    return [
        {'id': store_id, 'name': store.name}
        for store_id, store in AVAILABLE_STORES.items()
    ]


def validate_query(query: str) -> tuple[bool, str]:
    """
    Validate a search query.

    Args:
        query: Search term to validate

    Returns:
        Tuple of (is_valid, error_message)

    Example:
        >>> is_valid, error = validate_query("mouse")
        >>> if not is_valid:
        ...     print(error)
    """
    if not query or not query.strip():
        return False, "Search query cannot be empty"

    if len(query.strip()) < 3:
        return False, "Search query must be at least 3 characters"

    if len(query) > 200:
        return False, "Search query is too long (max 200 characters)"

    return True, ""


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def quick_search(query: str, stores: List[str] = None) -> List[Dict]:
    """
    Quick search function for command-line or script usage.

    Args:
        query: Product to search for
        stores: List of store IDs (if None, searches all stores)

    Returns:
        List of search results

    Example:
        >>> from search_engine import quick_search
        >>> results = quick_search("wireless mouse", ['mytek', 'zoom'])
        >>> for r in results:
        ...     if r['success']:
        ...         print(f"{r['store']}: {r['price']} TND")
    """
    if stores is None:
        stores = list(AVAILABLE_STORES.keys())

    return search_across_stores(query, stores)


def print_results(results: List[Dict]):
    """
    Pretty print search results to console.

    Args:
        results: List of search result dictionaries

    Example:
        >>> from search_engine import quick_search, print_results
        >>> results = quick_search("wireless mouse")
        >>> print_results(results)
    """
    print("\n" + "="*80)
    print("SEARCH RESULTS")
    print("="*80 + "\n")

    successful = [r for r in results if r['success']]
    failed = [r for r in results if not r['success']]

    if successful:
        print(f"✓ Found products in {len(successful)} store(s):\n")
        sorted_results = sorted(successful, key=lambda x: x['price'])

        for i, result in enumerate(sorted_results, 1):
            marker = "★ BEST PRICE" if i == 1 else ""
            print(f"{i}. {result['store']} - {result['price']:.2f} TND {marker}")
            print(f"   {result['product_name']}")
            print(f"   {result['link']}\n")

    if failed:
        print(f"\n✗ Could not search {len(failed)} store(s):\n")
        for result in failed:
            print(f"  • {result['store']}: {result.get('error', 'Unknown error')}")

    print("="*80 + "\n")
