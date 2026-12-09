# Data notes

## Raw tables

| File | Rows | Notes |
|---|---|---|
| olist_orders_dataset | 99,441 | One row per order; `customer_id` is per order |
| olist_order_items_dataset | 112,650 | One row per item in an order |
| olist_order_payments_dataset | 103,886 | Several rows per order when payment is split |
| olist_order_reviews_dataset | 99,224 | Some orders have several reviews |
| olist_customers_dataset | 99,441 | Maps per-order `customer_id` to the person's `customer_unique_id` |
| olist_sellers_dataset | 3,095 | |
| olist_products_dataset | 32,951 | 610 without a category |
| olist_geolocation_dataset | 1,000,163 | Many rows per zip prefix |
| product_category_name_translation | 71 | Portuguese → English; 2 categories missing |

## Orders by status

| Status | Orders |
|---|---|
| delivered | 96,478 |
| shipped | 1,107 |
| canceled | 625 |
| unavailable | 609 |
| invoiced | 314 |
| processing | 301 |
| created / approved | 7 |

Delivery and review analysis uses **delivered** orders only.

## Orders by month

The first and last months are nearly empty: 2016-09 (4 orders), 2016-12 (1), 2018-09 (16), 2018-10 (4). October 2016 has 324 orders and November 2016 has none. Trend charts use **January 2017 – August 2018**.

## Customers

`customer_id` is generated for every order, so it can't identify returning customers. `customer_unique_id` identifies the person: 96,096 people placed 99,441 orders, and 2,997 of them (3.1%) placed more than one.

## Reviews

- 814 duplicated `review_id` values and 551 orders with more than one review.
- 768 orders have no review.
- Rule: keep the latest answered review per order.

## Payments

- 4,446 orders have more than one payment row (e.g. credit card + voucher).
- Total payments (R$16.01M) are higher than items + freight (R$15.84M), most likely because installment plans add interest. All amounts are in Brazilian reais (R$). Revenue measures use **item price**; payment measures use **payment_total**.

## Late deliveries vs reviews (delivered orders)

| | Orders | Avg review | 1–2★ share |
|---|---|---|---|
| On time | 89,443 | 4.29 | 9.3% |
| Late | 6,381 | 2.27 | 62.4% |

A delivery counts as late when the delivered date is after the estimated delivery date.

## Geolocation

Coordinates are averaged per zip prefix. 268 customers have zip prefixes with no coordinates; they can still be mapped by state.

## Regions

Brazilian states are grouped into the five official macro-regions (North, Northeast, Central-West, Southeast, South). These regions are used for regional analysis and row-level security. The Southeast (São Paulo, Rio, Minas Gerais, Espírito Santo) has 69% of customers.
