
# Transaction Dataset – Data Quality Report

## 1. Dataset Overview

- Dataset: Transactions
- Source: data/raw/transactions.csv
- Format: CSV
- Total records: 1,000,000
- Total columns: 18
- Profiling chunk size: 50,000

## 2. Structural Validation

- Expected records: 1,000,000
- Actual records: 1,000,000
- Expected columns: 18
- Actual columns: 18
- Structural validation: Passed

## 3. Data Completeness

| Column | Missing Count | Missing % |
|---|---:|---:|
| error_code | 525,114 | 52.51% |
| order_payment_type | 400,526 | 40.05% |
| Other columns | 0 | 0% |

Missing values in error_code correspond in count
to successful transactions.

Missing values in order_payment_type correspond in
count to first-time transactions.

These relationships require cross-tabulation validation.

## 4. Data Uniqueness

- Unique order_id: 1,000,000
- Duplicate order_id: 0
- Null order_id: 0

## 5. Statistical Summary

### Transaction amount

- Total numeric amount: 115,133,692.57
- Minimum: 0.78
- Maximum: 8,240.00
- Average: 115.13

Note: These figures aggregate multiple currencies
and must not be interpreted as consolidated financial
measures.

### Refund amount

- Total numeric refunded_amount: 2,339,364.02
- Minimum: 0
- Maximum: 6,190.00
- Average: 2.34

Note: Refund values are also across mixed currencies.

## 6. Categorical Analysis

### Transaction status

- Success: 525,114 (52.51%)
- Fail: 474,886 (47.49%)

### Payment method

- Card: 700,600
- Google Pay: 149,830
- Apple Pay: 149,570

### PSP

- psp_alpha: 334,013
- psp_beta: 333,027
- psp_gamma: 332,960

### Transaction type

- Recurring: 599,474
- First-time: 400,526

## 7. Business Rule Validation

- Negative transaction amounts: 0
- Negative refund amounts: 0
- Invalid created_at timestamps: 0
- Invalid processed_at timestamps: 0
- Negative processing durations: 0
- Refund indicator mismatches: 0

## 8. Processing Time

- Average: 35.36 seconds
- Minimum: 2 seconds
- Maximum: 7,199 seconds

Further investigation is required for long processing
durations.

## 9. Conclusion

The dataset passed initial structural, uniqueness,
completeness and business-rule checks.

Two columns contain missing values that may be
structurally meaningful rather than erroneous.

Further cross-tabulation, currency-specific analysis
and processing-time distribution analysis are required
before finalising the data model.