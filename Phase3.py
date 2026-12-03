import difflib              # part of Python standard library
import pandas as pd

def clean_customers(df_customers):
    # removes any possible negative id values
    df_customers['customer_id'] = df_customers['customer_id'].abs()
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
    clean_orders = pd.read_csv('orders_clean.csv')

    # ensure all quantities are numeric
    items['quantity'] = pd.to_numeric(items['quantity'], errors='coerce')

    # remove invalid rows
    invalid_count = items['quantity'].isna().sum()
    items = items.dropna(subset=['quantity']).copy()

    # fix the negatives -- use absolute val
    neg_count = (items['quantity'] < 0).sum()
    items['quantity'] = items['quantity'].abs()

    # remove duplicate items
    dupes_count = items.duplicated(
        subset=['order_id', 'product_id', 'quantity']
    ).sum()
    items = items.drop_duplicates(
        subset=['order_id', 'product_id', 'quantity'],
        keep='first'
    )

    # remove items with a order ID that doesnt exist
    init_count = len(items)
    items = items[
        items['order_id'].isin(clean_orders['order_id'])
    ].copy()
    invalid_orders_count = init_count - len(items)

    # remove items with a product ID that doesnt exist
    init_count = len(items)
    items = items[
        items['product_id'].isin(products['product_id'])
    ].copy()
    invalid_products_removed = init_count - len(items)

    # write the now cleaned data to a file
    output_name = 'clean_order_items.csv'
    items.to_csv(output_name, index=False)

def clean_products(products):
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

def clean_orders(orders, items, products, customers):
    # Calculate sales amount - get product price based on items w/ same order id
    for i in range(len(items)):
        o = items.loc[i, "order_id"]
        if o >= len(orders):
            continue
        if orders.loc[orders["order_id"] == o, "sales_amount"].values[0] >= 0:
            continue
        p = items.loc[i, "product_id"]
        if p >= len(products):
            continue
        amt = products.loc[products["product_id"] == p, "unit_price"].values[0]
        amt *= items.loc[i, "quantity"]
        orders.loc[orders["order_id"] == o, "sales_amount"] += amt

    for i in range(len(orders)):
        if orders.loc[i, "sales_amount"] < 0:
            orders.loc[i, "sales_amount"] = 0

    # Calculate tax amount - city tax percentage * sales_amount
    tax = {"Syracuse": 0.081, "Buffalo": 0.0812, "Rochester": 0.0814, "Albany": 0.0811, "Ithaca": 0.0812}

    for i in range(len(orders)):
        if orders.loc[i, "tax_amount"] >= 0:
            continue
        orders.loc[i, "tax_amount"] = 0
        c = orders.loc[i, "customer_id"]
        if c >= len(customers):
            orders.drop(i, inplace=True)
            continue
        city = customers.loc[c, "city"]
        orders.loc[i, "tax_amount"] = orders.loc[i, "sales_amount"] * tax[city]

    # Address missing/incorrect values
    for i in range(len(orders)):
        # Orders need an order date
        if pd.isna(orders.iloc[i, 2]):
            # Set order date to ship date
            orders.iloc[i, 2] = orders.iloc[i, 3]
        # Ship date must come after order date
        if orders.iloc[i, 2] > orders.iloc[i, 3]:
            # If ship date before order date, make ship date same as order date
            orders.iloc[i, 3] = orders.iloc[i, 2]

    # Drop any order whose customer_id does not exist in customer database
    for c_id in orders["customer_id"]:
        if c_id not in customers["customer_id"]:
            orders = orders[orders["customer_id"] != c_id]

    # Remove any duplicates (outside of order_id)
    orders.drop_duplicates(subset=["customer_id", "order_date", "ship_date", "sales_amount", "tax_amount", "discount"])

    # Normalization - convert dates into datetime format
    pd.to_datetime(orders.loc[:, "order_date"])
    pd.to_datetime(orders.loc[:, "ship_date"])

    # write the now cleaned data to a file
    orders.to_csv("orders_clean.csv")

def combine_tables(clean_customers_filename, clean_items_filename, clean_products_filename, clean_orders_filename):
    # read in the four cleanec datasets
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
    # read in uncleaned data
    orders = pd.read_csv("Retail_Data_Cleaning_Project_Large/orders_large.csv")
    customers = pd.read_csv("Retail_Data_Cleaning_Project_Large/customers_large.csv")
    items = pd.read_csv("Retail_Data_Cleaning_Project_Large/order_items_large.csv")
    products = pd.read_csv("Retail_Data_Cleaning_Project_Large/products_large.csv")

    # clean the four datasets
    clean_customers(customers)
    clean_products(products)
    clean_orders(orders, items, products, customers)
    clean_items(items, products)

    #combine the datasets
    combine_tables("customers_large_clean.csv", "clean_order_items.csv", "clean_products_large.csv", "orders_clean.csv")

main()