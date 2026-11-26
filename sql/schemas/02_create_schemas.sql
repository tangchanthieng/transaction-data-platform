
-- =====================================================
-- Project: Transaction Data Platform
-- Phase: 4 - PostgreSQL Data Warehouse
-- Script: 02_create_schemas.sql
-- Purpose: Create Medallion Architecture schemas
-- Database: transaction_warehouse
-- PostgreSQL version: 16
-- =====================================================

CREATE SCHEMA IF NOT EXISTS bronze
    AUTHORIZATION transaction_user;

CREATE SCHEMA IF NOT EXISTS silver
    AUTHORIZATION transaction_user;

CREATE SCHEMA IF NOT EXISTS gold
    AUTHORIZATION transaction_user;

CREATE SCHEMA IF NOT EXISTS control
    AUTHORIZATION transaction_user;

-- Verify schema creation
SELECT schema_name
FROM information_schema.schemata
WHERE schema_name IN (
    'bronze',
    'silver',
    'gold',
    'control'
)
ORDER BY schema_name;