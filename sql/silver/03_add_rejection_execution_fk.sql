
-- Link rejected transaction records to ETL execution history.

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.table_constraints
        WHERE constraint_schema = 'silver'
          AND table_name = 'transactions_rejected'
          AND constraint_name = 'fk_rejected_etl_execution'
    ) THEN
        ALTER TABLE silver.transactions_rejected
        ADD CONSTRAINT fk_rejected_etl_execution
        FOREIGN KEY (transformation_run_id)
        REFERENCES control.etl_execution_log(execution_id);
    END IF;
END $$;