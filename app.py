"""
Tunisian E-commerce Price Comparison App
=========================================
A Streamlit application for comparing product prices across Tunisian e-commerce sites.

FEATURES:
---------
1. SEARCH MODE: Search by product name across multiple stores
2. MANUAL MODE: Paste specific product URLs for comparison

HOW TO USE:
-----------
Run the app: streamlit run app.py
Choose your mode (Search or Manual)
Enter your product or URLs
Click the button to compare prices
"""

import streamlit as st
import pandas as pd
from io import StringIO

from scraper import scrape_multiple_urls
from search_engine import search_across_stores, get_available_store_list, compare_search_results
from stores_config import AVAILABLE_STORES


st.set_page_config(
    page_title="Price Comparison - Tunisia",
    page_icon="🛒",
    layout="wide"
)


st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f2937;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #6b7280;
        margin-bottom: 2rem;
    }
    .instruction-box {
        background-color: #f3f4f6;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #3b82f6;
        margin-bottom: 2rem;
    }
    .best-price {
        background-color: #d1fae5;
        font-weight: 600;
        color: #065f46;
    }
    .error-text {
        color: #dc2626;
        font-size: 0.875rem;
    }
    .mode-selector {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 2px solid #e5e7eb;
        margin-bottom: 2rem;
    }
    .store-chip {
        display: inline-block;
        background-color: #3b82f6;
        color: white;
        padding: 0.25rem 0.75rem;
        border-radius: 1rem;
        margin: 0.25rem;
        font-size: 0.875rem;
    }
    </style>
