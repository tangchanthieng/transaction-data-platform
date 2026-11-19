### Data Dictionary

| Column | Proposed type | Description |
| --- | --- | --- |
| created_at | TIMESTAMP | Date and time the order was created |
| order_id | BIGINT | Unique order identifier |
| processed_at | TIMESTAMP | Date and time the order was processed |
| order_type | VARCHAR | First-time or recurring order |
| user_id | BIGINT | Customer identifier |
| ip_country | CHAR(3) | Country associated with transaction IP |
| currency | CHAR(3) | Transaction currency |
| amount | NUMERIC(18,2) | Transaction amount |
| payment_method | VARCHAR | Payment method |
| order_payment_type | VARCHAR | Payment classification |
| bin_country | CHAR(3) | Country associated with card BIN |
| bank_id | BIGINT | Bank identifier |
| psp_id | VARCHAR | Payment service provider |
| has_refund | BOOLEAN | Whether a refund is recorded |
| refunded_amount | NUMERIC(18,2) | Amount refunded |
| is_secured | BOOLEAN | Security indicator | 
| status | VARCHAR | Transaction outcome |
| error_code | VARCHAR | Payment error code |