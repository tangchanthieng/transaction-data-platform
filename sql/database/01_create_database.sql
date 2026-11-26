
-- =====================================================
-- Project: Transaction Data Platform
-- Phase: 4 - PostgreSQL Data Warehouse
-- Script: 01_create_database.sql
-- Purpose: Create the transaction warehouse database
-- PostgreSQL version: 16
-- =====================================================

-- Run this script while connected to the postgres
-- maintenance database, not transaction_warehouse.

CREATE DATABASE transaction_warehouse
    WITH
    OWNER = transaction_user
    ENCODING = 'UTF8'
    TEMPLATE = template0;