""", unsafe_allow_html=True)


st.markdown('<div class="main-header">🛒 Tunisian E-commerce Price Comparison</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Find the best deals across multiple online stores</div>', unsafe_allow_html=True)


st.markdown("### 🎯 Choose Your Search Mode")

search_mode = st.radio(
    "How would you like to search?",
    ["🔍 Search by Product Name", "🔗 Manual URL Entry"],
    horizontal=True,
    help="Search Mode: Automatically searches across multiple stores | Manual Mode: Compare specific product URLs"
)

st.markdown("---")


if search_mode == "🔍 Search by Product Name":

    st.markdown("### 🔍 Product Search")

    st.markdown("""
    <div class="instruction-box">
        <h4>📋 How to Use Search Mode:</h4>
        <ol>
            <li>Enter a product name (e.g., "Logitech wireless mouse", "Samsung Galaxy S23")</li>
            <li>Select which stores to search (or select all)</li>
            <li>Click <strong>"Search & Compare"</strong></li>
            <li>View the cheapest product found at each store</li>
        </ol>
        <p><strong>💡 Tip:</strong> Use specific product names for better results!</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])

    with col1:
        search_query = st.text_input(
            "Enter product name",
            placeholder="e.g., Logitech wireless mouse, Samsung Galaxy S23, iPhone 15...",
            help="Enter the product you want to search for across stores"
        )

    with col2:
        st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("#### 🏪 Select Stores to Search")

    store_list = get_available_store_list()

    col1, col2 = st.columns([4, 1])
    with col1:
        select_all = st.checkbox("Select All Stores", value=True)
    with col2:
        pass

    if select_all:
        selected_stores = st.multiselect(
            "Stores",
            options=[s['id'] for s in store_list],
            default=[s['id'] for s in store_list],
            format_func=lambda x: next((s['name'] for s in store_list if s['id'] == x), x),
            label_visibility="collapsed"
        )
    else:
        selected_stores = st.multiselect(
            "Stores",
            options=[s['id'] for s in store_list],
            default=[],
            format_func=lambda x: next((s['name'] for s in store_list if s['id'] == x), x),
            label_visibility="collapsed"
        )

    if selected_stores:
        st.markdown(
            f"**Selected:** {', '.join([next((s['name'] for s in store_list if s['id'] == sid), sid) for sid in selected_stores])}",
            unsafe_allow_html=True
        )

    col1, col2, col3 = st.columns([1, 1, 3])
    with col1:
        search_button = st.button("🔍 Search & Compare", type="primary", use_container_width=True)
    with col2:
        clear_button = st.button("🗑️ Clear", use_container_width=True)

    if clear_button:
        st.rerun()

    if search_button:
        if not search_query or len(search_query.strip()) < 3:
            st.warning("⚠️ Please enter a product name (at least 3 characters)")
        elif not selected_stores:
            st.warning("⚠️ Please select at least one store to search")
        else:
            with st.spinner(f"🔄 Searching {len(selected_stores)} store(s) for '{search_query}'..."):
                results = search_across_stores(search_query.strip(), selected_stores)

            successful_results = [r for r in results if r['success']]
            failed_results = [r for r in results if not r['success']]

            st.markdown("---")
            st.markdown("### 📊 Search Results")

            if successful_results:
                df = pd.DataFrame(successful_results)
                df = df[['store', 'product_name', 'price', 'link']]
                df.columns = ['Store', 'Product Name', 'Price (TND)', 'Product Link']

                df = df.sort_values('Price (TND)', ascending=True).reset_index(drop=True)

                min_price = df['Price (TND)'].min()
                max_price = df['Price (TND)'].max()
                price_diff = max_price - min_price

                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("🏪 Stores Found", len(df))
                with col2:
                    st.metric("💰 Best Price", f"{min_price:.2f} TND")
                with col3:
                    best_site = df[df['Price (TND)'] == min_price]['Store'].iloc[0]
                    st.metric("🏆 Best Deal", best_site)
                with col4:
                    if price_diff > 0:
                        savings_percent = (price_diff / max_price) * 100
                        st.metric("💸 You Save", f"{price_diff:.2f} TND ({savings_percent:.1f}%)")
                    else:
                        st.metric("💸 You Save", "N/A")

                st.markdown("#### Detailed Results")

                def highlight_min(s):
                    if s.name == 'Price (TND)':
                        is_min = s == s.min()
                        return ['background-color: #d1fae5; font-weight: 600' if v else '' for v in is_min]
                    return ['' for _ in s]

                styled_df = df.style.apply(highlight_min, axis=0)

                st.dataframe(
                    styled_df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Product Link": st.column_config.LinkColumn("Product Link")
                    }
                )

                st.markdown("#### 📥 Export Results")
                csv_buffer = StringIO()
                df.to_csv(csv_buffer, index=False)
                csv_data = csv_buffer.getvalue()

                col1, col2 = st.columns([1, 4])
                with col1:
                    st.download_button(
                        label="Download CSV",
                        data=csv_data,
                        file_name=f"price_comparison_{search_query.replace(' ', '_')}.csv",
                        mime="text/csv",
                        use_container_width=True
                    )

            else:
                st.error("❌ No products found in any store. Try a different search term.")

            if failed_results:
                with st.expander(f"⚠️ Issues with {len(failed_results)} store(s) - Click to view"):
                    for result in failed_results:
                        st.markdown(f"""
                        <div style="background-color: #fee2e2; padding: 1rem; border-radius: 0.5rem; margin-bottom: 0.5rem;">
                            <strong>Store:</strong> {result['store']}<br>
                            <span class="error-text"><strong>Error:</strong> {result.get('error', 'Unknown error')}</span>
                        </div>
                        """, unsafe_allow_html=True)


