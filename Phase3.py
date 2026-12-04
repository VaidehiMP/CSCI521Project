import difflib              # part of Python standard library
import pandas as pd

def clean_customers(df_customers):
    """
    Clean the customers dataset
    """

    # removes duplicates with same customer id
    checks = ['customer_id']
    df_customers = df_customers.drop_duplicates(checks)
    # removes duplicates where every column is same besides the customer id
    checks = ['first_name', 'last_name', 'email', 'phone', 'city', 'state', 'zip_code', 'signup_date']
    df_customers = df_customers.drop_duplicates(checks)
    # capitalizes all the names
    df_customers['first_name'] = df_customers['first_name'].str.capitalize()
    df_customers['last_name'] = df_customers['last_name'].str.capitalize()

    # put a filler value for email
    df_customers['email'] = df_customers['email'].fillna("N/A")

    # convert all states to their abbreviation
    states_map = {
        '(?i)^N.*Y.+': 'NY', '(?i)^A.*MA$': 'AL', '(?i)^A.*KA$': 'AK', '(?i)^A.*AS$': 'AR', '(?i)^C.*A$': 'CA',
        '(?i)^C.*O$': 'CO', '(?i)^C.*T$': 'CT', '(?i)^D': 'DE', '(?i)^F': 'FL', '(?i)^G': 'GA', '(?i)^H': 'HI',
        '(?i)^ID': 'ID', '(?i)^I.*S$': 'IN', '(?i)^IN': 'IN', '(?i)^IO': 'IO', '(?i)^K.*S$': 'KS', '(?i)^K.*Y$': 'KY',
        '(?i)^L': 'LA', '(?i)^M.*E$': 'ME', '(?i)^M.*D$': 'MD', '(?i)^M.*S$': 'MA', '(?i)^M.*N$': 'MI', 
        '(?i)^MI.*A$': 'MN', '(?i)^M.*SS.*SS': 'MS', '(?i)^M.*RI$': 'MO', '(?i)^MO.*A$': 'MT', '(?i)^N.*B': 'NE',
        '(?i)^N.*V': 'NV', '(?i)^N.*H': 'NH', '(?i)^N.*J': 'NJ', '(?i)^N.*M.*O$': 'NM', '(?i)^N.*C.*A$': 'NC',
        '(?i)^N.*D.*TA$': 'ND', '(?i)^O.*O$': 'OH', '(?i)^O.*A$': 'OK', '(?i)^O.*N$': 'OR', '(?i)^P': 'PA',
        '(?i)^R.*I': 'RI', '(?i)^S.*C': 'SC', '(?i)^S.*D': 'SD', '(?i)^T.*E$': 'TN', '(?i)^T.*S$': 'TX',
        '(?i)^U': 'UT', '(?i)^V.*T$': 'VT', '(?i)^V.*A$': 'VA', '(?i)^W.*ON$': 'WA', '(?i)^W.*IN$': 'WI',
        '(?i)^W.*V.+': 'WV', '(?i)^W.*G$': 'WY',
    }
    df_customers['state'] = df_customers['state'].replace(states_map, regex=True)

    # write the now cleaned data to a file
    df_customers.to_csv('customers_large_clean.csv', index=False)

def clean_items(items, products):
    """
    Clean the order items dataset
    """

    clean_orders = pd.read_csv('orders_clean.csv')

    # ensure all quantities are numeric
    items['quantity'] = pd.to_numeric(items['quantity'], errors='coerce')

    # remove invalid rows
    items = items.dropna(subset=['quantity']).copy()

    # fix the negatives -- use absolute val
    items['quantity'] = items['quantity'].abs()


    # remove duplicate items
    items = items.drop_duplicates(
        subset=['order_id', 'product_id', 'quantity'],
        keep='first'
    )

    # remove items with a order ID that doesnt exist
    items = items[
        items['order_id'].isin(clean_orders['order_id'])
    ].copy()

    # remove items with a product ID that doesnt exist
    items = items[
        items['product_id'].isin(products['product_id'])
    ].copy()


    # write the now cleaned data to a file
    output_name = 'clean_order_items.csv'
    items.to_csv(output_name, index=False)

def clean_products(products):
    """
    Clean the products dataset
    """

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
        lambda x: max(categories, key= lambda y: difflib.SequenceMatcher(None, x, y).ratio())
        if pd.notna(x) and max(difflib.SequenceMatcher(None, x, y).ratio() for y in categories) >= 0.8
        else x
    )
    # Subcategory
    subcategories = ['Basic', 'General', 'Premium']
    products['subcategory'] = products['subcategory'].apply(
        lambda x: max(subcategories, key= lambda y: difflib.SequenceMatcher(None, x, y).ratio())
            if pd.notna(x) and max(difflib.SequenceMatcher(None, x, y).ratio() for y in subcategories) >= 0.8
            else x
    )

    # Correcting negative prices
    products['unit_price'] = products['unit_price'].abs()


    # Correcting zero price
    median = products.loc[products['unit_price'] != 0, 'unit_price'].median()
    products.loc[products['unit_price'] == 0, 'unit_price'] = median;


    # Write back to file
    products.to_csv("clean_products_large.csv", index=False)

