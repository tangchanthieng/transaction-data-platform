
# SQL Scripts - Transaction Data Platform

## Overview

This directory contains SQL scripts for creating,
maintaining, and transforming the PostgreSQL data warehouse.

- Database: `transaction_warehouse`
- PostgreSQL version: 16
- Warehouse user: `transaction_user`

## Directory Structure

| Directory | Responsibility |
|---|---|
| database | Database creation |
| schemas | Schema creation |
| bronze | Raw source data |
| silver | Cleaned and standardised data |
| gold | Dimensional modelling and analytics |
| control | Batch tracking and ETL monitoring |

## Execution Order

1. Create the warehouse database.
2. Create the four schemas.
3. Create Bronze tables.
4. Create Control tables.
5. Create Silver tables and transformations.
6. Create Gold dimensions and fact tables.
7. Create analytics views.

## Schema Responsibilities

- **Bronze:** Stores data ingested from source files.
- **Silver:** Stores validated and standardised data.
- **Gold:** Stores analytics-ready dimensional models.
- **Control:** Tracks batch ingestion and ETL execution.

## Naming Conventions

- Tables and columns: `snake_case`
- Views: `vw_` prefix
- SQL scripts: numbered execution order
- Primary keys: descriptive key names
- Foreign keys: descriptive column names

## Security

Database credentials must be stored securely outside SQL scripts.
Never commit passwords or other secrets to Git.