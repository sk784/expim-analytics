INSERT INTO products VALUES(1,'Товар А'),(2,'Товар Б');
INSERT INTO marketplaces VALUES(1,'Ozon'),(2,'Wildberries');
INSERT INTO marketplace_products VALUES(1,1,'oz-a'),(1,2,'wb-a'),(2,1,'oz-b'),(2,2,'wb-b');
INSERT INTO receipts VALUES(1,1,'2026-12-01',1,80000),(2,1,'2026-12-03',3,100000),(3,2,'2026-12-04',5,60000);
INSERT INTO sales VALUES(1,1,1,'2026-12-05',2,150000),(2,1,2,'2026-12-06',1,150000),(3,2,1,'2026-12-07',2,120000);
INSERT INTO financial_operations(sale_id,kind,amount) VALUES(1,'commission',30000),(1,'logistics',10000),(1,'advertising',15000),(2,'commission',15000),(2,'logistics',5000),(2,'advertising',10000),(3,'commission',24000),(3,'logistics',12000),(3,'advertising',8000);
INSERT INTO metadata VALUES('seeded');
