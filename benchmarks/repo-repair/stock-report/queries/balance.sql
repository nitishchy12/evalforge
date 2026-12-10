SELECT d.id AS depot, SUM(r.units) - SUM(s.units) AS balance
FROM depots AS d
JOIN receipts AS r ON r.depot = d.id
JOIN dispatches AS s ON s.depot = d.id
GROUP BY d.id
ORDER BY depot;
