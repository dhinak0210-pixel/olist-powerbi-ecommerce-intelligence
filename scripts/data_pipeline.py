"""
Olist E-Commerce Intelligence Platform — Reproducible ETL Pipeline
===================================================================
Transforms the 8 raw Olist Kaggle CSVs into a clean, star-schema analytical
layer inside `data/processed/` without modifying `data/raw/`.

Key design guarantees:
- Preserves `customer_unique_id` for true customer-level analytics (96,096 unique buyers).
- Excludes `canceled` and `unavailable` orders from recognized sales via `is_recognized_sale`.
- Separates order-item, order-header, payment, and review grains to prevent join multiplication.
- Translates all Portuguese categories (including missing dictionary entries & nulls).
- Anchors 180-day churn proxy to the dataset's max valid purchase date (never system today).
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("olist_etl")

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

EXCLUDED_ORDER_STATUSES = {"canceled", "unavailable"}
CHURN_THRESHOLD_DAYS = 180
AT_RISK_THRESHOLD_DAYS = 90

# Complete lookup for all 27 Brazilian Federative Units (IBGE state centroids & macro-regions)
BRAZIL_STATE_META: Dict[str, Tuple[str, str, float, float]] = {
    "AC": ("Acre", "North", -9.0238, -70.8120),
    "AL": ("Alagoas", "Northeast", -9.5713, -36.7820),
    "AM": ("Amazonas", "North", -3.4168, -65.8561),
    "AP": ("Amapa", "North", 1.4102, -51.7700),
    "BA": ("Bahia", "Northeast", -12.5797, -41.7007),
    "CE": ("Ceara", "Northeast", -5.4984, -39.3206),
    "DF": ("Distrito Federal", "Center-West", -15.7998, -47.8645),
    "ES": ("Espirito Santo", "Southeast", -19.1834, -40.3089),
    "GO": ("Goias", "Center-West", -15.8270, -49.8362),
    "MA": ("Maranhao", "Northeast", -4.9609, -45.2744),
    "MG": ("Minas Gerais", "Southeast", -18.5122, -44.5550),
    "MS": ("Mato Grosso do Sul", "Center-West", -20.7722, -54.7852),
    "MT": ("Mato Grosso", "Center-West", -12.6819, -56.9211),
    "PA": ("Para", "North", -3.4168, -52.2100),
    "PB": ("Paraiba", "Northeast", -7.2400, -36.7820),
    "PE": ("Pernambuco", "Northeast", -8.8137, -36.9541),
    "PI": ("Piaui", "Northeast", -7.7183, -42.7289),
    "PR": ("Parana", "South", -25.2521, -52.0215),
    "RJ": ("Rio de Janeiro", "Southeast", -22.9068, -43.1729),
    "RN": ("Rio Grande do Norte", "Northeast", -5.4026, -36.9541),
    "RO": ("Rondonia", "North", -10.8300, -63.3400),
    "RR": ("Roraima", "North", 2.7376, -62.0751),
    "RS": ("Rio Grande do Sul", "South", -30.0346, -51.2177),
    "SC": ("Santa Catarina", "South", -27.2423, -50.2189),
    "SE": ("Sergipe", "Northeast", -10.5741, -37.3857),
    "SP": ("Sao Paulo", "Southeast", -23.5505, -46.6333),
    "TO": ("Tocantins", "North", -10.1753, -48.2982),
}

EXTRA_CATEGORY_TRANSLATIONS: Dict[str, str] = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "kitchen_appliances_and_food_preparers",
}


def _clean_city(series: pd.Series) -> pd.Series:
    return (
        series.fillna("unknown")
        .astype(str)
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.title()
    )


def _clean_zip(series: pd.Series) -> pd.Series:
    return (
        series.fillna(0)
        .astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.strip()
        .str.zfill(5)
    )


def _category_display(slug: str) -> str:
    if not slug or slug == "unknown":
        return "Unknown"
    replacements = {
        "bed_bath_table": "Bed, Bath & Table",
        "health_beauty": "Health & Beauty",
        "sports_leisure": "Sports & Leisure",
        "furniture_decor": "Furniture & Decor",
        "computers_accessories": "Computers & Accessories",
        "housewares": "Housewares",
        "watches_gifts": "Watches & Gifts",
        "telephony": "Telephony",
        "garden_tools": "Garden & Tools",
        "auto": "Automotive",
        "toys": "Toys",
        "cool_stuff": "Cool Stuff",
        "perfumery": "Perfumery",
        "baby": "Baby",
        "electronics": "Electronics",
        "stationery": "Stationery",
        "fashion_bags_accessories": "Fashion Bags & Accessories",
        "pet_shop": "Pet Shop",
        "office_furniture": "Office Furniture",
        "consoles_games": "Consoles & Games",
        "luggage_accessories": "Luggage & Accessories",
        "construction_tools_construction": "Construction & Tools",
        "home_appliances": "Home Appliances",
        "home_appliances_2": "Home Appliances (Large)",
        "small_appliances": "Small Appliances",
        "musical_instruments": "Musical Instruments",
        "pc_gamer": "PC Gaming",
        "kitchen_appliances_and_food_preparers": "Kitchen & Food Preparers",
    }
    if slug in replacements:
        return replacements[slug]
    return re.sub(r"_+", " ", slug).strip().title()


def _category_group(slug: str) -> str:
    s = slug.lower()
    if s == "unknown":
        return "Unknown"
    if any(k in s for k in ["bed_bath", "furniture", "housewares", "home_", "appliances", "kitchen", "garden", "air_conditioning", "la_cuisine"]):
        return "Home, Living & Appliances"
    if any(k in s for k in ["computer", "electronic", "telephony", "console", "pc_gamer", "audio", "tablet", "cine_photo", "signaling", "fixed_telephony"]):
        return "Tech & Electronics"
    if any(k in s for k in ["health", "beauty", "perfum", "fashion", "watches", "luggage", "diapers"]):
        return "Beauty, Fashion & Accessories"
    if any(k in s for k in ["sport", "leisure", "toy", "cool_stuff", "musical", "book", "art", "music", "dvd", "party", "christmas"]):
        return "Sports, Leisure & Media"
    if any(k in s for k in ["auto", "construction", "industry", "agro", "security", "stationery", "office"]):
        return "Auto, Industrial & Office"
    if any(k in s for k in ["food", "drink", "baby", "pet", "flower", "market"]):
        return "Food, Baby & Lifestyle"
    return "Other Categories"


def build_dim_date(start_date: str = "2016-01-01", end_date: str = "2018-12-31") -> pd.DataFrame:
    dates = pd.date_range(start=start_date, end=end_date, freq="D")
    df = pd.DataFrame({"date": dates})
    df["date_key"] = df["date"].dt.strftime("%Y%m%d").astype(int)
    df["year"] = df["date"].dt.year
    df["quarter_num"] = df["date"].dt.quarter
    df["quarter"] = "Q" + df["quarter_num"].astype(str)
    df["year_quarter"] = df["year"].astype(str) + "-Q" + df["quarter_num"].astype(str)
    df["month_num"] = df["date"].dt.month
    df["month_name"] = df["date"].dt.strftime("%B")
    df["month_short"] = df["date"].dt.strftime("%b")
    df["year_month"] = df["date"].dt.strftime("%Y-%m")
    df["year_month_sort"] = df["year"] * 100 + df["month_num"]
    df["week_of_year"] = df["date"].dt.isocalendar().week.astype(int)
    df["day_of_month"] = df["date"].dt.day
    df["day_of_week_num"] = df["date"].dt.day_of_week + 1  # 1=Mon .. 7=Sun
    df["day_of_week_name"] = df["date"].dt.strftime("%a")
    df["is_weekend"] = df["day_of_week_num"].isin([6, 7])
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    cols = [
        "date_key", "date", "year", "quarter_num", "quarter", "year_quarter",
        "month_num", "month_name", "month_short", "year_month", "year_month_sort",
        "week_of_year", "day_of_month", "day_of_week_num", "day_of_week_name", "is_weekend",
    ]
    return df[cols]


def build_dim_geography(customers: pd.DataFrame, sellers: pd.DataFrame) -> pd.DataFrame:
    cust_geo = pd.DataFrame({
        "zip_code_prefix": _clean_zip(customers["customer_zip_code_prefix"]),
        "city": _clean_city(customers["customer_city"]),
        "state_code": customers["customer_state"].astype(str).str.strip().str.upper(),
    })
    sell_geo = pd.DataFrame({
        "zip_code_prefix": _clean_zip(sellers["seller_zip_code_prefix"]),
        "city": _clean_city(sellers["seller_city"]),
        "state_code": sellers["seller_state"].astype(str).str.strip().str.upper(),
    })
    geo = (
        pd.concat([cust_geo, sell_geo], ignore_index=True)
        .drop_duplicates(subset=["zip_code_prefix", "city", "state_code"])
        .sort_values(["state_code", "zip_code_prefix", "city"])
        .reset_index(drop=True)
    )
    geo["geo_key"] = np.arange(1, len(geo) + 1, dtype=int)
    geo["country"] = "Brazil"
    geo["state_name"] = geo["state_code"].map(lambda s: BRAZIL_STATE_META.get(s, (s, "Unknown", np.nan, np.nan))[0])
    geo["macro_region"] = geo["state_code"].map(lambda s: BRAZIL_STATE_META.get(s, (s, "Unknown", np.nan, np.nan))[1])
    geo["state_lat"] = geo["state_code"].map(lambda s: BRAZIL_STATE_META.get(s, (s, "Unknown", np.nan, np.nan))[2])
    geo["state_lon"] = geo["state_code"].map(lambda s: BRAZIL_STATE_META.get(s, (s, "Unknown", np.nan, np.nan))[3])
    return geo[[
        "geo_key", "zip_code_prefix", "city", "state_code", "state_name",
        "macro_region", "country", "state_lat", "state_lon",
    ]]


def build_dim_products(products: pd.DataFrame, translation: pd.DataFrame) -> pd.DataFrame:
    trans_map = dict(zip(translation["product_category_name"], translation["product_category_name_english"]))
    trans_map.update(EXTRA_CATEGORY_TRANSLATIONS)

    df = products.copy()
    df["category_name_pt"] = df["product_category_name"].fillna("unknown").astype(str).str.strip()
    df["category_name_en"] = df["category_name_pt"].map(lambda x: "unknown" if x == "unknown" else trans_map.get(x, x))
    df["category_display_name"] = df["category_name_en"].map(_category_display)
    df["category_group"] = df["category_name_en"].map(_category_group)

    df = df.rename(columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    })
    for col in ["product_name_length", "product_description_length", "product_photos_qty"]:
        df[col] = df[col].fillna(0).astype(int)
    for col in ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["product_volume_cm3"] = (
        df["product_length_cm"] * df["product_height_cm"] * df["product_width_cm"]
    ).round(2)

    return df[[
        "product_id", "category_name_pt", "category_name_en", "category_display_name",
        "category_group", "product_name_length", "product_description_length",
        "product_photos_qty", "product_weight_g", "product_length_cm",
        "product_height_cm", "product_width_cm", "product_volume_cm3",
    ]]


def build_dim_sellers(sellers: pd.DataFrame, dim_geo: pd.DataFrame) -> pd.DataFrame:
    df = sellers.copy()
    df["seller_zip_code_prefix"] = _clean_zip(df["seller_zip_code_prefix"])
    df["seller_city"] = _clean_city(df["seller_city"])
    df["seller_state"] = df["seller_state"].astype(str).str.strip().str.upper()
    df = df.merge(
        dim_geo[["geo_key", "zip_code_prefix", "city", "state_code", "macro_region"]],
        left_on=["seller_zip_code_prefix", "seller_city", "seller_state"],
        right_on=["zip_code_prefix", "city", "state_code"],
        how="left",
    )
    df = df.rename(columns={"geo_key": "seller_geo_key", "macro_region": "seller_region"})
    return df[[
        "seller_id", "seller_geo_key", "seller_zip_code_prefix",
        "seller_city", "seller_state", "seller_region",
    ]]


def _delivery_delay_bucket(row: pd.Series) -> str:
    if not row["is_delivered"] or pd.isna(row["delay_days"]):
        return "Not Delivered"
    d = row["delay_days"]
    if d <= 0:
        return "Early / On Time"
    if d <= 3:
        return "1-3 Days Late"
    if d <= 7:
        return "4-7 Days Late"
    return "8+ Days Late"


def run_pipeline(raw_dir: Path = RAW_DIR, processed_dir: Path = PROCESSED_DIR) -> Dict[str, int]:
    processed_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Loading raw CSVs from %s", raw_dir)

    orders = pd.read_csv(raw_dir / "olist_orders_dataset.csv")
    items = pd.read_csv(raw_dir / "olist_order_items_dataset.csv")
    customers = pd.read_csv(raw_dir / "olist_customers_dataset.csv")
    products = pd.read_csv(raw_dir / "olist_products_dataset.csv")
    sellers = pd.read_csv(raw_dir / "olist_sellers_dataset.csv")
    payments = pd.read_csv(raw_dir / "olist_order_payments_dataset.csv")
    reviews = pd.read_csv(raw_dir / "olist_order_reviews_dataset.csv")
    translation = pd.read_csv(raw_dir / "product_category_name_translation.csv")

    # 1. Dimensions
    dim_date = build_dim_date()
    dim_geo = build_dim_geography(customers, sellers)
    dim_products = build_dim_products(products, translation)
    dim_sellers = build_dim_sellers(sellers, dim_geo)

    # Map customer_id -> customer_unique_id & customer_geo_key
    cust_enriched = customers.copy()
    cust_enriched["zip_code_prefix"] = _clean_zip(cust_enriched["customer_zip_code_prefix"])
    cust_enriched["city"] = _clean_city(cust_enriched["customer_city"])
    cust_enriched["state_code"] = cust_enriched["customer_state"].astype(str).str.strip().str.upper()
    cust_enriched = cust_enriched.merge(
        dim_geo[["geo_key", "zip_code_prefix", "city", "state_code", "macro_region"]],
        on=["zip_code_prefix", "city", "state_code"],
        how="left",
    ).rename(columns={"geo_key": "customer_geo_key", "macro_region": "customer_region"})

    # 2. Fact_Orders
    orders_df = orders.merge(
        cust_enriched[["customer_id", "customer_unique_id", "customer_geo_key", "city", "state_code", "customer_region"]],
        on="customer_id",
        how="left",
    )
    ts_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for c in ts_cols:
        orders_df[c] = pd.to_datetime(orders_df[c], errors="coerce")

    orders_df["is_recognized_sale"] = ~orders_df["order_status"].isin(EXCLUDED_ORDER_STATUSES)
    orders_df["is_delivered"] = orders_df["order_status"] == "delivered"
    orders_df["order_status_group"] = np.where(
        orders_df["is_delivered"],
        "Delivered",
        np.where(orders_df["is_recognized_sale"], "In-Flight / Other Valid", "Canceled / Unavailable"),
    )
    orders_df["order_date"] = orders_df["order_purchase_timestamp"].dt.strftime("%Y-%m-%d")
    orders_df["order_date_key"] = orders_df["order_purchase_timestamp"].dt.strftime("%Y%m%d").astype(int)
    orders_df["order_month_date"] = orders_df["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()

    # Delivery SLA metrics
    orders_df["delivery_days"] = (
        (orders_df["order_delivered_customer_date"] - orders_df["order_purchase_timestamp"]).dt.total_seconds() / 86400.0
    ).round(2)
    orders_df["estimated_days"] = (
        (orders_df["order_estimated_delivery_date"] - orders_df["order_purchase_timestamp"]).dt.total_seconds() / 86400.0
    ).round(2)
    # Calendar-date comparison for on-time SLA (Olist estimated date is midnight of target day)
    delivered_day = orders_df["order_delivered_customer_date"].dt.normalize()
    estimated_day = orders_df["order_estimated_delivery_date"].dt.normalize()
    orders_df["delay_days"] = (delivered_day - estimated_day).dt.days
    orders_df["is_on_time"] = np.where(
        orders_df["is_delivered"] & orders_df["delay_days"].notna(),
        orders_df["delay_days"] <= 0,
        np.nan,
    )
    orders_df["delivery_delay_bucket"] = orders_df.apply(_delivery_delay_bucket, axis=1)

    # Aggregate order items onto Fact_Orders (one-to-many safely rolled up to order grain)
    item_agg = items.groupby("order_id", as_index=False).agg(
        order_product_revenue=("price", "sum"),
        order_freight_value=("freight_value", "sum"),
        item_count=("order_item_id", "count"),
    )
    orders_df = orders_df.merge(item_agg, on="order_id", how="left")
    orders_df["order_product_revenue"] = orders_df["order_product_revenue"].fillna(0.0).round(2)
    orders_df["order_freight_value"] = orders_df["order_freight_value"].fillna(0.0).round(2)
    orders_df["order_total_revenue"] = (
        orders_df["order_product_revenue"] + orders_df["order_freight_value"]
    ).round(2)
    orders_df["item_count"] = orders_df["item_count"].fillna(0).astype(int)

    # Customer order sequence & cohort attribution across valid orders
    valid_mask = orders_df["is_recognized_sale"]
    valid_sorted = orders_df.loc[valid_mask].sort_values(["customer_unique_id", "order_purchase_timestamp", "order_id"]).copy()
    valid_sorted["customer_order_seq"] = valid_sorted.groupby("customer_unique_id").cumcount() + 1
    first_month_map = valid_sorted.groupby("customer_unique_id")["order_month_date"].min()
    valid_sorted["cohort_month_date"] = valid_sorted["customer_unique_id"].map(first_month_map)
    valid_sorted["cohort_age_months"] = (
        (valid_sorted["order_month_date"].dt.year - valid_sorted["cohort_month_date"].dt.year) * 12
        + (valid_sorted["order_month_date"].dt.month - valid_sorted["cohort_month_date"].dt.month)
    )

    orders_df = orders_df.merge(
        valid_sorted[["order_id", "customer_order_seq", "cohort_month_date", "cohort_age_months"]],
        on="order_id",
        how="left",
    )
    orders_df["is_new_customer_order"] = orders_df["customer_order_seq"] == 1
    orders_df["is_returning_customer_order"] = orders_df["customer_order_seq"] > 1

    # 3. Fact_Order_Items
    order_lookup = orders_df[["order_id", "customer_unique_id", "order_date_key", "order_date", "is_recognized_sale", "is_delivered"]]
    fact_items = items.merge(order_lookup, on="order_id", how="left")
    fact_items = fact_items.sort_values(["order_id", "order_item_id"]).reset_index(drop=True)
    fact_items["order_item_sk"] = np.arange(1, len(fact_items) + 1, dtype=int)
    fact_items["price"] = fact_items["price"].round(2)
    fact_items["freight_value"] = fact_items["freight_value"].round(2)
    fact_items["total_item_value"] = (fact_items["price"] + fact_items["freight_value"]).round(2)
    fact_items["shipping_limit_date"] = pd.to_datetime(fact_items["shipping_limit_date"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
    fact_items = fact_items[[
        "order_item_sk", "order_id", "order_item_id", "product_id", "seller_id",
        "customer_unique_id", "order_date_key", "order_date", "shipping_limit_date",
        "price", "freight_value", "total_item_value", "is_recognized_sale", "is_delivered",
    ]]

    # 4. Fact_Payments
    fact_payments = payments.merge(
        orders_df[["order_id", "order_date_key", "is_recognized_sale"]],
        on="order_id",
        how="left",
    ).sort_values(["order_id", "payment_sequential"]).reset_index(drop=True)
    fact_payments["payment_sk"] = np.arange(1, len(fact_payments) + 1, dtype=int)
    fact_payments["payment_value"] = fact_payments["payment_value"].round(2)
    fact_payments["payment_type_display"] = fact_payments["payment_type"].map(
        lambda x: str(x).replace("_", " ").title()
    )
    fact_payments = fact_payments[[
        "payment_sk", "order_id", "order_date_key", "payment_sequential",
        "payment_type", "payment_type_display", "payment_installments",
        "payment_value", "is_recognized_sale",
    ]]

    # 5. Fact_Reviews
    fact_reviews = reviews.drop_duplicates(subset=["order_id", "review_id"]).copy()
    fact_reviews["review_creation_date"] = pd.to_datetime(fact_reviews["review_creation_date"], errors="coerce")
    fact_reviews["review_answer_timestamp"] = pd.to_datetime(fact_reviews["review_answer_timestamp"], errors="coerce")
    fact_reviews = fact_reviews.merge(
        orders_df[["order_id", "order_date_key", "is_recognized_sale"]],
        on="order_id",
        how="left",
    )
    fact_reviews = fact_reviews.sort_values(["order_id", "review_creation_date", "review_id"]).reset_index(drop=True)
    fact_reviews["review_sk"] = np.arange(1, len(fact_reviews) + 1, dtype=int)
    fact_reviews["has_comment"] = fact_reviews["review_comment_message"].notna() & (
        fact_reviews["review_comment_message"].astype(str).str.strip() != ""
    )
    fact_reviews["is_negative_review"] = fact_reviews["review_score"] <= 2
    fact_reviews["is_latest_order_review"] = ~fact_reviews.duplicated(subset=["order_id"], keep="last")
    fact_reviews["review_creation_date"] = fact_reviews["review_creation_date"].dt.strftime("%Y-%m-%d")
    fact_reviews["review_answer_timestamp"] = fact_reviews["review_answer_timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    fact_reviews = fact_reviews[[
        "review_sk", "review_id", "order_id", "order_date_key", "review_score",
        "has_comment", "is_negative_review", "is_latest_order_review",
        "review_creation_date", "review_answer_timestamp", "is_recognized_sale",
    ]]

    # 6. Dim_Customers (96,096 customer_unique_id grain)
    # Reference date = max valid order purchase date (2018-09-03)
    ref_ts = orders_df.loc[orders_df["is_recognized_sale"], "order_purchase_timestamp"].max()
    ref_date = ref_ts.normalize()
    logger.info("Churn reference date (max valid order date): %s", ref_date.strftime("%Y-%m-%d"))

    # Latest geography per customer_unique_id across all their orders
    latest_geo = (
        orders_df.sort_values(["customer_unique_id", "order_purchase_timestamp", "order_id"])
        .groupby("customer_unique_id", as_index=False)
        .last()[["customer_unique_id", "customer_geo_key", "city", "state_code", "customer_region"]]
        .rename(columns={"city": "customer_city", "state_code": "customer_state"})
    )

    valid_cust_agg = (
        orders_df.loc[orders_df["is_recognized_sale"]]
        .groupby("customer_unique_id", as_index=False)
        .agg(
            first_order_ts=("order_purchase_timestamp", "min"),
            last_order_ts=("order_purchase_timestamp", "max"),
            total_valid_orders=("order_id", "nunique"),
            lifetime_product_revenue=("order_product_revenue", "sum"),
            lifetime_freight_revenue=("order_freight_value", "sum"),
            lifetime_total_revenue=("order_total_revenue", "sum"),
        )
    )
    dim_customers = latest_geo.merge(valid_cust_agg, on="customer_unique_id", how="left")
    dim_customers["total_valid_orders"] = dim_customers["total_valid_orders"].fillna(0).astype(int)
    dim_customers["has_only_canceled_orders"] = dim_customers["total_valid_orders"] == 0
    for rev_col in ["lifetime_product_revenue", "lifetime_freight_revenue", "lifetime_total_revenue"]:
        dim_customers[rev_col] = dim_customers[rev_col].fillna(0.0).round(2)

    dim_customers["avg_order_value"] = np.where(
        dim_customers["total_valid_orders"] > 0,
        (dim_customers["lifetime_total_revenue"] / dim_customers["total_valid_orders"]).round(2),
        0.0,
    )
    dim_customers["first_order_date"] = dim_customers["first_order_ts"].dt.strftime("%Y-%m-%d")
    dim_customers["last_order_date"] = dim_customers["last_order_ts"].dt.strftime("%Y-%m-%d")
    dim_customers["first_purchase_month"] = dim_customers["first_order_ts"].dt.strftime("%Y-%m")
    dim_customers["days_since_last_purchase"] = (
        ref_date - dim_customers["last_order_ts"].dt.normalize()
    ).dt.days

    dim_customers["is_repeat_customer"] = dim_customers["total_valid_orders"] >= 2
    dim_customers["frequency_bucket"] = np.select(
        [
            dim_customers["total_valid_orders"] == 0,
            dim_customers["total_valid_orders"] == 1,
            dim_customers["total_valid_orders"] == 2,
            dim_customers["total_valid_orders"] >= 3,
        ],
        ["No Valid Orders", "1 Order", "2 Orders", "3+ Orders"],
        default="1 Order",
    )

    valid_rev_series = dim_customers.loc[dim_customers["total_valid_orders"] > 0, "lifetime_total_revenue"]
    p50_rev = float(valid_rev_series.quantile(0.50))
    p80_rev = float(valid_rev_series.quantile(0.80))
    logger.info("Customer LTV thresholds: p50=%.2f, p80=%.2f", p50_rev, p80_rev)

    dim_customers["value_segment"] = np.select(
        [
            dim_customers["total_valid_orders"] == 0,
            dim_customers["lifetime_total_revenue"] >= p80_rev,
            dim_customers["lifetime_total_revenue"] >= p50_rev,
        ],
        ["No Valid Orders", "High Value (Top 20%)", "Medium Value (50-80%)"],
        default="Low Value (Bottom 50%)",
    )

    dim_customers["churn_risk_tier"] = np.select(
        [
            dim_customers["total_valid_orders"] == 0,
            dim_customers["days_since_last_purchase"] >= CHURN_THRESHOLD_DAYS,
            dim_customers["days_since_last_purchase"] >= AT_RISK_THRESHOLD_DAYS,
        ],
        ["No Valid Orders", "Churned Proxy (180+d)", "At Risk (90-179d)"],
        default="Active (<90d)",
    )
    dim_customers["is_churned_proxy"] = dim_customers["churn_risk_tier"] == "Churned Proxy (180+d)"
    dim_customers["is_high_value_at_risk"] = (
        (dim_customers["value_segment"] == "High Value (Top 20%)")
        & dim_customers["churn_risk_tier"].isin(["Churned Proxy (180+d)", "At Risk (90-179d)"])
    )
    dim_customers["revenue_at_risk"] = np.where(
        dim_customers["is_churned_proxy"],
        dim_customers["lifetime_total_revenue"],
        0.0,
    ).round(2)

    dim_customers = dim_customers[[
        "customer_unique_id", "customer_geo_key", "customer_city", "customer_state", "customer_region",
        "first_order_date", "last_order_date", "first_purchase_month",
        "total_valid_orders", "has_only_canceled_orders",
        "lifetime_product_revenue", "lifetime_freight_revenue", "lifetime_total_revenue", "avg_order_value",
        "days_since_last_purchase", "is_repeat_customer", "frequency_bucket",
        "value_segment", "churn_risk_tier", "is_churned_proxy", "is_high_value_at_risk", "revenue_at_risk",
    ]]

    # 7. Fact_Cohort_Retention
    cohort_orders = orders_df.loc[orders_df["is_recognized_sale"]].copy()
    cohort_grp = (
        cohort_orders.groupby(["cohort_month_date", "cohort_age_months"], as_index=False)
        .agg(
            active_customers=("customer_unique_id", "nunique"),
            cohort_orders=("order_id", "nunique"),
            cohort_revenue=("order_total_revenue", "sum"),
        )
    )
    cohort_sizes = (
        cohort_grp.loc[cohort_grp["cohort_age_months"] == 0, ["cohort_month_date", "active_customers"]]
        .rename(columns={"active_customers": "cohort_size"})
    )
    fact_cohort = cohort_grp.merge(cohort_sizes, on="cohort_month_date", how="left")
    fact_cohort["retention_rate"] = (fact_cohort["active_customers"] / fact_cohort["cohort_size"]).round(6)
    fact_cohort["cohort_revenue"] = fact_cohort["cohort_revenue"].round(2)
    fact_cohort["calendar_month_date"] = fact_cohort.apply(
        lambda r: (pd.Timestamp(r["cohort_month_date"]) + pd.DateOffset(months=int(r["cohort_age_months"]))),
        axis=1,
    )
    # 2018-09 only contains 3 days of valid purchases, so observations in >= 2018-09 are incomplete
    fact_cohort["is_complete_period"] = fact_cohort["calendar_month_date"] < pd.Timestamp("2018-09-01")
    fact_cohort["cohort_month_label"] = pd.to_datetime(fact_cohort["cohort_month_date"]).dt.strftime("%Y-%m")
    fact_cohort["cohort_month_date"] = pd.to_datetime(fact_cohort["cohort_month_date"]).dt.strftime("%Y-%m-%d")
    fact_cohort["calendar_month_date"] = pd.to_datetime(fact_cohort["calendar_month_date"]).dt.strftime("%Y-%m-%d")
    fact_cohort = fact_cohort.sort_values(["cohort_month_date", "cohort_age_months"]).reset_index(drop=True)
    fact_cohort = fact_cohort[[
        "cohort_month_date", "cohort_month_label", "cohort_age_months",
        "calendar_month_date", "cohort_size", "active_customers", "cohort_orders",
        "cohort_revenue", "retention_rate", "is_complete_period",
    ]]

    # Format Fact_Orders final columns & timestamps
    for c in ts_cols:
        orders_df[c] = orders_df[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    orders_df["cohort_month_date"] = pd.to_datetime(orders_df["cohort_month_date"]).dt.strftime("%Y-%m-%d")
    fact_orders = orders_df[[
        "order_id", "customer_id", "customer_unique_id", "customer_geo_key",
        "order_status", "order_status_group", "is_recognized_sale", "is_delivered",
        "order_date_key", "order_date", "order_purchase_timestamp",
        "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date",
        "delivery_days", "estimated_days", "delay_days", "is_on_time", "delivery_delay_bucket",
        "order_product_revenue", "order_freight_value", "order_total_revenue", "item_count",
        "customer_order_seq", "is_new_customer_order", "is_returning_customer_order",
        "cohort_month_date", "cohort_age_months",
    ]]

    outputs: Dict[str, pd.DataFrame] = {
        "Dim_Date": dim_date,
        "Dim_Geography": dim_geo,
        "Dim_Products": dim_products,
        "Dim_Sellers": dim_sellers,
        "Dim_Customers": dim_customers,
        "Fact_Orders": fact_orders,
        "Fact_Order_Items": fact_items,
        "Fact_Payments": fact_payments,
        "Fact_Reviews": fact_reviews,
        "Fact_Cohort_Retention": fact_cohort,
    }

    row_counts: Dict[str, int] = {}
    for name, df in outputs.items():
        out_path = processed_dir / f"{name}.csv"
        df.to_csv(out_path, index=False, encoding="utf-8")
        row_counts[name] = len(df)
        logger.info("Wrote %s (%s rows, %s cols)", out_path.name, f"{len(df):,}", df.shape[1])

    return row_counts


if __name__ == "__main__":
    run_pipeline()
