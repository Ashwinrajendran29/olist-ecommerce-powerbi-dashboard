"""
Prepare the Olist e-commerce data for a Power BI star schema.

Input : the 9 raw CSVs from Kaggle (olistbr/brazilian-ecommerce) in data/raw/
Output: 5 clean CSVs in data/clean/  (2 fact tables + 3 dimensions; DimDate is built in DAX)

Run:  python prep/prepare_data.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "clean"
OUT.mkdir(parents=True, exist_ok=True)

# Brazilian states -> official macro-regions (used for regional analysis and RLS)
REGION = {
    "AC": "North", "AP": "North", "AM": "North", "PA": "North", "RO": "North", "RR": "North", "TO": "North",
    "AL": "Northeast", "BA": "Northeast", "CE": "Northeast", "MA": "Northeast", "PB": "Northeast",
    "PE": "Northeast", "PI": "Northeast", "RN": "Northeast", "SE": "Northeast",
    "DF": "Central-West", "GO": "Central-West", "MT": "Central-West", "MS": "Central-West",
    "ES": "Southeast", "MG": "Southeast", "RJ": "Southeast", "SP": "Southeast",
    "PR": "South", "RS": "South", "SC": "South",
}


def read(name, **kw):
    return pd.read_csv(RAW / name, **kw)


# ---------------------------------------------------------------- raw tables
orders = read(
    "olist_orders_dataset.csv",
    parse_dates=[
        "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date",
    ],
)
customers = read("olist_customers_dataset.csv", dtype={"customer_zip_code_prefix": str})
items = read("olist_order_items_dataset.csv")
payments = read("olist_order_payments_dataset.csv")
reviews = read("olist_order_reviews_dataset.csv", parse_dates=["review_creation_date", "review_answer_timestamp"])
products = read("olist_products_dataset.csv")
sellers = read("olist_sellers_dataset.csv", dtype={"seller_zip_code_prefix": str})
translation = read("product_category_name_translation.csv")
geo = read("olist_geolocation_dataset.csv", dtype={"geolocation_zip_code_prefix": str})

# ---------------------------------------------------------------- geolocation
# 1,000,163 rows for 19,015 zip prefixes -> one averaged point per zip prefix
geo_zip = (
    geo.groupby("geolocation_zip_code_prefix", as_index=False)[["geolocation_lat", "geolocation_lng"]]
    .mean()
    .rename(columns={"geolocation_zip_code_prefix": "zip_prefix", "geolocation_lat": "latitude", "geolocation_lng": "longitude"})
)

# ---------------------------------------------------------------- DimCustomer
# customer_id is generated per ORDER; customer_unique_id identifies the person.
cust_orders = orders[["order_id", "customer_id", "order_purchase_timestamp"]].merge(customers, on="customer_id")
latest = cust_orders.sort_values("order_purchase_timestamp").drop_duplicates("customer_unique_id", keep="last")
first = cust_orders.groupby("customer_unique_id", as_index=False)["order_purchase_timestamp"].min()
dim_customer = (
    latest[["customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"]]
    .merge(first.rename(columns={"order_purchase_timestamp": "first_order_date"}), on="customer_unique_id")
    .merge(geo_zip, left_on="customer_zip_code_prefix", right_on="zip_prefix", how="left")
    .drop(columns="zip_prefix")
)
dim_customer["first_order_date"] = dim_customer["first_order_date"].dt.date
dim_customer["cohort_month"] = pd.to_datetime(dim_customer["first_order_date"]).dt.to_period("M").dt.to_timestamp().dt.date
dim_customer["customer_region"] = dim_customer["customer_state"].map(REGION)
dim_customer["customer_city"] = dim_customer["customer_city"].str.title()

# ---------------------------------------------------------------- DimSeller
dim_seller = sellers.merge(geo_zip, left_on="seller_zip_code_prefix", right_on="zip_prefix", how="left").drop(columns="zip_prefix")
dim_seller["seller_region"] = dim_seller["seller_state"].map(REGION)
dim_seller["seller_city"] = dim_seller["seller_city"].str.title()

# ---------------------------------------------------------------- DimProduct
missing_translations = {
    "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_and_food_preparers",
    "pc_gamer": "pc_gamer",
}
translation = pd.concat(
    [translation, pd.DataFrame(list(missing_translations.items()), columns=translation.columns)],
    ignore_index=True,
)
dim_product = products.merge(translation, on="product_category_name", how="left")
dim_product["category"] = (
    dim_product["product_category_name_english"].fillna("unknown").str.replace("_", " ").str.title()
)
dim_product = dim_product.rename(
    columns={"product_name_lenght": "product_name_length", "product_description_lenght": "product_description_length"}
)[["product_id", "category", "product_photos_qty", "product_weight_g", "product_length_cm",
   "product_height_cm", "product_width_cm"]]

# ---------------------------------------------------------------- order-level enrichments
# Reviews: some orders have several reviews -> keep the latest answered one
review_per_order = (
    reviews.sort_values(["review_answer_timestamp", "review_creation_date"])
    .drop_duplicates("order_id", keep="last")[["order_id", "review_score"]]
)

# Payments: split payments (e.g. card + voucher) -> one row per order
pay = payments.copy()
pay_main = pay.sort_values("payment_value").drop_duplicates("order_id", keep="last")[["order_id", "payment_type"]]
pay_agg = (
    pay.groupby("order_id", as_index=False)
    .agg(payment_total=("payment_value", "sum"), payment_installments=("payment_installments", "max"),
         payment_parts=("payment_sequential", "count"))
    .merge(pay_main.rename(columns={"payment_type": "main_payment_type"}), on="order_id")
)

# ---------------------------------------------------------------- FactOrders (grain: order)
fo = orders.merge(customers[["customer_id", "customer_unique_id"]], on="customer_id")
fo["purchase_date"] = fo["order_purchase_timestamp"].dt.date
fo["delivered_date"] = fo["order_delivered_customer_date"].dt.date
fo["estimated_delivery_date"] = fo["order_estimated_delivery_date"].dt.date
delivered = fo["order_status"].eq("delivered") & fo["order_delivered_customer_date"].notna()
fo["delivery_days"] = (fo["order_delivered_customer_date"] - fo["order_purchase_timestamp"]).dt.total_seconds() / 86400
fo["days_vs_estimate"] = (fo["order_delivered_customer_date"].dt.normalize() - fo["order_estimated_delivery_date"]).dt.days
fo["is_late"] = (fo["days_vs_estimate"] > 0).astype("Int64")
fo.loc[~delivered, ["delivery_days", "days_vs_estimate", "is_late"]] = pd.NA
fo["delivery_days"] = fo["delivery_days"].round(1)
fo["is_delivered"] = delivered.astype(int)
fo = fo.merge(review_per_order, on="order_id", how="left").merge(pay_agg, on="order_id", how="left")

# order sequence per person (1 = first purchase) for retention analysis
fo = fo.sort_values(["customer_unique_id", "order_purchase_timestamp"])
fo["customer_order_number"] = fo.groupby("customer_unique_id").cumcount() + 1

fact_orders = fo[[
    "order_id", "customer_unique_id", "order_status", "purchase_date", "delivered_date", "estimated_delivery_date",
    "is_delivered", "delivery_days", "days_vs_estimate", "is_late", "review_score",
    "payment_total", "payment_installments", "payment_parts", "main_payment_type", "customer_order_number",
]].sort_values("purchase_date")

# ---------------------------------------------------------------- FactOrderItems (grain: order line)
foi = items.merge(fo[["order_id", "customer_unique_id", "order_status", "purchase_date"]], on="order_id")
foi = foi.rename(columns={"price": "item_price", "freight_value": "freight"})[[
    "order_id", "order_item_id", "product_id", "seller_id", "customer_unique_id",
    "purchase_date", "order_status", "item_price", "freight",
]]

# ---------------------------------------------------------------- write
outputs = {
    "FactOrders.csv": fact_orders,
    "FactOrderItems.csv": foi,
    "DimCustomer.csv": dim_customer,
    "DimSeller.csv": dim_seller,
    "DimProduct.csv": dim_product,
}
for name, df in outputs.items():
    df.to_csv(OUT / name, index=False)
    print(f"{name:22s} {len(df):>8,} rows  {df.shape[1]} cols")
