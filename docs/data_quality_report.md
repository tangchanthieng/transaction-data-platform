
# Transaction Dataset – Data Dictionary

## 1. Dataset Overview

| Attribute | Description |
|---|---|
| Dataset | Transactions |
| Source file | transactions.csv |
| Records | 1,000,000 |
| Columns | 18 |
| Format | CSV |
| Unique business key | order_id |

## 2. Column Definitions

| Column | Proposed SQL Type | Description |
|---|---|---|
| created_at | TIMESTAMP | Transaction creation timestamp |
| order_id | BIGINT | Unique transaction identifier |
| processed_at | TIMESTAMP | Transaction processing timestamp |
| order_type | VARCHAR(30) | First-time or recurring transaction |
| user_id | BIGINT | Customer identifier |
| ip_country | CHAR(3) | Country associated with transaction IP |
| currency | CHAR(3) | Original transaction currency |
| amount | NUMERIC(18,2) | Transaction amount |
| payment_method | VARCHAR(50) | Payment method |
| order_payment_type | VARCHAR(50) | Recurring payment classification |
| bin_country | CHAR(3) | Country associated with card BIN |
| bank_id | BIGINT | Bank identifier |
| psp_id | VARCHAR(50) | Payment service provider identifier |
| has_refund | BOOLEAN | Indicates whether a refund exists |
| refunded_amount | NUMERIC(18,2) | Refunded amount |
| is_secured | BOOLEAN | Security indicator |
| status | VARCHAR(20) | Transaction outcome |
| error_code | VARCHAR(20) | Payment failure error identifier |

## 3. Confirmed Categorical Values

### order_type
- first
- recurring

### order_payment_type
- 1-click
- rebill
- recurring
- retry
- NULL for first-time transactions

### payment_method
- card
- googlepay
- applepay

### status
- success
- fail

### currency
- CAD
- EUR
- GBP
- MXN
- PLN
- UAH
- USD

### psp_id
- psp_alpha
- psp_beta
- psp_gamma

## 4. Confirmed Business Rules

1. order_id is unique across all 1 million records.
2. order_id cannot be NULL.
3. First-time transactions have NULL order_payment_type.
4. Recurring transactions have populated order_payment_type.
5. Successful transactions have NULL error_code.
6. Failed transactions have populated error_code.
7. Transaction amount cannot be negative in the profiled data.
8. Refunded amount cannot be negative in the profiled data.
9. processed_at is not earlier than created_at.
10. Refund indicators are consistent with refunded amounts.

## 5. Data Modelling Notes

- Preserve original currency.
- Do not aggregate different currencies without FX conversion.
- Treat error_code as a string identifier.
- Preserve meaningful NULL values.
- Use order_id as the natural business key.
- Revalidate business rules during ETL.
