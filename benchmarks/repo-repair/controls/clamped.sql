SELECT d.id AS depot, MAX(0,
       COALESCE((SELECT SUM(units) FROM receipts WHERE depot = d.id), 0) -
       COALESCE((SELECT SUM(units) FROM dispatches WHERE depot = d.id), 0)) AS balance
FROM depots AS d ORDER BY d.id;