def calculate_tax(orders, customers):
    """
    Calculate tax based on order's tax and sales amount, and customer's city
    """
    orders = orders.copy()
    customers = customers[["customer_id", "city"]].copy()

    orders["customer_id"] = orders["customer_id"].astype("string").str.strip()
    customers["customer_id"] = customers["customer_id"].astype("string").str.strip()
    orders[["sales_amount", "tax_amount"]] = orders[
        ["sales_amount", "tax_amount"]
    ].apply(pd.to_numeric, errors="coerce").fillna(0)

    joined = orders.merge(customers, on="customer_id", how="left")
    joined["city"] = joined["city"].fillna("(unmatched customer)")
    totals = joined.groupby("city")[["sales_amount", "tax_amount"]].sum()

    return (totals["tax_amount"] / totals["sales_amount"]).where(
        totals["sales_amount"] != 0, 0
    ).to_dict()

def clean_orders(orders, items, products, customers):
    """
    Clean the orders dataset before the order items are cleaned
    """

    # Default shipping date to be the same date as the order date.
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    orders["ship_date"] = pd.to_datetime(orders["ship_date"])

    early_ship = orders["ship_date"] < orders["order_date"]
    orders.loc[early_ship, "ship_date"] = orders.loc[early_ship, "order_date"]


    # For all negative sales amount, summing up each order item’s quantity * unit price
    # if product id is not found, their sales were recalculated using the known item prices
    # treating missing prices as 0.
    products["unit_price"] = pd.to_numeric(products["unit_price"])
    items["quantity"] = pd.to_numeric(items["quantity"])
    orders["sales_amount"] = pd.to_numeric(orders["sales_amount"])

    product_prices = products.set_index("product_id")["unit_price"]
    items["line_total"] = items["quantity"] * items["product_id"].map(product_prices)
    item_totals = items.groupby("order_id")["line_total"].sum()

    negative_sales = orders["sales_amount"] < 0
    orders.loc[negative_sales, "sales_amount"] = (
        orders.loc[negative_sales, "order_id"].map(item_totals).fillna(0).round(2)
    )

    # fix negative tax amount

    city_tax_rates = calculate_tax(orders, customers)

    city_lookup = (
        customers.drop_duplicates("customer_id", keep="last")
        .set_index("customer_id")["city"]
    )
    orders["city"] = orders["customer_id"].map(city_lookup)

    orders["sales_amount"] = pd.to_numeric(orders["sales_amount"])
    orders["tax_amount"] = pd.to_numeric(orders["tax_amount"])
    rates = orders["city"].map(city_tax_rates)
    fix = (orders["tax_amount"] < 0) & rates.notna()

    orders.loc[fix, "tax_amount"] = (orders.loc[fix, "sales_amount"] * rates[fix]).round(2)
    orders = orders.drop(columns="city")

    # delete all the rows where customer id is not found in customer's table.
    customer_ids = customers["customer_id"]

    orders = orders[orders["customer_id"].isin(customer_ids)].copy()

    orders.to_csv("orders_clean.csv", index=False)

def clean_orders_without_items():
    """
    Clean the orders dataset based on the cleaned order items
    """
    clean_items = pd.read_csv("clean_order_items.csv")
    clean_orders = pd.read_csv("orders_clean.csv")
    # remove orders with a order ID that doesnt exist in the cleaned order items
    # which means the orders have no items
    clean_orders = clean_orders[
        clean_orders['order_id'].isin(clean_items['order_id'])
    ].copy()

    clean_orders.to_csv("orders_clean.csv", index=False)

def combine_tables(clean_customers_filename, clean_items_filename, clean_products_filename, clean_orders_filename):
    """
    Combine all four datasets, keeping only valid orders
    """

    # read in the four cleaned datasets
    orders = pd.read_csv(clean_orders_filename, dtype={
        "order_id": "string", "customer_id": "string"
    })
    items = pd.read_csv(clean_items_filename, dtype={
        "order_id": "string", "product_id": "string"
    })
    customers = pd.read_csv(clean_customers_filename, dtype={
        "customer_id": "string"
    }, keep_default_na=False, na_values=[''])
    products = pd.read_csv(clean_products_filename, dtype={
        "product_id": "string"
    })

    # use left join to merge all four tables
    master = orders.merge(items, on="order_id", how="left", validate="one_to_many")
    master = master.merge(customers, on="customer_id", how="left", validate="many_to_one")
    master = master.merge(products, on="product_id", how="left", validate="many_to_one")

    # write the now combined data to a file
    master.to_csv("orders_master.csv", index=False)

def main():
    """
    Clean the four datasets and combine them into a master table
    """

    # read in uncleaned data
    orders = pd.read_csv("Retail_Data_Cleaning_Project_Large/orders_large.csv")
    customers = pd.read_csv("Retail_Data_Cleaning_Project_Large/customers_large.csv")
    items = pd.read_csv("Retail_Data_Cleaning_Project_Large/order_items_large.csv")
    products = pd.read_csv("Retail_Data_Cleaning_Project_Large/products_large.csv")

    # clean the four datasets
    clean_customers(customers)
    clean_products(products)
    # cleans the orders given unclean items which need cleaned orders to clean
    clean_orders(orders, items, products, customers)
    clean_items(items, products)
    # remove orders without order items
    clean_orders_without_items()

    #combine the datasets
    combine_tables("customers_large_clean.csv", "clean_order_items.csv", "clean_products_large.csv", "orders_clean.csv")

main()