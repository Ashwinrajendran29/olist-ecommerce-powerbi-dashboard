# Olist E-commerce Analytics (Power BI)

End-to-end analytics on **~100,000 real orders** from Olist, a Brazilian online marketplace (2016–2018): Python data preparation, a **two-fact-table star schema**, advanced DAX (time intelligence, cohort retention, rankings) and row-level security by region.

![Sales overview](screenshots/01_sales_overview.png)

## Business questions

1. How are revenue and orders trending, and which categories drive them?
2. **Do late deliveries hurt customer satisfaction?**
3. How many customers come back, and how quickly? (cohort retention)
4. Which sellers and regions perform best and worst?

## Key findings

| | |
|---|---|
| **Late deliveries** | 6.8% of delivered orders arrived after the estimated date |
| **Impact on reviews** | Late orders average **2.3★** vs **4.3★** on time; **62%** of late orders get a 1–2★ review vs 9% on time |
| **Repeat customers** | Only **3.1%** of 96,096 customers ever placed a second order |
| **Top categories by revenue** | Health & Beauty, Watches & Gifts, Bed Bath & Table |
| **Seasonality** | Revenue peaked in **November 2017** (R$1.01M, Black Friday) |
| **Regional concentration** | The Southeast earns **65%** of revenue |
| **Delivery gaps by state** | São Paulo: 4.5% late, 8.8 days on average · Maranhão: **17.4%** late · Ceará: 13.7% · Rio de Janeiro: 12.1% |

**Recommendation:** delivery delays outside the Southeast are the clearest lever for satisfaction. Late orders are 7x more likely to get a 1–2★ review, and the worst states are 3–4x more likely than São Paulo to be late. Better carrier performance or more realistic delivery estimates in the Northeast and in Rio would protect review scores.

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

## Data model

Star schema with **two fact tables at different grains** that share dimensions:

| Table | Grain | Rows |
|---|---|---|
| **FactOrders** | One row per order: status, delivery days, late flag, review score, payment | 99,441 |
| **FactOrderItems** | One row per order line: product, seller, price, freight | 112,650 |
| **DimCustomer** | One row per person: location, region, first order date, cohort month | 96,096 |
| **DimSeller** | One row per seller: location, region | 3,095 |
| **DimProduct** | One row per product: category, size, weight | 32,951 |
| **DimDate** | Calendar table built in DAX (`CALENDAR` + `ADDCOLUMNS`), marked as the date table, with a complete-month flag | 791 |

![Model](screenshots/02_model.png)

- The two fact tables are **not** related to each other. Both filter through shared dimensions (customer, date). A direct `order_id` link would create two filter paths to `DimCustomer` and make one relationship inactive.
- All relationships are many-to-one and single-direction. Foreign keys are hidden from report view.

## DAX measures

Full list with expected values: [`dax/measures.md`](dax/measures.md)

Revenue, Orders, Customers, Avg Order Value, Late Delivery %, Avg Review Score, Low Review %, Avg Delivery Days, Revenue MoM % (`DATEADD`), Repeat Customer % (filtered `CALCULATE`), Seller Rank (`RANKX`), Seller Review Score (`TREATAS` across two fact tables), and a cohort retention matrix.

## Report pages

| Page | Contents |
|---|---|
| **Sales overview** | KPIs, monthly revenue trend, top categories, revenue by region |
| **Delivery & reviews** | Late %, review score on time vs late, late rate by state |
| **Customers & sellers** | Repeat rate, cohort retention matrix, top 10 sellers by revenue with rank and rating |

![Delivery and reviews](screenshots/03_delivery_reviews.png)

![Customers and sellers](screenshots/04_customers_sellers.png)

## Row-level security

**Dynamic** row-level security: a `UserRegion` mapping table links each user's email to a region, and one role filters `DimCustomer` with `LOOKUPVALUE(..., USERPRINCIPALNAME())`. One role serves every user, and adding a manager only means adding a row to the table.

![RLS](screenshots/05_rls_southeast.png)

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
