# Olist E-commerce Analytics (Power BI)

End-to-end analytics on **~100,000 real orders** from Olist, a Brazilian online marketplace (2016–2018): Python data preparation, a **two-fact-table star schema**, advanced DAX (time intelligence, cohort retention, rankings) and row-level security by region.

> 🚧 **In progress.** The data preparation is done; the Power BI model and report are being built.

## Business questions

1. How are revenue and orders trending, and which categories drive them?
2. **Do late deliveries hurt customer satisfaction?**
3. How many customers come back, and how quickly? (cohort retention)
4. Which sellers and regions perform best and worst?

## Early findings (from data profiling)

| | |
|---|---|
| **Late deliveries** | 6.8% of delivered orders arrived after the estimated date |
| **Impact on reviews** | Late orders average **2.3★** vs **4.3★** on time; **62%** of late orders get a 1–2★ review vs 9% on time |
| **Repeat customers** | Only **3.1%** of 96,096 customers ever placed a second order |
| **Top categories by revenue** | Health & Beauty, Watches & Gifts, Bed Bath & Table |

## Data

Source: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle, CC BY-NC-SA 4.0). 9 CSV files: orders, order items, payments, reviews, customers, sellers, products, geolocation and category translations.

The raw files are not stored in this repo (the geolocation file alone is 61 MB). Download them from Kaggle into `data/raw/`, then run:

```bash
python prep/prepare_data.py
```

### Data-quality issues handled in preparation

| Issue | Handling |
|---|---|
| `customer_id` is created **per order**, not per person (99,441 IDs for 96,096 people) | Customers keyed on `customer_unique_id`. Using `customer_id` would show 0% repeat purchases. |
| 551 orders have more than one review, and 814 review IDs are duplicated | Kept the latest answered review per order |
| 4,446 orders were paid in several parts (e.g. card + voucher) | Summed per order; the largest part sets the main payment type |
| Geolocation: 1,000,163 rows for 19,015 zip prefixes | Averaged to one point per zip prefix |
| 610 products have no category; 2 categories have no English translation | Labelled `Unknown`; added the 2 missing translations |
| Sept–Dec 2016 and Sept–Oct 2018 have very few orders | Flagged as incomplete months for trend analysis |

Details: [`docs/data-notes.md`](docs/data-notes.md)

## Data model (planned)

Star schema with **two fact tables at different grains** that share dimensions:

| Table | Grain | Rows |
|---|---|---|
| **FactOrders** | One row per order: status, delivery days, late flag, review score, payment | 99,441 |
| **FactOrderItems** | One row per order line: product, seller, price, freight | 112,650 |
| **DimCustomer** | One row per person: location, region, first order date, cohort month | 96,096 |
| **DimSeller** | One row per seller: location, region | 3,095 |
| **DimProduct** | One row per product: category, size, weight | 32,951 |
| **DimDate** | Calendar table built in DAX | — |

## Repository structure

```
├── prep/          Python data preparation (prepare_data.py)
├── data/clean/    Model-ready tables (output of prep)
├── docs/          Data notes
├── dax/           DAX measures
└── screenshots/   Report screenshots
```

## Tools

Python (pandas) · Power BI Desktop · Power Query · DAX
