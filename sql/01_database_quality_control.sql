-- Database quality control
-- Verify table counts, coverage and referential integrity.

WITH rainfall_coverage AS (
    SELECT
        georef_department_id,
        COUNT(*) AS observed_days,
        MIN(date) AS first_date,
        MAX(date) AS last_date
    FROM daily_rainfall
    GROUP BY georef_department_id
)

SELECT 'Agricultural records' AS quality_check,
       COUNT(*) AS result
FROM agricultural_data

UNION ALL

SELECT 'Daily rainfall records', COUNT(*)
FROM daily_rainfall

UNION ALL

SELECT 'Municipalities', COUNT(*)
FROM municipalities

UNION ALL

SELECT 'ORA regions', COUNT(*)
FROM ora_regions

UNION ALL

SELECT 'Historical calendars', COUNT(*)
FROM historical_calendars

UNION ALL

SELECT 'Study calendars', COUNT(*)
FROM study_calendars

UNION ALL

SELECT 'Agricultural municipalities',
       COUNT(DISTINCT georef_department_id)
FROM agricultural_data

UNION ALL

SELECT 'Rainfall municipalities', COUNT(*)
FROM rainfall_coverage

UNION ALL

SELECT 'First agricultural year', MIN(anio)
FROM agricultural_data

UNION ALL

SELECT 'Last agricultural year', MAX(anio)
FROM agricultural_data

UNION ALL

SELECT 'First rainfall date', MIN(first_date)
FROM rainfall_coverage

UNION ALL

SELECT 'Last rainfall date', MAX(last_date)
FROM rainfall_coverage

UNION ALL

SELECT 'Municipalities with rainfall coverage gaps',
       COUNT(*)
FROM rainfall_coverage
WHERE observed_days <>
      JULIANDAY(last_date) - JULIANDAY(first_date) + 1

UNION ALL

SELECT 'Agricultural municipalities without rainfall',
       COUNT(DISTINCT a.georef_department_id)
FROM agricultural_data AS a
LEFT JOIN rainfall_coverage AS r
    ON a.georef_department_id = r.georef_department_id
WHERE r.georef_department_id IS NULL

UNION ALL

SELECT 'Municipalities without ORA assignment', COUNT(*)
FROM municipalities
WHERE ora_zone IS NULL

UNION ALL

SELECT 'Foreign key violations', COUNT(*)
FROM pragma_foreign_key_check;