else:

    st.markdown("### 🔗 Manual URL Entry")

    st.markdown("""
    <div class="instruction-box">
        <h4>📋 How to Use Manual Mode:</h4>
        <ol>
            <li>Find specific products on e-commerce sites</li>
            <li>Copy the product page URLs</li>
            <li>Paste them below (one URL per line)</li>
            <li>Click <strong>"Compare Prices"</strong></li>
        </ol>
        <p><strong>💡 Tip:</strong> This mode gives you precise control over which products to compare!</p>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("📝 Example URLs (Click to see examples)"):
        st.markdown("""
        **Example format:**
        ```
        https://www.mytek.tn/informatique/product-name.html
        https://www.tunisianet.com.tn/peripheriques/wireless-mouse.html
        https://www.zoom.com.tn/informatique/souris-sans-fil.html
        ```

        **Note:** Make sure to use the actual product page URL, not search results or category pages.
        """)

    placeholder_text = """# Paste product page URLs here (one per line)
# Example:
# https://www.mytek.tn/informatique/product-name.html
# https://www.tunisianet.com.tn/peripheriques/product-name.html

"""

    urls_input = st.text_area(
        "Product Page URLs",
        height=200,
        placeholder=placeholder_text,
        help="Enter one URL per line. Lines starting with # are ignored.",
        label_visibility="collapsed"
    )

    col1, col2, col3 = st.columns([1, 1, 3])
    with col1:
        compare_button = st.button("🔍 Compare Prices", type="primary", use_container_width=True)
    with col2:
        clear_button_manual = st.button("🗑️ Clear", use_container_width=True, key="clear_manual")

    if clear_button_manual:
        st.rerun()

    if compare_button:
        urls = [line.strip() for line in urls_input.split('\n')
                if line.strip() and not line.strip().startswith('#')]

        if not urls:
            st.warning("⚠️ Please enter at least one product URL to compare.")
        else:
            with st.spinner(f"🔄 Scraping {len(urls)} product page(s)..."):
                results = scrape_multiple_urls(urls)

            successful_results = [r for r in results if r['success']]
            failed_results = [r for r in results if not r['success']]

            st.markdown("---")
            st.markdown("### 📊 Comparison Results")

            if successful_results:
                df = pd.DataFrame(successful_results)
                df = df[['site', 'product_name', 'price', 'link']]
                df.columns = ['Site', 'Product Name', 'Price (TND)', 'Product Link']

                df = df.sort_values('Price (TND)', ascending=True).reset_index(drop=True)

                min_price = df['Price (TND)'].min()
                max_price = df['Price (TND)'].max()
                price_diff = max_price - min_price

                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("🏪 Sites Compared", len(df))
                with col2:
                    st.metric("💰 Best Price", f"{min_price:.2f} TND")
                with col3:
                    best_site = df[df['Price (TND)'] == min_price]['Site'].iloc[0]
                    st.metric("🏆 Best Deal", best_site)
                with col4:
                    if price_diff > 0:
                        savings_percent = (price_diff / max_price) * 100
                        st.metric("💸 Savings", f"{price_diff:.2f} TND ({savings_percent:.1f}%)")
                    else:
                        st.metric("💸 Savings", "N/A")

                st.markdown("#### Detailed Results")

                def highlight_min(s):
                    if s.name == 'Price (TND)':
                        is_min = s == s.min()
                        return ['background-color: #d1fae5; font-weight: 600' if v else '' for v in is_min]
                    return ['' for _ in s]

                styled_df = df.style.apply(highlight_min, axis=0)

                st.dataframe(
                    styled_df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Product Link": st.column_config.LinkColumn("Product Link")
                    }
                )

                st.markdown("#### 📥 Export Results")
                csv_buffer = StringIO()
                df.to_csv(csv_buffer, index=False)
                csv_data = csv_buffer.getvalue()

                col1, col2 = st.columns([1, 4])
                with col1:
                    st.download_button(
                        label="Download CSV",
                        data=csv_data,
                        file_name="price_comparison_manual.csv",
                        mime="text/csv",
                        use_container_width=True
                    )

            else:
                st.error("❌ No products could be scraped successfully. Please check your URLs.")

            if failed_results:
                st.markdown("---")
                st.markdown("### ⚠️ Errors")
                for result in failed_results:
                    st.markdown(f"""
                    <div style="background-color: #fee2e2; padding: 1rem; border-radius: 0.5rem; margin-bottom: 0.5rem;">
                        <strong>Site:</strong> {result.get('site', 'Unknown')}<br>
                        <strong>URL:</strong> {result['link']}<br>
                        <span class="error-text"><strong>Error:</strong> {result.get('error', 'Unknown error')}</span>
                    </div>
                    """, unsafe_allow_html=True)


st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #6b7280; padding: 2rem 0;">
    <p><strong>💡 Available Stores:</strong></p>
    <p>
""" + " • ".join([store.name for store in AVAILABLE_STORES.values()]) + """
    </p>
    <p style="margin-top: 1rem;"><strong>Tips:</strong></p>
    <ul style="list-style: none; padding: 0;">
        <li>✅ Use Search Mode for quick price comparison across stores</li>
        <li>✅ Use Manual Mode for specific products you've already found</li>
        <li>✅ Always verify prices on the actual site before purchasing</li>
        <li>✅ Share this app with friends to help them save money!</li>
    </ul>
</div>
""", unsafe_allow_html=True)
