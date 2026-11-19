import os
import pandas as pd
import difflib

# Reads in full dataset
products = pd.read_csv("products_large.csv")
orders = pd.read_csv("orders_large.csv")
customers = pd.read_csv("customers_large.csv")
items = pd.read_csv("order_items_large.csv")


# Standardizing capitalization

# Category
products['category'] = products['category'].str.capitalize()
# Subcategory
products['subcategory'] = products['subcategory'].str.capitalize()
# Brand
products['brand'] = (products['brand'].str[:1].str.upper() + products['brand'].str[1:-1].str.lower() + products['brand'].str[-1:].str.upper())


# Correcting typos

# Category
categories = ['Electronics', 'Home', 'Sports']
products['category'] = products['category'].apply(
    lambda x: min(categories, key= lambda y: difflib.SequenceMatcher(None, x, y).ratio())
    if pd.notna(x) and min(difflib.SequenceMatcher(None, x, y).ratio() for y in categories) >= 0.8
    else x
)
# Subcategory
subcategories = ['Basic', 'General', 'Premium']
products['subcategory'] = products['subcategory'].apply(
    lambda x: min(subcategories, key= lambda y: difflib.SequenceMatcher(None, x, y).ratio())
        if pd.notna(x) and min(difflib.SequenceMatcher(None, x, y).ratio() for y in subcategories) >= 0.8
        else x
)


# Correcting negative prices
products['unit_price'] = products['unit_price'].abs()


# Correcting zero price
median = products.loc[products['unit_price'] != 0, 'unit_price'].median()
products.loc[products['unit_price'] == 0, 'unit_price'] = median;


# Write back to file
products.to_csv("clean_products_large.csv", index=False)