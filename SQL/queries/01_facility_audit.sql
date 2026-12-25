USE medscope_ncr;

-- 1. Total facilities and breakdown by standardized type
SELECT
    facility_type,
    COUNT(*) AS facility_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM fact_facilities), 2) AS pct_share
FROM fact_facilities
GROUP BY facility_type
ORDER BY facility_count DESC;

-- 2. Data completeness audit (NULL / blank rates across key fields)
SELECT
    COUNT(*) AS total_rows,
    SUM(CASE WHEN name_clean IS NULL OR TRIM(name_clean) = '' THEN 1 ELSE 0 END) AS missing_name,
    SUM(CASE WHEN operator_type IS NULL OR TRIM(operator_type) = '' THEN 1 ELSE 0 END) AS missing_operator,
    SUM(CASE WHEN emergency IS NULL OR TRIM(emergency) = '' THEN 1 ELSE 0 END) AS missing_emergency,
    SUM(CASE WHEN beds IS NULL THEN 1 ELSE 0 END) AS missing_beds,
    ROUND(SUM(CASE WHEN beds IS NOT NULL THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS beds_coverage_pct
FROM fact_facilities;

-- 3. Operator type distribution (where populated)
SELECT
    COALESCE(NULLIF(TRIM(operator_type), ''), 'Unspecified') AS operator_category,
    COUNT(*) AS facility_count
FROM fact_facilities
GROUP BY operator_category
ORDER BY facility_count DESC;

-- 4. Spatial bounding-box check (confirm all points fall inside Core Delhi NCR)
SELECT
    MIN(latitude)  AS min_lat,
    MAX(latitude)  AS max_lat,
    MIN(longitude) AS min_lon,
    MAX(longitude) AS max_lon
FROM fact_facilities;