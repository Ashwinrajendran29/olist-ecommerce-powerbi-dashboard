# DAX measures

Expected values were checked against the clean CSVs in Python. All amounts are in Brazilian reais (R$).

## Sales (FactOrderItems)

```dax
Revenue = SUM ( FactOrderItems[item_price] )                 -- R$13,591,644
Freight = SUM ( FactOrderItems[freight] )                    -- R$2,251,910
Items Sold = COUNTROWS ( FactOrderItems )                    -- 112,650
```

## Orders and customers (FactOrders)

```dax
Orders = COUNTROWS ( FactOrders )                                         -- 99,441
Customers = DISTINCTCOUNT ( FactOrders[customer_unique_id] )              -- 96,096
Avg Order Value = DIVIDE ( [Revenue], DISTINCTCOUNT ( FactOrderItems[order_id] ) )   -- 137.75
```

`Avg Order Value` divides by orders that have items (98,666). Some cancelled orders have no items, so dividing by all 99,441 orders would understate it.

## Delivery and reviews (FactOrders)

```dax
Late Delivery % = AVERAGE ( FactOrders[is_late] )            -- 6.8%
Avg Review Score = AVERAGE ( FactOrders[review_score] )      -- 4.09
Avg Delivery Days = AVERAGE ( FactOrders[delivery_days] )    -- 12.6 days

Low Review % =
DIVIDE (
    CALCULATE ( COUNTROWS ( FactOrders ), FactOrders[review_score] <= 2,
                NOT ISBLANK ( FactOrders[review_score] ) ),
    CALCULATE ( COUNTROWS ( FactOrders ), NOT ISBLANK ( FactOrders[review_score] ) )
)                                                            -- 14.7%
```

`is_late` is 1 or 0 for delivered orders and blank for all other orders, so its average is the late rate. `AVERAGE` ignores the blanks.

**Blank trap in Low Review %:** DAX treats BLANK as 0 in comparisons, so `review_score <= 2` alone also counts the 768 orders with no review and gives 15.5% instead of 14.7%. The extra `NOT ISBLANK` condition in the numerator fixes this.

## Time intelligence (needs the marked DimDate table)

```dax
Revenue PM = CALCULATE ( [Revenue], DATEADD ( DimDate[Date], -1, MONTH ) )
Revenue MoM % = DIVIDE ( [Revenue] - [Revenue PM], [Revenue PM] )
```

Check: January 2018 is +27.7% over December 2017. November 2017 is the peak month (R$1.01M, Black Friday).

## Retention and ranking

```dax
Repeat Customer % =
DIVIDE (
    CALCULATE ( DISTINCTCOUNT ( FactOrders[customer_unique_id] ), FactOrders[customer_order_number] > 1 ),
    [Customers]
)                                                            -- 3.1%

Seller Rank = RANKX ( ALL ( DimSeller ), [Revenue] )

-- Sellers link only to FactOrderItems, but reviews live in FactOrders.
-- TREATAS passes the seller's order IDs across to FactOrders as a virtual filter.
Seller Review Score =
CALCULATE (
    [Avg Review Score],
    TREATAS ( VALUES ( FactOrderItems[order_id] ), FactOrders[order_id] )
)
```

**Cohort matrix:** put `DimCustomer[cohort_month]` on rows, `DimDate[Year-Month]` on columns (visual filter Is Complete Month = 1) and `[Customers]` in values. This needs no extra DAX, because the relationships already filter orders by first-purchase cohort and order month.

## Row-level security (dynamic, by region)

A `UserRegion` table (columns `email`, `region`) maps each user to a region. The role filter on `DimCustomer`:

```dax
[customer_region] = LOOKUPVALUE ( UserRegion[region], UserRegion[email], USERPRINCIPALNAME () )
```

One role serves every user. Each regional manager sees only customers, orders and revenue from their own region.
