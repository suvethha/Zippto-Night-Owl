
-- ZIPTO NIGHT OWL PROJECT
-- DATABASE: zippto_analysis

-- 1. CHECK DATABASE CONNECTION
SELECT current_database();


-- 2. VERIFY ALL IMPORTED TABLES
SELECT
    table_name
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_type = 'BASE TABLE'
ORDER BY table_name;


-- 3. CHECK ORDERS
SELECT COUNT(*) AS total_orders
FROM clean_orders;


-- 4. CHECK CUSTOMERS
SELECT COUNT(*) AS total_customers
FROM clean_customers;


-- 5. CHECK STORES
SELECT COUNT(*) AS total_stores
FROM clean_stores;


-- 6. CHECK RIDERS
SELECT COUNT(*) AS total_riders
FROM clean_riders;


-- 7. CHECK EXPERIMENT ASSIGNMENTS
SELECT COUNT(*) AS total_assignments
FROM clean_experiment_assignment;


-- 8. CHECK RIDER COST
SELECT COUNT(*) AS total_cost_records
FROM clean_cost_rider_by_hour;


-- 9. CHECK REFUNDS
SELECT COUNT(*) AS total_refunds
FROM clean_refunds;


-- 10. VIEW SAMPLE ORDERS
SELECT *
FROM clean_orders
LIMIT 10;
