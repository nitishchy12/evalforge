WITH changes AS (
  SELECT depot, units FROM receipts
  UNION ALL
  SELECT depot, -units FROM dispatches
)
SELECT d.id AS depot, COALESCE(SUM(changes.units), 0) AS balance
FROM depots AS d LEFT JOIN changes ON d.id = changes.depot
GROUP BY d.id ORDER BY d.id;
