-- =====================================================================
-- 02_seed.sql - sample data. Run after 01_schema.sql and before 04_triggers.sql
-- (the triggers would reject the historical bookings).
-- The timeline is built around the demonstration on 15 Dec 2026: bookings from Jan to 14 Dec 2026,
-- future flights every day from 15 Dec 2026 to 31 Jan 2027. Subtotals, totals, payment amounts and remaining stock
-- are computed by SQL. Demo logins: admin@travelgo.com / Admin@123, customers / Customer@123.
-- =====================================================================
USE travelgo;

SET SQL_SAFE_UPDATES = 0;

SET @admin_hash    = '$2b$12$wisP.AvF8ybFY8mCmHGJu.K/4tEJcRm9iQrj3MTrdj.E2uYE/.hZe';
SET @customer_hash = '$2b$12$8E46RA.5tFE48PmAuIP.u.IUfnhxGYIQ96m6F9slw7tW9ncm99KEK';

-- Users: 1 administrator and 29 customers. Both password hashes are bcrypt.
INSERT INTO users (user_id, email, password_hash, full_name, phone, role, is_active, created_at) VALUES
  ( 1, 'admin@travelgo.com',  @admin_hash,    'TravelGo Admin',  NULL,           'admin',    TRUE,  '2025-12-01 09:00:00'),
  ( 2, 'andi@example.com',    @customer_hash, 'Andi Wijaya',     '081234567890', 'customer', TRUE,  '2025-12-15 10:00:00'),
  ( 3, 'siti@example.com',    @customer_hash, 'Siti Rahmawati',  '081298765432', 'customer', TRUE,  '2026-01-05 19:20:00'),
  ( 4, 'budi@example.com',    @customer_hash, 'Budi Santoso',    '081311223344', 'customer', TRUE,  '2026-01-20 08:45:00'),
  ( 5, 'agus@example.com',    @customer_hash, 'Agus Pratama',    '081355667788', 'customer', TRUE,  '2026-02-01 12:10:00'),
  ( 6, 'maya@example.com',    @customer_hash, 'Maya Sari',       '085712345678', 'customer', TRUE,  '2026-02-03 21:30:00'),
  ( 7, 'rizky@example.com',   @customer_hash, 'Rizky Hidayat',   '085798761234', 'customer', TRUE,  '2026-02-15 14:00:00'),
  ( 8, 'putri@example.com',   @customer_hash, 'Putri Anggraini', '087812344321', 'customer', TRUE,  '2026-03-01 09:15:00'),
  ( 9, 'hendra@example.com',  @customer_hash, 'Hendra Gunawan',  '081122334455', 'customer', TRUE,  '2026-01-02 11:00:00'),
  (10, 'lina@example.com',    @customer_hash, 'Lina Kusuma',     '081566778899', 'customer', TRUE,  '2026-01-18 16:40:00'),
  (11, 'fajar@example.com',   @customer_hash, 'Fajar Nugroho',   '082112121212', 'customer', TRUE,  '2026-04-10 10:05:00'),
  (12, 'indah@example.com',   @customer_hash, 'Indah Permata',   '082234343434', 'customer', TRUE,  '2026-05-01 20:00:00'),
  (13, 'yusuf@example.com',   @customer_hash, 'Yusuf Halim',     '082356565656', 'customer', TRUE,  '2026-04-20 13:30:00'),
  (14, 'kevin@example.com',   @customer_hash, 'Kevin Tan',       '081987654321', 'customer', TRUE,  '2026-02-25 18:00:00'),
  (15, 'meiling@example.com', @customer_hash, 'Mei Ling Chen',   '081876543210', 'customer', TRUE,  '2026-05-10 07:50:00'),
  (16, 'arif@example.com',    @customer_hash, 'Arif Setiawan',   '081765432109', 'customer', FALSE, '2026-06-01 15:25:00'),
  (17, 'dewi@example.com',    @customer_hash, 'Dewi Lestari',    '081233445566', 'customer', TRUE,  '2026-02-20 09:30:00'),
  (18, 'bayu@example.com',    @customer_hash, 'Bayu Saputra',    '085611223344', 'customer', TRUE,  '2026-03-15 18:10:00'),
  (19, 'rina@example.com',    @customer_hash, 'Rina Marlina',    '081377889900', 'customer', TRUE,  '2026-04-02 07:55:00'),
  (20, 'teguh@example.com',   @customer_hash, 'Teguh Wibowo',    '082145678901', 'customer', TRUE,  '2026-04-25 12:40:00'),
  (21, 'nurul@example.com',   @customer_hash, 'Nurul Aini',      '087734567812', 'customer', TRUE,  '2026-05-20 20:05:00'),
  (22, 'daniel@example.com',  @customer_hash, 'Daniel Siregar',  '081290817263', 'customer', TRUE,  '2026-02-10 10:20:00'),
  (23, 'citra@example.com',   @customer_hash, 'Citra Ayu',       '089612345670', 'customer', TRUE,  '2026-06-15 16:30:00'),
  (24, 'hiroshi@example.com', @customer_hash, 'Hiroshi Sato',    '081398765401', 'customer', TRUE,  '2026-03-01 08:00:00'),
  (25, 'sarah@example.com',   @customer_hash, 'Sarah Johnson',   '081255667700', 'customer', TRUE,  '2026-07-01 13:45:00'),
  (26, 'rudi@example.com',    @customer_hash, 'Rudi Hartono',    '081187654320', 'customer', TRUE,  '2026-07-20 09:15:00'),
  (27, 'fitri@example.com',   @customer_hash, 'Fitri Handayani', '085799887766', 'customer', TRUE,  '2026-08-10 19:50:00'),
  (28, 'weijie@example.com',  @customer_hash, 'Wei Jie Lim',     '081312312312', 'customer', TRUE,  '2026-08-25 21:00:00'),
  (29, 'anisa@example.com',   @customer_hash, 'Anisa Rahma',     '082211335577', 'customer', TRUE,  '2026-09-05 11:35:00'),
  (30, 'bagus@example.com',   @customer_hash, 'Bagus Wirawan',   '081944668800', 'customer', TRUE,  '2026-09-12 14:20:00');

-- 14 destinations.
INSERT INTO destinations (destination_id, city, country, airport_code, description) VALUES
  ( 1, 'Jakarta',      'Indonesia',   'CGK', 'The capital of Indonesia: Kota Tua, the National Monument and endless street food.'),
  ( 2, 'Tokyo',        'Japan',       'NRT', 'Neon streets, quiet temples and the best train system in the world.'),
  ( 3, 'Bali',         'Indonesia',   'DPS', 'Beaches, rice terraces and Hindu temples on the Island of the Gods.'),
  ( 4, 'Yogyakarta',   'Indonesia',   'YIA', 'Gateway to Borobudur and Prambanan, and the heart of Javanese culture.'),
  ( 5, 'Surabaya',     'Indonesia',   'SUB', 'The busy port city of East Java, famous for its heroes and its food.'),
  ( 6, 'Singapore',    'Singapore',   'SIN', 'A garden city with world-class food, shopping and attractions.'),
  ( 7, 'Kuala Lumpur', 'Malaysia',    'KUL', 'Twin towers, colonial buildings and great Malaysian food.'),
  ( 8, 'Bangkok',      'Thailand',    'BKK', 'Golden temples, floating markets and famous street food.'),
  ( 9, 'Seoul',        'South Korea', 'ICN', 'Royal palaces, K-culture and four distinct seasons.'),
  (10, 'Sydney',       'Australia',   'SYD', 'The Opera House, the Harbour Bridge and beautiful beaches.'),
  (11, 'Lombok',       'Indonesia',   'LOP', 'Quiet beaches, the Gili Islands and Mount Rinjani, just east of Bali.'),
  (12, 'Osaka',        'Japan',       'KIX', 'Street food in Dotonbori, Osaka Castle and an easy train ride to Kyoto.'),
  (13, 'Hong Kong',    'China',       'HKG', 'A harbour skyline, dim sum and the view from Victoria Peak.'),
  (14, 'Labuan Bajo',  'Indonesia',   'LBJ', 'Gateway to Komodo National Park, pink beaches and island hopping.');

-- 12 airlines.
INSERT INTO airlines (airline_id, name, code) VALUES
  (1, 'Garuda Indonesia',   'GA'),
  (2, 'Lion Air',           'JT'),
  (3, 'Indonesia AirAsia',  'QZ'),
  (4, 'Singapore Airlines', 'SQ'),
  (5, 'Japan Airlines',     'JL'),
  (6, 'Korean Air',         'KE'),
  (7, 'Cathay Pacific',     'CX'),
  (8, 'Batik Air',          'ID'),
  (9, 'Citilink',           'QG'),
  (10, 'Thai Airways',      'TG'),
  (11, 'Malaysia Airlines', 'MH'),
  (12, 'Qantas',            'QF');

-- 56 hand-written flights: past flights for the reports, a few future flights for the demonstration.
-- available_seats is computed at the end of this script.
INSERT INTO flights (flight_id, airline_id, flight_no, origin_id, dest_id, depart_time, arrive_time, price, total_seats) VALUES
  ( 1, 1, 'GA874',  1,  2, '2026-01-08 08:00', '2026-01-08 15:30', 6500000, 36),
  ( 2, 1, 'GA875',  2,  1, '2026-01-15 09:30', '2026-01-15 17:15', 6300000, 36),
  ( 3, 3, 'QZ7510', 1,  3, '2026-02-12 06:00', '2026-02-12 07:50', 1050000, 24),
  ( 4, 3, 'QZ7511', 3,  1, '2026-02-16 08:30', '2026-02-16 10:20', 1000000, 24),
  ( 5, 4, 'SQ957',  1,  6, '2026-03-05 08:45', '2026-03-05 10:30', 2300000, 30),
  ( 6, 2, 'JT562',  1,  4, '2026-03-20 07:00', '2026-03-20 08:10',  750000, 24),
  ( 7, 6, 'KE628',  1,  9, '2026-04-02 22:50', '2026-04-03 05:50', 6800000, 36),
  ( 8, 6, 'KE627',  9,  1, '2026-04-08 13:00', '2026-04-08 20:00', 6600000, 36),
  ( 9, 1, 'GA410',  1,  3, '2026-04-24 09:00', '2026-04-24 10:50', 1450000, 30),
  (10, 5, 'JL726',  1,  2, '2026-05-14 06:30', '2026-05-14 14:15', 7200000, 36),
  (11, 5, 'JL725',  2,  1, '2026-05-20 10:15', '2026-05-20 18:00', 7000000, 36),
  (12, 1, 'GA866',  1,  8, '2026-06-18 08:40', '2026-06-18 12:00', 3400000, 30),
  (13, 2, 'JT690',  1,  5, '2026-06-26 07:30', '2026-06-26 09:00',  820000, 24),
  (14, 3, 'QZ7510', 1,  3, '2026-07-02 06:00', '2026-07-02 07:50', 1050000, 24),
  (15, 3, 'QZ7511', 3,  1, '2026-07-08 08:30', '2026-07-08 10:20', 1000000, 24),
  (16, 1, 'GA712',  1, 10, '2026-08-06 21:00', '2026-08-07 04:40', 7800000, 36),
  (17, 3, 'QZ200',  1,  7, '2026-08-20 07:15', '2026-08-20 09:20', 1200000, 24),
  (18, 1, 'GA874',  1,  2, '2026-09-10 08:00', '2026-09-10 15:30', 6500000, 36),
  (19, 1, 'GA410',  1,  3, '2026-10-22 09:00', '2026-10-22 10:50', 1450000, 30),
  (20, 1, 'GA874',  1,  2, '2026-11-05 08:00', '2026-11-05 15:30', 6500000, 36),
  (21, 1, 'GA874',  1,  2, '2026-12-17 08:00', '2026-12-17 15:30', 6500000, 36),
  (22, 5, 'JL726',  1,  2, '2026-12-17 06:30', '2026-12-17 14:15', 7200000, 36),
  (23, 3, 'QZ7510', 1,  3, '2026-12-18 06:00', '2026-12-18 07:50', 1050000,  4),
  (24, 1, 'GA410',  1,  3, '2026-12-18 09:00', '2026-12-18 10:50', 1450000, 30),
  (25, 4, 'SQ957',  1,  6, '2026-12-19 08:45', '2026-12-19 10:30', 2300000, 30),
  (26, 6, 'KE628',  1,  9, '2026-12-19 22:50', '2026-12-20 05:50', 6800000, 36),
  (27, 1, 'GA866',  1,  8, '2026-12-20 08:40', '2026-12-20 12:00', 3400000, 30),
  (28, 2, 'JT562',  1,  4, '2026-12-20 07:00', '2026-12-20 08:10',  750000, 24),
  (29, 1, 'GA874',  1,  2, '2026-12-21 08:00', '2026-12-21 15:30', 6500000,  4),
  (30, 2, 'JT690',  1,  5, '2026-12-22 07:30', '2026-12-22 09:00',  820000, 24),
  (31, 3, 'QZ200',  1,  7, '2026-12-22 07:15', '2026-12-22 09:20', 1200000, 24),
  (32, 1, 'GA712',  1, 10, '2026-12-23 21:00', '2026-12-24 04:40', 7800000, 36),
  (33, 1, 'GA875',  2,  1, '2026-12-24 09:30', '2026-12-24 17:15', 6300000, 36),
  (34, 5, 'JL725',  2,  1, '2026-12-24 10:15', '2026-12-24 18:00', 7000000, 36),
  (35, 3, 'QZ7511', 3,  1, '2026-12-24 08:30', '2026-12-24 10:20', 1000000, 24),
  (36, 6, 'KE627',  9,  1, '2026-12-27 13:00', '2026-12-27 20:00', 6600000, 36),
  (37, 4, 'SQ958',  6,  1, '2026-12-27 11:30', '2026-12-27 13:15', 2250000, 30),
  (38, 1, 'GA411',  3,  1, '2026-12-28 13:00', '2026-12-28 14:50', 1400000, 30),
  (39, 1, 'GA713', 10,  1, '2026-12-30 07:00', '2026-12-30 15:15', 7600000, 36),
  (40, 1, 'GA875',  2,  1, '2027-01-03 09:30', '2027-01-03 17:15', 6300000, 36),
  (41, 8, 'ID6640', 1, 11, '2026-05-13 07:00', '2026-05-13 09:00', 1350000, 40),
  (42, 8, 'ID6641', 11, 1, '2026-05-18 10:00', '2026-05-18 11:55', 1300000, 40),
  (43, 1, 'GA888',  1, 12, '2026-03-31 23:00', '2026-04-01 06:20', 6600000, 36),
  (44, 1, 'GA889', 12,  1, '2026-04-07 10:45', '2026-04-07 18:25', 6500000, 36),
  (45, 7, 'CX776',  1, 13, '2026-07-15 15:05', '2026-07-15 20:05', 4300000, 40),
  (46, 7, 'CX777', 13,  1, '2026-07-20 09:10', '2026-07-20 14:10', 4200000, 40),
  (47, 8, 'ID6870', 1, 14, '2026-08-12 06:20', '2026-08-12 08:40', 1950000, 36),
  (48, 8, 'ID6871', 14, 1, '2026-08-17 10:00', '2026-08-17 12:20', 1900000, 36),
  (49, 9, 'QG712',  1,  5, '2026-06-04 08:15', '2026-06-04 09:45',  690000, 48),
  (50, 9, 'QG713',  5,  1, '2026-06-08 11:00', '2026-06-08 12:30',  680000, 48),
  (51, 5, 'JL730',  1,  2, '2026-01-21 09:45', '2026-01-21 17:25', 6900000, 36),
  (52, 5, 'JL731',  2,  1, '2026-01-27 17:20', '2026-01-28 01:10', 6800000, 36),
  (53, 11, 'MH712', 1,  7, '2026-09-03 08:50', '2026-09-03 10:55', 1350000, 40),
  (54, 10, 'TG434', 1,  8, '2026-10-15 09:15', '2026-10-15 12:35', 3200000, 40),
  (55, 12, 'QF42',  1, 10, '2026-11-05 18:10', '2026-11-06 01:20', 7400000, 36),
  (56, 8, 'ID6510', 1,  3, '2026-10-08 07:30', '2026-10-08 09:20', 1250000, 48);

-- Scheduled flights on 38 routes from 15 Dec 2026 to 20 Jan 2027, daily or every other day.
-- Fares are 8% higher on Friday to Sunday and 15% higher from 20 Dec to 3 Jan.
INSERT INTO flights (airline_id, flight_no, origin_id, dest_id, depart_time, arrive_time, price, total_seats)
WITH RECURSIVE days AS (
  SELECT DATE '2026-12-15' AS d
  UNION ALL
  SELECT d + INTERVAL 1 DAY FROM days WHERE d < '2027-01-20'
),
routes AS (
  SELECT *
    FROM (VALUES
            ROW( 1, 'GA880',   1,  2, '22:40', 460, 6200000, 40, 1, 0),
            ROW( 1, 'GA881',   2,  1, '11:30', 465, 6100000, 40, 1, 0),
            ROW( 8, 'ID6510',  1,  3, '07:30', 110, 1250000, 48, 1, 0),
            ROW( 8, 'ID6511',  3,  1, '10:20', 110, 1200000, 48, 1, 0),
            ROW( 4, 'SQ963',   1,  6, '15:10', 105, 2450000, 40, 1, 0),
            ROW( 4, 'SQ964',   6,  1, '18:40', 105, 2400000, 40, 1, 0),
            ROW(11, 'MH712',   1,  7, '08:50', 125, 1350000, 40, 1, 0),
            ROW(11, 'MH711',   7,  1, '06:30', 125, 1300000, 40, 1, 0),
            ROW( 7, 'CX776',   1, 13, '15:05', 300, 4300000, 40, 1, 0),
            ROW( 7, 'CX777',  13,  1, '09:10', 300, 4200000, 40, 1, 0),
            ROW(10, 'TG434',   1,  8, '09:15', 200, 3200000, 40, 1, 0),
            ROW(10, 'TG433',   8,  1, '13:30', 200, 3150000, 40, 1, 0),
            ROW( 8, 'ID6640',  1, 11, '07:00', 120, 1350000, 40, 1, 0),
            ROW( 8, 'ID6641', 11,  1, '10:00', 115, 1300000, 40, 1, 0),
            ROW( 9, 'QG680',   1,  3, '14:00', 110,  950000, 48, 2, 0),
            ROW( 9, 'QG681',   3,  1, '17:00', 110,  920000, 48, 2, 1),
            ROW( 8, 'ID6362',  1,  4, '06:10',  75,  780000, 48, 2, 0),
            ROW( 8, 'ID6363',  4,  1, '08:30',  75,  760000, 48, 2, 1),
            ROW( 9, 'QG712',   1,  5, '08:15',  90,  690000, 48, 2, 0),
            ROW( 9, 'QG713',   5,  1, '11:00',  90,  680000, 48, 2, 1),
            ROW( 5, 'JL730',   1,  2, '09:45', 460, 6900000, 36, 2, 1),
            ROW( 5, 'JL731',   2,  1, '17:20', 470, 6800000, 36, 2, 0),
            ROW( 1, 'GA828',   1,  6, '09:55', 110, 2150000, 36, 2, 1),
            ROW( 1, 'GA829',   6,  1, '13:00', 110, 2100000, 36, 2, 0),
            ROW( 1, 'GA878',   1,  9, '23:30', 420, 6400000, 36, 2, 0),
            ROW( 1, 'GA879',   9,  1, '10:40', 430, 6300000, 36, 2, 1),
            ROW(12, 'QF42',    1, 10, '18:10', 430, 7400000, 36, 2, 0),
            ROW(12, 'QF41',   10,  1, '09:20', 450, 7300000, 36, 2, 1),
            ROW( 1, 'GA888',   1, 12, '23:00', 440, 6600000, 36, 2, 0),
            ROW( 1, 'GA889',  12,  1, '10:45', 460, 6500000, 36, 2, 1),
            ROW( 8, 'ID6870',  1, 14, '06:20', 140, 1950000, 36, 2, 0),
            ROW( 8, 'ID6871', 14,  1, '10:00', 140, 1900000, 36, 2, 1),
            ROW( 9, 'QG640',   3, 14, '11:00',  70, 1100000, 36, 2, 0),
            ROW( 9, 'QG641',  14,  3, '13:10',  70, 1050000, 36, 2, 1),
            ROW( 4, 'SQ938',   6,  3, '09:30', 155, 2350000, 40, 2, 0),
            ROW( 4, 'SQ939',   3,  6, '17:10', 160, 2300000, 40, 2, 1),
            ROW( 9, 'QG626',   5,  3, '12:30',  60,  750000, 36, 2, 0),
            ROW( 9, 'QG627',   3,  5, '14:20',  60,  730000, 36, 2, 1)
         ) AS r (airline_id, flight_no, origin_id, dest_id, dep, minutes, base_price, seats, every_n, start_offset)
)
SELECT r.airline_id, r.flight_no, r.origin_id, r.dest_id,
       TIMESTAMP(d.d, r.dep),
       TIMESTAMP(d.d, r.dep) + INTERVAL r.minutes MINUTE,
       ROUND(r.base_price * (1 + IF(DAYOFWEEK(d.d) IN (1, 6, 7), 0.08, 0)
                               + IF(d.d BETWEEN '2026-12-20' AND '2027-01-03', 0.15, 0)), -4),
       r.seats
  FROM days d
  JOIN routes r ON MOD(DATEDIFF(d.d, '2026-12-15'), r.every_n) = r.start_offset
 ORDER BY d.d, r.dep, r.flight_no;

-- One flight a day between every pair of the 14 cities from 15 Dec 2026 to 31 Jan 2027.
-- Duration and fare follow the great-circle distance (ST_Distance_Sphere).
INSERT INTO flights (airline_id, flight_no, origin_id, dest_id, depart_time, arrive_time, price, total_seats)
WITH RECURSIVE days AS (
  SELECT DATE '2026-12-15' AS d
  UNION ALL
  SELECT d + INTERVAL 1 DAY FROM days WHERE d < '2027-01-31'
),
airports AS (
  SELECT *
    FROM (VALUES
            ROW( 1,  -6.1256, 106.6559), ROW( 2,  35.7647, 140.3864), ROW( 3,  -8.7482, 115.1675),
            ROW( 4,  -7.9047, 110.0573), ROW( 5,  -7.3798, 112.7869), ROW( 6,   1.3644, 103.9915),
            ROW( 7,   2.7456, 101.7099), ROW( 8,  13.6900, 100.7501), ROW( 9,  37.4602, 126.4407),
            ROW(10, -33.9399, 151.1753), ROW(11,  -8.7573, 116.2767), ROW(12,  34.4320, 135.2304),
            ROW(13,  22.3080, 113.9185), ROW(14,  -8.4866, 119.8890)
         ) AS a (destination_id, lat, lon)
),
pairs AS (
  SELECT o.destination_id AS origin_id, d.destination_id AS dest_id,
         ST_Distance_Sphere(POINT(ao.lon, ao.lat), POINT(ad.lon, ad.lat)) / 1000 AS km,
         CASE
           WHEN d.country <> 'Indonesia' OR o.country <> 'Indonesia' THEN
             CASE IF(d.country <> 'Indonesia', d.country, o.country)
               WHEN 'Japan' THEN 5 WHEN 'South Korea' THEN 6 WHEN 'Singapore' THEN 4
               WHEN 'Malaysia' THEN 11 WHEN 'Thailand' THEN 10 WHEN 'Australia' THEN 12 ELSE 7
             END
           ELSE ELT(MOD(o.destination_id + d.destination_id, 3) + 1, 8, 9, 2)
         END AS airline_id
    FROM destinations o
    JOIN destinations d ON d.destination_id <> o.destination_id
    JOIN airports ao ON ao.destination_id = o.destination_id
    JOIN airports ad ON ad.destination_id = d.destination_id
)
SELECT p.airline_id,
       CONCAT(a.code, 7000 + p.origin_id * 50 + p.dest_id),
       p.origin_id, p.dest_id,
       TIMESTAMP(d.d, MAKETIME(6 + MOD(p.origin_id * 7 + p.dest_id * 3, 16), MOD(p.origin_id * 13 + p.dest_id * 7, 4) * 15, 0)),
       TIMESTAMP(d.d, MAKETIME(6 + MOD(p.origin_id * 7 + p.dest_id * 3, 16), MOD(p.origin_id * 13 + p.dest_id * 7, 4) * 15, 0))
         + INTERVAL ROUND((35 + p.km / 780 * 60) / 5) * 5 MINUTE,
       ROUND((450000 + p.km * 950) * (1 + IF(DAYOFWEEK(d.d) IN (1, 6, 7), 0.08, 0)
                                        + IF(d.d BETWEEN '2026-12-20' AND '2027-01-03', 0.15, 0)), -4),
       36 + MOD(p.origin_id + p.dest_id, 3) * 6
  FROM days d
  CROSS JOIN pairs p
  JOIN airlines a ON a.airline_id = p.airline_id
 ORDER BY d.d, p.origin_id, p.dest_id;

-- 57 hotels, at least 4 in every city.
INSERT INTO hotels (hotel_id, destination_id, name, address, star_rating, description) VALUES
  ( 1,  2, 'Shinjuku Grand Hotel',     'Nishi-Shinjuku 2-chome, Shinjuku, Tokyo', 4, 'Steps from Shinjuku Station, with city views from every floor.'),
  ( 2,  2, 'Asakusa Riverside Inn',    'Hanakawado 1-chome, Taito, Tokyo',        3, 'A quiet inn by the Sumida River, a short walk to Senso-ji.'),
  ( 3,  3, 'Ubud Jungle Retreat',      'Jl. Raya Sanggingan, Ubud, Bali',         5, 'Private villas above the jungle, with a spa and infinity pool.'),
  ( 4,  3, 'Kuta Beach Hotel',         'Jl. Pantai Kuta, Kuta, Bali',             3, 'Simple rooms across the road from Kuta Beach.'),
  ( 5,  4, 'Malioboro Heritage Hotel', 'Jl. Malioboro, Yogyakarta',               4, 'A Javanese-style hotel on the famous Malioboro Street.'),
  ( 6,  6, 'Marina Bay View Hotel',    'Raffles Avenue, Singapore',               5, 'Luxury rooms facing Marina Bay and Gardens by the Bay.'),
  ( 7,  7, 'Bukit Bintang Suites',     'Jalan Bukit Bintang, Kuala Lumpur',       4, 'Apartment-style suites in the shopping district.'),
  ( 8,  8, 'Sukhumvit Central Hotel',  'Sukhumvit Soi 11, Bangkok',               4, 'Near the BTS Skytrain, with a rooftop bar.'),
  ( 9,  9, 'Myeongdong Plaza Hotel',   'Myeongdong-gil, Jung-gu, Seoul',          4, 'In the middle of Myeongdong shopping street.'),
  (10, 10, 'Darling Harbour Hotel',    'Darling Drive, Sydney',                   4, 'Harbour views, ten minutes on foot to the city centre.'),
  (11,  1, 'Thamrin City Hotel',       'Jl. M.H. Thamrin, Jakarta',               4, 'A business hotel next to Grand Indonesia mall.'),
  (12,  5, 'Surabaya Grand Hotel',     'Jl. Tunjungan, Surabaya',                 3, 'A classic hotel on Tunjungan Street.'),
  (13, 11, 'Senggigi Bay Villas',      'Jl. Raya Senggigi, West Lombok',          4, 'Garden and pool villas a short walk from Senggigi Beach.'),
  (14, 12, 'Namba Garden Hotel',       'Namba 2-chome, Chuo-ku, Osaka',           3, 'Compact, quiet rooms five minutes from Dotonbori.'),
  (15, 13, 'Harbour Lights Hotel',     'Canton Road, Tsim Sha Tsui, Kowloon',     4, 'Floor-to-ceiling windows over Victoria Harbour.'),
  (16, 14, 'Komodo Bay Resort',        'Jl. Pantai Pede, Labuan Bajo',            5, 'A beachfront resort with sunset views over the Flores Sea.'),
  (17,  4, 'Prawirotaman Boutique Hotel', 'Jl. Prawirotaman, Yogyakarta',        3, 'A colonial house turned boutique hotel in a lively cafe street.'),
  (18,  6, 'Orchard Residence Hotel',  'Orchard Road, Singapore',                 4, 'Modern rooms right on Singapore''s main shopping street.'),
  (19,  7, 'KLCC Skyline Hotel',       'Jalan Ampang, Kuala Lumpur',              5, 'A rooftop infinity pool facing the Petronas Twin Towers.'),
  (20,  8, 'Chao Phraya Riverside Hotel', 'Charoen Krung Road, Bangkok',          5, 'A riverside resort with a free boat to the Grand Palace.'),
  (21,  9, 'Hongdae Stay Hotel',       'Wausan-ro, Mapo-gu, Seoul',               3, 'Simple, bright rooms in Seoul''s student and nightlife area.'),
  (22, 10, 'Bondi Beach Hotel',        'Campbell Parade, Bondi Beach, Sydney',    4, 'Ocean-facing balconies across the road from Bondi Beach.'),
  (23,  1, 'Sudirman Park Hotel',      'Jl. Jend. Sudirman, Jakarta',             5, 'A five-star hotel in the business district with a rooftop pool.'),
  (24,  5, 'Gubeng Business Hotel',    'Jl. Raya Gubeng, Surabaya',               3, 'Next to Gubeng Station, popular with Bromo travellers.'),
  (25,  1, 'Kemang Garden Hotel',      'Jl. Kemang Raya, South Jakarta',          3, 'A quiet hotel among the cafes and galleries of Kemang.'),
  (26,  1, 'Ancol Seaside Resort',     'Jl. Lodan Timur, Ancol, North Jakarta',   4, 'A seafront resort next to Dufan theme park and the marina.'),
  (27,  2, 'Ginza Crown Hotel',        'Ginza 4-chome, Chuo, Tokyo',              5, 'Luxury rooms above the department stores of Ginza.'),
  (28,  2, 'Shibuya Pod & Suites',     'Dogenzaka 2-chome, Shibuya, Tokyo',       2, 'Budget pods and small suites two minutes from Shibuya Crossing.'),
  (29,  3, 'Seminyak Sunset Villas',   'Jl. Petitenget, Seminyak, Bali',          4, 'Private pool villas close to the beach clubs of Seminyak.'),
  (30,  3, 'Nusa Dua Grand Resort',    'Kawasan BTDC, Nusa Dua, Bali',            5, 'A family resort on a calm white-sand beach.'),
  (31,  3, 'Sanur Beach Bungalows',    'Jl. Danau Tamblingan, Sanur, Bali',       3, 'Garden bungalows near the boats to Nusa Penida.'),
  (32,  4, 'Tugu Heritage Inn',        'Jl. Margo Utomo, Yogyakarta',             4, 'A restored Dutch colonial building near Tugu Station.'),
  (33,  4, 'Borobudur Hillside Lodge', 'Jl. Badrawati, Borobudur, Magelang',      4, 'Pool villas with a view of the temple at sunrise.'),
  (34,  5, 'Tunjungan Plaza Hotel',    'Jl. Basuki Rahmat, Surabaya',             4, 'Connected to Tunjungan Plaza, the biggest mall in Surabaya.'),
  (35,  5, 'Juanda Airport Hotel',     'Jl. Raya Juanda, Sidoarjo',               3, 'Five minutes from the airport, with a free shuttle.'),
  (36,  6, 'Sentosa Beach Resort',     'Siloso Road, Sentosa Island, Singapore',  5, 'A beach resort near Universal Studios and the cable car.'),
  (37,  6, 'Chinatown Heritage Hotel', 'Pagoda Street, Chinatown, Singapore',     3, 'A restored shophouse hotel among the hawker centres.'),
  (38,  7, 'Petaling Street Inn',      'Jalan Petaling, Kuala Lumpur',            2, 'Simple rooms above the Chinatown night market.'),
  (39,  7, 'Bangsar Park Hotel',       'Jalan Maarof, Bangsar, Kuala Lumpur',     4, 'A modern hotel in KL''s restaurant district.'),
  (40,  8, 'Silom Garden Hotel',       'Silom Road, Bangkok',                     3, 'A garden pool in the middle of the Silom business area.'),
  (41,  8, 'Siam Square Suites',       'Rama I Road, Pathum Wan, Bangkok',        4, 'Serviced suites next to Siam Paragon and the Skytrain.'),
  (42,  9, 'Gangnam Tower Hotel',      'Teheran-ro, Gangnam-gu, Seoul',           5, 'Classic luxury rooms in the heart of Gangnam.'),
  (43,  9, 'Insadong Hanok Stay',      'Insadong-gil, Jongno-gu, Seoul',          3, 'Sleep in a traditional Korean house near Gyeongbokgung.'),
  (44, 10, 'Circular Quay Hotel',      'George Street, The Rocks, Sydney',        5, 'A grand hotel with views of the Opera House.'),
  (45, 10, 'Surry Hills Boutique',     'Crown Street, Surry Hills, Sydney',       3, 'A small design hotel among Sydney''s best cafes.'),
  (46, 11, 'Kuta Lombok Surf Lodge',   'Jl. Pariwisata, Kuta, Central Lombok',    3, 'A relaxed lodge near the surf beaches of south Lombok.'),
  (47, 11, 'Gili Trawangan Beach House', 'Gili Trawangan, North Lombok',          4, 'Beachfront rooms on the island, no cars, only bicycles.'),
  (48, 11, 'Mataram City Hotel',       'Jl. Pejanggik, Mataram, Lombok',          3, 'A convenient city hotel 30 minutes from the airport.'),
  (49, 12, 'Umeda Sky Hotel',          'Umeda 1-chome, Kita-ku, Osaka',           4, 'Above Osaka Station, with easy trains to Kyoto.'),
  (50, 12, 'Shinsaibashi Boutique Hotel', 'Shinsaibashi-suji, Chuo-ku, Osaka',    3, 'Bright rooms on Osaka''s famous shopping street.'),
  (51, 12, 'Osaka Bay Resort',         'Sakurajima, Konohana-ku, Osaka',          4, 'A resort hotel next to Universal Studios Japan.'),
  (52, 13, 'Causeway Bay Hotel',       'Hennessy Road, Causeway Bay, Hong Kong',  3, 'Good-value rooms in Hong Kong''s shopping district.'),
  (53, 13, 'Central Peak Hotel',       'Queen''s Road Central, Hong Kong',        5, 'Luxury suites near the Peak Tram and the ferry piers.'),
  (54, 13, 'Mong Kok Budget Inn',      'Nathan Road, Mong Kok, Kowloon',          2, 'Small but clean rooms next to the street markets.'),
  (55, 14, 'Labuan Bajo Harbour Hotel', 'Jl. Soekarno-Hatta, Labuan Bajo',        3, 'Walking distance to the harbour and the Komodo boats.'),
  (56, 14, 'Pink Beach Eco Lodge',     'Seraya Island, Komodo, Labuan Bajo',      3, 'Solar-powered bungalows on a quiet island.'),
  (57, 14, 'Flores Hilltop Villas',    'Jl. Puncak Waringin, Labuan Bajo',        4, 'Pool villas on the hill, with sunset views over the bay.');

-- 59 hand-written room types.
INSERT INTO room_types (room_type_id, hotel_id, name, capacity, price_per_night, total_rooms) VALUES
  ( 1,  1, 'Standard',        2, 1800000, 5),
  ( 2,  1, 'Deluxe',          2, 2500000, 4),
  ( 3,  1, 'Suite',           4, 4800000, 1),
  ( 4,  2, 'Standard',        2,  950000, 5),
  ( 5,  2, 'Family',          4, 1600000, 3),
  ( 6,  3, 'Garden Villa',    2, 3200000, 4),
  ( 7,  3, 'Pool Villa',      4, 5500000, 2),
  ( 8,  4, 'Standard',        2,  650000, 6),
  ( 9,  4, 'Deluxe',          3,  900000, 4),
  (10,  4, 'Family',          4, 1200000, 3),
  (11,  5, 'Standard',        2,  700000, 5),
  (12,  5, 'Deluxe',          2, 1000000, 4),
  (13,  6, 'Deluxe',          2, 3800000, 4),
  (14,  6, 'Club',            2, 5200000, 3),
  (15,  6, 'Family Suite',    4, 7500000, 2),
  (16,  7, 'Studio',          2, 1100000, 5),
  (17,  7, 'Two-Bedroom',     4, 1900000, 3),
  (18,  8, 'Superior',        2, 1000000, 5),
  (19,  8, 'Deluxe',          2, 1400000, 4),
  (20,  8, 'Family',          4, 2100000, 2),
  (21,  9, 'Standard',        2, 1500000, 5),
  (22,  9, 'Family',          4, 2600000, 3),
  (23, 10, 'Standard',        2, 2800000, 4),
  (24, 10, 'Harbour View',    2, 3900000, 3),
  (25, 11, 'Superior',        2,  900000, 6),
  (26, 11, 'Deluxe',          2, 1250000, 4),
  (27, 11, 'Executive Suite', 4, 2400000, 2),
  (28, 12, 'Standard',        2,  600000, 6),
  (29, 12, 'Deluxe',          2,  850000, 4),
  (30, 12, 'Family',          4, 1150000, 2),
  (31, 13, 'Garden Villa',    2, 1500000, 6),
  (32, 13, 'Pool Villa',      2, 2600000, 3),
  (33, 13, 'Family Villa',    4, 3200000, 2),
  (34, 14, 'Standard',        2, 1100000, 8),
  (35, 14, 'Twin',            2, 1250000, 6),
  (36, 14, 'Family',          4, 2000000, 3),
  (37, 15, 'Superior',        2, 1900000, 6),
  (38, 15, 'Harbour View',    2, 2800000, 4),
  (39, 16, 'Ocean Room',      2, 2400000, 6),
  (40, 16, 'Sunset Suite',    2, 4200000, 3),
  (41, 16, 'Family Suite',    4, 5000000, 2),
  (42, 17, 'Standard',        2,  550000, 6),
  (43, 17, 'Deluxe',          2,  750000, 4),
  (44, 18, 'Deluxe',          2, 2900000, 5),
  (45, 18, 'Premier',         2, 3600000, 3),
  (46, 19, 'Deluxe',          2, 2300000, 6),
  (47, 19, 'Skyline Suite',   2, 3900000, 3),
  (48, 19, 'Family',          4, 4100000, 2),
  (49, 20, 'Deluxe River View', 2, 2100000, 5),
  (50, 20, 'Riverside Suite', 2, 3500000, 3),
  (51, 21, 'Standard',        2, 1050000, 6),
  (52, 21, 'Twin',            2, 1150000, 4),
  (53, 22, 'Standard',        2, 2600000, 5),
  (54, 22, 'Ocean View',      2, 3600000, 3),
  (55, 23, 'Deluxe',          2, 1400000, 8),
  (56, 23, 'Premier',         2, 1900000, 4),
  (57, 23, 'Presidential Suite', 4, 6500000, 1),
  (58, 24, 'Standard',        2,  500000, 8),
  (59, 24, 'Superior',        2,  650000, 5);

-- Room types of hotels 25-57: Standard and Deluxe, plus Family from 3 stars;
-- the price follows the star rating and the country.
INSERT INTO room_types (hotel_id, name, capacity, price_per_night, total_rooms)
SELECT h.hotel_id, t.name, t.capacity,
       ROUND(CASE h.star_rating WHEN 2 THEN 450000 WHEN 3 THEN 750000 WHEN 4 THEN 1400000 ELSE 2600000 END
             * CASE d.country WHEN 'Japan' THEN 1.6 WHEN 'Australia' THEN 1.6 WHEN 'Singapore' THEN 1.6
                              WHEN 'China' THEN 1.5 WHEN 'South Korea' THEN 1.3 ELSE 1 END
             * t.factor, -4),
       t.total_rooms
  FROM hotels h
  JOIN destinations d ON d.destination_id = h.destination_id
  JOIN (SELECT * FROM (VALUES
          ROW(1, 'Standard', 2, 1.0, 6),
          ROW(2, 'Deluxe',   2, 1.4, 4),
          ROW(3, 'Family',   4, 2.0, 2)
        ) AS v (sort_no, name, capacity, factor, total_rooms)) t
    ON t.sort_no < 3 OR h.star_rating >= 3
 WHERE h.hotel_id BETWEEN 25 AND 57
 ORDER BY h.hotel_id, t.sort_no;

-- 16 tour packages.
INSERT INTO tour_packages (package_id, destination_id, title, description, itinerary, duration_days, base_price) VALUES
  (1,  2, 'Tokyo Highlights',
       'Five days in Tokyo: Shinjuku, Asakusa, Shibuya and a day trip to Mount Fuji.',
       'Day 1: Arrive in Tokyo, check in, evening walk in Shinjuku\nDay 2: Asakusa, Senso-ji Temple and Tokyo Skytree\nDay 3: Day trip to Mount Fuji and Lake Kawaguchi\nDay 4: Shibuya, Harajuku and Meiji Shrine\nDay 5: Free morning, transfer to the airport',
       5, 12500000),
  (2,  3, 'Bali Culture & Beaches',
       'Temples, rice terraces and sunsets in four relaxed days.',
       'Day 1: Arrive in Bali, sunset at Tanah Lot\nDay 2: Ubud rice terraces and Monkey Forest\nDay 3: Uluwatu Temple and Kecak dance\nDay 4: Free time at Kuta Beach, transfer to the airport',
       4, 4800000),
  (3,  4, 'Yogyakarta Temples Tour',
       'Sunrise at Borobudur and the royal city of Java.',
       'Day 1: Sunrise at Borobudur\nDay 2: Prambanan Temple and the Kraton palace\nDay 3: Malioboro Street, transfer to the airport',
       3, 2900000),
  (4,  6, 'Singapore City Escape',
       'Marina Bay, Sentosa and the best hawker food in three days.',
       'Day 1: Marina Bay and Gardens by the Bay\nDay 2: Sentosa Island\nDay 3: Chinatown and Little India, transfer to the airport',
       3, 5600000),
  (5,  8, 'Bangkok Food & Temples',
       'Golden temples by day, street food by night.',
       'Day 1: Arrive in Bangkok, night market dinner\nDay 2: Grand Palace and Wat Pho\nDay 3: Floating market and cooking class\nDay 4: Chatuchak Market, transfer to the airport',
       4, 5200000),
  (6,  9, 'Seoul Seasons Discovery',
       'Palaces, Nami Island and Korean food in five days.',
       'Day 1: Arrive in Seoul, Myeongdong\nDay 2: Gyeongbokgung Palace and Bukchon Hanok Village\nDay 3: Nami Island\nDay 4: N Seoul Tower and Hongdae\nDay 5: Free morning, transfer to the airport',
       5, 11800000),
  (7,  7, 'Kuala Lumpur Weekend',
       'A short city break: towers, caves and shopping.',
       'Day 1: Petronas Twin Towers and KLCC Park\nDay 2: Batu Caves and Merdeka Square\nDay 3: Bukit Bintang shopping, transfer to the airport',
       3, 3900000),
  (8, 10, 'Sydney Harbour Explorer',
       'The Opera House, coastal walks and the Blue Mountains.',
       'Day 1: Arrive in Sydney, Circular Quay\nDay 2: Opera House tour and Harbour Bridge\nDay 3: Bondi to Coogee coastal walk\nDay 4: Blue Mountains day trip\nDay 5: Taronga Zoo\nDay 6: Free morning, transfer to the airport',
       6, 18500000),
  (9, 11, 'Lombok & Gili Islands',
       'White-sand beaches, sea turtles and sunsets on the Gili Islands.',
       'Day 1: Arrive in Lombok, sunset at Senggigi\nDay 2: Boat to Gili Trawangan, snorkelling with turtles\nDay 3: Island hopping to Gili Air and Gili Meno\nDay 4: Sasak village visit, transfer to the airport',
       4, 5900000),
  (10, 12, 'Osaka & Kyoto Discovery',
       'Street food in Osaka and the temples of Kyoto in six days.',
       'Day 1: Arrive in Osaka, Dotonbori food walk\nDay 2: Osaka Castle and Umeda Sky Building\nDay 3: Kyoto: Fushimi Inari and Kiyomizu-dera\nDay 4: Arashiyama Bamboo Grove and Kinkaku-ji\nDay 5: Nara Park and Todai-ji\nDay 6: Free morning, transfer to the airport',
       6, 14800000),
  (11, 13, 'Hong Kong City Lights',
       'Skyline views, dim sum and night markets in four busy days.',
       'Day 1: Arrive in Hong Kong, Symphony of Lights on the harbour\nDay 2: Victoria Peak and Central\nDay 3: Lantau Island and the Big Buddha\nDay 4: Mong Kok markets, transfer to the airport',
       4, 8900000),
  (12, 14, 'Komodo Sailing Adventure',
       'Sail between islands to see Komodo dragons and pink beaches.',
       'Day 1: Arrive in Labuan Bajo, board the boat\nDay 2: Sunrise hike on Padar Island, Pink Beach\nDay 3: Ranger walk on Komodo Island, snorkelling at Manta Point\nDay 4: Kanawa Island, back to Labuan Bajo',
       4, 9500000),
  (13, 5, 'Bromo Sunrise Trip',
       'Watch the sun rise over Mount Bromo, starting from Surabaya.',
       'Day 1: Pick-up in Surabaya, drive to Bromo\nDay 2: 3 a.m. jeep to Penanjakan for sunrise, crater walk\nDay 3: Madakaripura Waterfall, back to Surabaya',
       3, 2400000),
  (14, 1, 'Jakarta & Thousand Islands',
       'Old Jakarta and a day of island hopping in the Java Sea.',
       'Day 1: Kota Tua and the National Monument\nDay 2: Speedboat to the Thousand Islands, snorkelling\nDay 3: Taman Mini Indonesia Indah, hotel check-out',
       3, 2100000),
  (15, 3, 'Nusa Penida Island Escape',
       'Cliffs, manta rays and Kelingking Beach off the coast of Bali.',
       'Day 1: Fast boat from Sanur to Nusa Penida, Crystal Bay\nDay 2: Kelingking Beach and Angel''s Billabong, snorkelling with manta rays\nDay 3: Diamond Beach, boat back to Bali',
       3, 3600000),
  (16, 2, 'Tokyo Winter Nights',
       'Winter illuminations, hot springs and Tokyo food.',
       'Day 1: Arrive in Tokyo, Shibuya at night\nDay 2: Roppongi and Marunouchi illuminations\nDay 3: Day trip to the Hakone hot springs\nDay 4: Tsukiji Outer Market and Ginza\nDay 5: Free morning, transfer to the airport',
       5, 13900000);

-- 56 departures; each lasts exactly the package's duration.
INSERT INTO package_schedules (schedule_id, package_id, start_date, end_date, total_slots) VALUES
  ( 1, 1, '2026-03-20', '2026-03-24', 16),
  ( 2, 1, '2026-11-12', '2026-11-16', 16),
  ( 3, 1, '2026-12-20', '2026-12-24',  4),
  ( 4, 2, '2026-02-13', '2026-02-16', 20),
  ( 5, 2, '2026-10-24', '2026-10-27', 20),
  ( 6, 2, '2026-12-19', '2026-12-22', 20),
  ( 7, 3, '2026-03-21', '2026-03-23', 15),
  ( 8, 3, '2026-11-07', '2026-11-09', 15),
  ( 9, 3, '2026-12-27', '2026-12-29', 15),
  (10, 4, '2026-03-06', '2026-03-08', 15),
  (11, 4, '2026-10-30', '2026-11-01', 15),
  (12, 4, '2026-12-19', '2026-12-21', 15),
  (13, 5, '2026-06-19', '2026-06-22', 15),
  (14, 5, '2026-11-19', '2026-11-22', 15),
  (15, 5, '2026-12-21', '2026-12-24', 12),
  (16, 6, '2026-04-03', '2026-04-07', 12),
  (17, 6, '2026-11-04', '2026-11-08', 12),
  (18, 6, '2026-12-20', '2026-12-24', 12),
  (19, 7, '2026-08-21', '2026-08-23', 15),
  (20, 7, '2026-10-23', '2026-10-25', 15),
  (21, 7, '2026-12-18', '2026-12-20', 15),
  (22, 8, '2026-08-07', '2026-08-12', 10),
  (23, 8, '2026-11-20', '2026-11-25', 10),
  (24, 8, '2027-01-08', '2027-01-13', 10),
  (25,  9, '2026-05-14', '2026-05-17', 16),
  (26, 10, '2026-04-01', '2026-04-06', 14),
  (27, 11, '2026-07-16', '2026-07-19', 12),
  (28, 12, '2026-08-13', '2026-08-16', 10),
  (29, 13, '2026-06-05', '2026-06-07', 20),
  (30, 14, '2026-09-18', '2026-09-20', 20),
  (31, 15, '2026-10-09', '2026-10-11', 16),
  (32, 16, '2026-01-22', '2026-01-26', 12),
  (33,  9, '2026-12-26', '2026-12-29', 16),
  (34,  9, '2027-01-23', '2027-01-26', 16),
  (35, 10, '2027-01-09', '2027-01-14', 14),
  (36, 10, '2027-03-27', '2027-04-01', 14),
  (37, 11, '2026-12-29', '2027-01-01', 12),
  (38, 11, '2027-02-05', '2027-02-08', 12),
  (39, 12, '2026-12-20', '2026-12-23', 10),
  (40, 12, '2027-01-16', '2027-01-19', 10),
  (41, 13, '2026-12-19', '2026-12-21', 20),
  (42, 13, '2027-01-09', '2027-01-11', 20),
  (43, 14, '2026-12-18', '2026-12-20', 20),
  (44, 14, '2027-01-02', '2027-01-04', 20),
  (45, 15, '2026-12-23', '2026-12-25', 16),
  (46, 15, '2027-01-15', '2027-01-17', 16),
  (47, 16, '2026-12-28', '2027-01-01', 12),
  (48, 16, '2027-01-21', '2027-01-25', 12),
  (49,  1, '2027-01-14', '2027-01-18', 16),
  (50,  2, '2027-01-08', '2027-01-11', 20),
  (51,  3, '2027-01-22', '2027-01-24', 15),
  (52,  4, '2027-01-29', '2027-01-31', 15),
  (53,  5, '2027-01-15', '2027-01-18', 15),
  (54,  6, '2027-02-11', '2027-02-15', 12),
  (55,  7, '2027-01-08', '2027-01-10', 15),
  (56,  8, '2027-02-19', '2027-02-24', 10);

-- 46 travelers.
INSERT INTO travelers (traveler_id, full_name, passport_no, date_of_birth) VALUES
  ( 1, 'Andi Wijaya',     'B1234567', '1990-04-12'),
  ( 2, 'Sari Wijaya',     'B2345678', '1992-08-21'),
  ( 3, 'Siti Rahmawati',  'C1023456', '1988-02-14'),
  ( 4, 'Ahmad Fauzi',     'C1034567', '1986-06-30'),
  ( 5, 'Budi Santoso',    'B3045678', '1979-12-05'),
  ( 6, 'Ratna Santoso',   'B3056789', '1981-03-17'),
  ( 7, 'Dimas Santoso',   'B3067890', '2010-07-09'),
  ( 8, 'Agus Pratama',    'C2045671', '1993-10-02'),
  ( 9, 'Maya Sari',       'B4056782', '1995-01-25'),
  (10, 'Nadia Sari',      'B4067893', '1997-05-11'),
  (11, 'Rizky Hidayat',   'C3078904', '1991-09-19'),
  (12, 'Putri Anggraini', 'B5089015', '1996-12-28'),
  (13, 'Hendra Gunawan',  'C4090126', '1975-04-03'),
  (14, 'Linda Gunawan',   'C4101237', '1977-11-15'),
  (15, 'Lina Kusuma',     'B6112348', '1989-07-07'),
  (16, 'Fajar Nugroho',   'C5123459', '1994-03-22'),
  (17, 'Indah Permata',   'B7134560', '1999-06-16'),
  (18, 'Yusuf Halim',     'C6145671', '1985-08-08'),
  (19, 'Aisyah Halim',    'C6156782', '1987-02-01'),
  (20, 'Kevin Tan',       'B8167893', '1992-10-30'),
  (21, 'Mei Ling Chen',   'B9178904', '1990-05-05'),
  (22, 'Grace Tan',       'B8189015', '1994-12-12'),
  (23, 'Eko Prasetyo',    'B1190126', '1983-09-09'),
  (24, 'Wulan Hidayat',   'C3201237', '1993-04-18'),
  (25, 'Dewi Lestari',    'C7012345', '1992-03-14'),
  (26, 'Bima Prakoso',    'C7023456', '1990-11-02'),
  (27, 'Bayu Saputra',    'B2210334', '1996-07-21'),
  (28, 'Rina Marlina',    'C8301122', '1985-05-09'),
  (29, 'Joko Susilo',     'C8302233', '1983-01-30'),
  (30, 'Kirana Susilo',   'C8303344', '2014-09-12'),
  (31, 'Teguh Wibowo',    'B9405566', '1979-10-10'),
  (32, 'Nurul Aini',      'C1506677', '1998-02-27'),
  (33, 'Salsa Putri',     'C1507788', '1998-08-08'),
  (34, 'Daniel Siregar',  'B1608899', '1987-12-01'),
  (35, 'Monica Siregar',  'B1609900', '1989-04-17'),
  (36, 'Citra Ayu',       'C1701234', '2000-06-05'),
  (37, 'Hiroshi Sato',    'TK2345678', '1982-03-03'),
  (38, 'Sarah Johnson',   'PA9876543', '1991-09-29'),
  (39, 'Mark Johnson',    'PA9876544', '1990-01-15'),
  (40, 'Rudi Hartono',    'B1812345', '1975-06-20'),
  (41, 'Fitri Handayani', 'C1913456', '1994-11-11'),
  (42, 'Wei Jie Lim',     'K1234567A', '1988-07-07'),
  (43, 'Anisa Rahma',     'C2014567', '1997-05-23'),
  (44, 'Bagus Wirawan',   'B2115678', '1993-08-30'),
  (45, 'Putu Wirawan',    'B2116789', '1995-02-14'),
  (46, 'Ayu Hartono',     'B1812346', '1977-03-08');

-- 84 bookings (49 completed, 23 confirmed, 12 cancelled); total_amount is computed below.
INSERT INTO bookings (booking_id, booking_code, user_id, status, created_at) VALUES
  ( 1, 'BK20260103A1C9E2',  2, 'completed', '2026-01-03 10:15:00'),
  ( 2, 'BK202601107B3D41',  9, 'completed', '2026-01-10 14:30:00'),
  ( 3, 'BK20260122C04F18', 10, 'cancelled', '2026-01-22 09:05:00'),
  ( 4, 'BK202602029E21B7',  4, 'completed', '2026-02-02 19:40:00'),
  ( 5, 'BK2026020554AD03',  6, 'completed', '2026-02-05 11:00:00'),
  ( 6, 'BK20260220E7B660',  3, 'cancelled', '2026-02-20 08:25:00'),
  ( 7, 'BK202603013C8F9A', 14, 'completed', '2026-03-01 13:10:00'),
  ( 8, 'BK20260302D215E4',  3, 'completed', '2026-03-02 09:00:00'),
  ( 9, 'BK2026031068A0B1',  2, 'completed', '2026-03-10 20:00:00'),
  (10, 'BK20260325F19C27',  7, 'completed', '2026-03-25 15:45:00'),
  (11, 'BK202604060B6E85',  8, 'completed', '2026-04-06 10:30:00'),
  (12, 'BK20260415A93D52', 11, 'cancelled', '2026-04-15 16:20:00'),
  (13, 'BK2026042845F7C0', 13, 'completed', '2026-04-28 12:00:00'),
  (14, 'BK20260502BC1A39',  2, 'completed', '2026-05-02 09:30:00'),
  (15, 'BK202605087E64D8', 12, 'completed', '2026-05-08 21:10:00'),
  (16, 'BK2026051513F2AB', 15, 'completed', '2026-05-15 14:00:00'),
  (17, 'BK20260527D85B06',  5, 'cancelled', '2026-05-27 18:45:00'),
  (18, 'BK202606032AC7F3',  9, 'completed', '2026-06-03 10:00:00'),
  (19, 'BK20260605904E1D',  5, 'completed', '2026-06-05 08:30:00'),
  (20, 'BK20260614E1D84A',  4, 'completed', '2026-06-14 19:00:00'),
  (21, 'BK202606225F0B97', 10, 'completed', '2026-06-22 12:15:00'),
  (22, 'BK20260703C6A3E0', 14, 'completed', '2026-07-03 11:40:00'),
  (23, 'BK2026070938D12F',  6, 'cancelled', '2026-07-09 16:00:00'),
  (24, 'BK20260718A47E5C', 13, 'completed', '2026-07-18 09:20:00'),
  (25, 'BK20260729016BD4', 11, 'completed', '2026-07-29 20:30:00'),
  (26, 'BK20260804F7C28E',  7, 'completed', '2026-08-04 10:10:00'),
  (27, 'BK202608128B95A1',  8, 'completed', '2026-08-12 13:30:00'),
  (28, 'BK20260819D3E07B', 12, 'cancelled', '2026-08-19 18:00:00'),
  (29, 'BK2026082546AF19',  3, 'completed', '2026-08-25 09:45:00'),
  (30, 'BK20260902B9147C',  2, 'completed', '2026-09-02 21:00:00'),
  (31, 'BK202609087DE3A6',  9, 'confirmed', '2026-09-08 10:30:00'),
  (32, 'BK20260915C25B80', 15, 'cancelled', '2026-09-15 15:15:00'),
  (33, 'BK20260926E06F4D', 13, 'confirmed', '2026-09-26 11:00:00'),
  (34, 'BK2026100391A8C5',  4, 'confirmed', '2026-10-03 19:30:00'),
  (35, 'BK2026100854D31E', 10, 'confirmed', '2026-10-08 08:50:00'),
  (36, 'BK20261012AF7B02', 14, 'confirmed', '2026-10-12 14:20:00'),
  (37, 'BK202610143C9E67',  5, 'cancelled', '2026-10-14 10:00:00'),
  (38, 'BK20261103D41A9B',  7, 'confirmed', '2026-11-03 09:15:00'),
  (39, 'BK2026111068F5C3',  6, 'confirmed', '2026-11-10 20:40:00'),
  (40, 'BK20261120B2E07D',  2, 'confirmed', '2026-11-20 13:00:00'),
  (41, 'BK20260302E41A7C', 17, 'completed', '2026-03-02 10:12:00'),
  (42, 'BK20260312B90D2F', 24, 'completed', '2026-03-12 15:40:00'),
  (43, 'BK2026042063C1E8', 18, 'completed', '2026-04-20 19:05:00'),
  (44, 'BK20260428A7F052', 19, 'cancelled', '2026-04-28 08:30:00'),
  (45, 'BK20260510D1B394', 20, 'completed', '2026-05-10 13:20:00'),
  (46, 'BK202605184E8A61',  3, 'completed', '2026-05-18 09:45:00'),
  (47, 'BK20260601C35F07', 21, 'completed', '2026-06-01 20:15:00'),
  (48, 'BK20260620F8126B', 22, 'completed', '2026-06-20 11:00:00'),
  (49, 'BK202607052AD9C4', 23, 'completed', '2026-07-05 14:35:00'),
  (50, 'BK20260712B6E031',  9, 'completed', '2026-07-12 10:05:00'),
  (51, 'BK2026072571C8AE', 25, 'completed', '2026-07-25 18:20:00'),
  (52, 'BK20260803E52B16', 26, 'completed', '2026-08-03 09:10:00'),
  (53, 'BK202608159F43D0', 14, 'completed', '2026-08-15 16:45:00'),
  (54, 'BK20260828C0A7E5', 27, 'cancelled', '2026-08-28 12:00:00'),
  (55, 'BK2026090236D9B2', 27, 'completed', '2026-09-02 08:25:00'),
  (56, 'BK20260910A18F4C', 28, 'completed', '2026-09-10 21:30:00'),
  (57, 'BK20260920D7C265', 29, 'completed', '2026-09-20 10:50:00'),
  (58, 'BK202609245B0E93', 12, 'completed', '2026-09-24 19:00:00'),
  (59, 'BK20260930E9A41F', 30, 'completed', '2026-09-30 13:15:00'),
  (60, 'BK2026100584D6B0', 13, 'cancelled', '2026-10-05 09:40:00'),
  (61, 'BK20261010C2F739', 25, 'completed', '2026-10-10 17:05:00'),
  (62, 'BK202610186A1D5E', 15, 'completed', '2026-10-18 11:25:00'),
  (63, 'BK20261102F03B8A', 10, 'completed', '2026-11-02 14:00:00'),
  (64, 'BK20261115B7E6C2', 20, 'completed', '2026-11-15 10:30:00'),
  (65, 'BK202601085C2F9D',  9, 'completed', '2026-01-08 09:15:00'),
  (66, 'BK20260112D4A06E',  3, 'completed', '2026-01-12 20:40:00'),
  (67, 'BK20260214A9E35B',  6, 'completed', '2026-02-14 12:30:00'),
  (68, 'BK2026022017C8F4', 22, 'completed', '2026-02-20 16:10:00'),
  (69, 'BK20261201E8D04A', 17, 'confirmed', '2026-12-01 10:20:00'),
  (70, 'BK2026120263B7F1', 21, 'confirmed', '2026-12-02 19:45:00'),
  (71, 'BK20261203A52E9C', 23, 'confirmed', '2026-12-03 08:55:00'),
  (72, 'BK20261204C9F16D', 20, 'confirmed', '2026-12-04 13:30:00'),
  (73, 'BK202612053E8B07',  4, 'confirmed', '2026-12-05 10:00:00'),
  (74, 'BK20261206F71C4A', 29, 'confirmed', '2026-12-06 21:10:00'),
  (75, 'BK2026120748D2E5',  5, 'confirmed', '2026-12-07 15:25:00'),
  (76, 'BK20261208B03F96', 26, 'confirmed', '2026-12-08 11:45:00'),
  (77, 'BK20261209D6A1C3', 28, 'confirmed', '2026-12-09 09:05:00'),
  (78, 'BK2026121027E9B8', 30, 'confirmed', '2026-12-10 20:00:00'),
  (79, 'BK20261211A4C05F', 19, 'confirmed', '2026-12-11 14:50:00'),
  (80, 'BK20261212E1F87D',  7, 'cancelled', '2026-12-12 18:30:00'),
  (81, 'BK2026121259B3C0', 22, 'confirmed', '2026-12-12 21:15:00'),
  (82, 'BK20261213C8D26A', 18, 'confirmed', '2026-12-13 10:40:00'),
  (83, 'BK20261214F2A95E', 27, 'confirmed', '2026-12-14 09:30:00'),
  (84, 'BK202612147E3C1B', 25, 'confirmed', '2026-12-14 11:00:00');

-- Travelers of each booking.
INSERT INTO booking_travelers (booking_id, traveler_id) VALUES
  ( 1,  1), ( 1,  2),
  ( 2, 13), ( 2, 14),
  ( 3, 15),
  ( 4,  5), ( 4,  6), ( 4,  7),
  ( 5,  9), ( 5, 10),
  ( 6,  3), ( 6,  4),
  ( 7, 20), ( 7, 22),
  ( 8,  3), ( 8,  4),
  ( 9,  1),
  (10, 11), (10, 24),
  (11, 12),
  (12, 16),
  (13, 18), (13, 19),
  (14,  1), (14,  2),
  (15, 17),
  (16, 21),
  (17,  8),
  (18, 13), (18, 14),
  (19,  8),
  (20,  5), (20,  6), (20,  7),
  (21, 15),
  (22, 20), (22, 22),
  (23,  9), (23, 10),
  (24, 18), (24, 19),
  (25, 16),
  (26, 11), (26, 24), (26, 23),
  (27, 12),
  (28, 17),
  (29,  3), (29,  4),
  (30,  1), (30,  2),
  (31, 13), (31, 14),
  (32, 21),
  (33, 18), (33, 19),
  (34,  5), (34,  6), (34,  7),
  (35, 15),
  (36, 20), (36, 22),
  (37,  8),
  (38, 11), (38, 24),
  (39,  9), (39, 10),
  (40,  1), (40,  2),
  (41, 25), (41, 26),
  (42, 37),
  (43, 27),
  (44, 28), (44, 29), (44, 30),
  (45, 31),
  (46,  3), (46,  4),
  (47, 32), (47, 33),
  (48, 34), (48, 35),
  (49, 36),
  (50, 13), (50, 14),
  (51, 38), (51, 39),
  (52, 40), (52, 46),
  (53, 20), (53, 22),
  (54, 41),
  (55, 41),
  (56, 42),
  (57, 43),
  (58, 17),
  (59, 44), (59, 45),
  (60, 18), (60, 19),
  (61, 38), (61, 39),
  (62, 21),
  (63, 15),
  (64, 31),
  (65, 13), (65, 14),
  (66,  3), (66,  4),
  (67,  9), (67, 10),
  (68, 34), (68, 35),
  (69, 25), (69, 26),
  (70, 32), (70, 33),
  (71, 36),
  (72, 31),
  (73,  5), (73,  6), (73,  7),
  (74, 43),
  (75,  8),
  (76, 40), (76, 46),
  (77, 42),
  (78, 44), (78, 45),
  (79, 28), (79, 29), (79, 30),
  (80, 11), (80, 24),
  (81, 34), (81, 35),
  (82, 27),
  (83, 41),
  (84, 38), (84, 39);

-- Flight items: passengers = travelers in the booking; subtotal = fare x passengers.
-- The rows come from a VALUES table constructor joined to flights and the traveler count.
INSERT INTO flight_bookings (booking_id, flight_id, num_passengers, subtotal)
SELECT x.booking_id, x.flight_id, t.people, f.price * t.people
  FROM (VALUES
          ROW( 1,  1), ROW( 1,  2),
          ROW( 4,  3), ROW( 4,  4),
          ROW( 5,  3), ROW( 5,  4),
          ROW( 7,  5),
          ROW( 9,  6),
          ROW(10,  7), ROW(10,  8),
          ROW(11,  9),
          ROW(12,  9),
          ROW(14, 10), ROW(14, 11),
          ROW(15, 12),
          ROW(17, 13),
          ROW(18, 12),
          ROW(19, 13),
          ROW(20, 14), ROW(20, 15),
          ROW(23, 16),
          ROW(24, 16),
          ROW(25, 17),
          ROW(26, 17),
          ROW(28, 18),
          ROW(29, 18),
          ROW(31, 19),
          ROW(34, 20),
          ROW(36, 21), ROW(36, 33),
          ROW(37, 25),
          ROW(38, 26), ROW(38, 36),
          ROW(39, 24),
          ROW(40, 27),
          ROW(41, 43), ROW(41, 44),
          ROW(43, 41), ROW(43, 42),
          ROW(45, 49), ROW(45, 50),
          ROW(47, 45), ROW(47, 46),
          ROW(49, 47), ROW(49, 48),
          ROW(52, 53),
          ROW(57, 56),
          ROW(59, 54),
          ROW(61, 55),
          ROW(65, 51), ROW(65, 52)
       ) AS x (booking_id, flight_id)
  JOIN flights f ON f.flight_id = x.flight_id
  JOIN (SELECT booking_id, COUNT(*) AS people FROM booking_travelers GROUP BY booking_id) t
    ON t.booking_id = x.booking_id
 ORDER BY x.booking_id, x.flight_id;

-- Flight items of the December bookings, found by flight number and departure time.
INSERT INTO flight_bookings (booking_id, flight_id, num_passengers, subtotal)
SELECT x.booking_id, f.flight_id, t.people, f.price * t.people
  FROM (VALUES
          ROW(69, 'ID6640', '2026-12-25 07:00:00'), ROW(69, 'ID6641', '2026-12-30 10:00:00'),
          ROW(70, 'CX776',  '2026-12-28 15:05:00'), ROW(70, 'CX777',  '2027-01-02 09:10:00'),
          ROW(71, 'ID6870', '2026-12-19 06:20:00'), ROW(71, 'ID6871', '2026-12-24 10:00:00'),
          ROW(72, 'QG712',  '2026-12-19 08:15:00'), ROW(72, 'QG713',  '2026-12-22 11:00:00'),
          ROW(75, 'GA888',  '2027-01-08 23:00:00'), ROW(75, 'GA889',  '2027-01-15 10:45:00'),
          ROW(76, 'GA880',  '2026-12-27 22:40:00'), ROW(76, 'GA881',  '2027-01-02 11:30:00')
       ) AS x (booking_id, flight_no, depart_time)
  JOIN flights f ON f.flight_no = x.flight_no AND f.depart_time = x.depart_time
  JOIN (SELECT booking_id, COUNT(*) AS people FROM booking_travelers GROUP BY booking_id) t
    ON t.booking_id = x.booking_id
 ORDER BY x.booking_id, f.depart_time;

-- Hotel items: subtotal = price per night x nights x rooms.
INSERT INTO hotel_bookings (booking_id, room_type_id, check_in, check_out, num_rooms, subtotal)
SELECT x.booking_id, x.room_type_id, x.check_in, x.check_out, x.num_rooms,
       rt.price_per_night * DATEDIFF(x.check_out, x.check_in) * x.num_rooms
  FROM (VALUES
          ROW( 1,  2, '2026-01-08', '2026-01-15', 1),
          ROW( 2, 26, '2026-01-20', '2026-01-22', 1),
          ROW( 3, 12, '2026-02-05', '2026-02-07', 1),
          ROW( 5,  8, '2026-02-12', '2026-02-16', 1),
          ROW( 9, 11, '2026-03-20', '2026-03-21', 1),
          ROW(11,  6, '2026-04-24', '2026-04-28', 1),
          ROW(13, 27, '2026-05-02', '2026-05-04', 1),
          ROW(14,  4, '2026-05-14', '2026-05-20', 1),
          ROW(16, 16, '2026-05-22', '2026-05-25', 1),
          ROW(17, 28, '2026-06-26', '2026-06-28', 1),
          ROW(18, 19, '2026-06-18', '2026-06-19', 1),
          ROW(19, 28, '2026-06-26', '2026-06-28', 1),
          ROW(20, 10, '2026-07-02', '2026-07-08', 1),
          ROW(21, 12, '2026-07-10', '2026-07-12', 1),
          ROW(22,  2, '2026-07-15', '2026-07-19', 1),
          ROW(26, 17, '2026-08-20', '2026-08-21', 1),
          ROW(27, 25, '2026-08-22', '2026-08-24', 1),
          ROW(28,  1, '2026-09-10', '2026-09-14', 1),
          ROW(29,  1, '2026-09-10', '2026-09-15', 1),
          ROW(30, 13, '2026-09-18', '2026-09-21', 1),
          ROW(31,  7, '2026-10-22', '2026-10-24', 1),
          ROW(34,  5, '2026-11-05', '2026-11-10', 1),
          ROW(36,  2, '2026-12-17', '2026-12-20', 1),
          ROW(39,  9, '2026-12-18', '2026-12-19', 1),
          ROW(40, 18, '2026-12-20', '2026-12-21', 1),
          ROW(42, 55, '2026-03-20', '2026-03-24', 1),
          ROW(43, 31, '2026-05-13', '2026-05-14', 1),
          ROW(45, 58, '2026-06-07', '2026-06-08', 1),
          ROW(46, 59, '2026-06-04', '2026-06-05', 1),
          ROW(47, 37, '2026-07-19', '2026-07-20', 1),
          ROW(48, 38, '2026-07-24', '2026-07-27', 1),
          ROW(50, 39, '2026-08-16', '2026-08-18', 1),
          ROW(51, 40, '2026-08-20', '2026-08-24', 1),
          ROW(52, 46, '2026-09-03', '2026-09-06', 1),
          ROW(53, 55, '2026-09-17', '2026-09-18', 1),
          ROW(54, 42, '2026-09-25', '2026-09-27', 1),
          ROW(55, 43, '2026-09-25', '2026-09-28', 1),
          ROW(56, 44, '2026-09-14', '2026-09-16', 1),
          ROW(59, 49, '2026-10-15', '2026-10-19', 1),
          ROW(60, 50, '2026-10-20', '2026-10-23', 1),
          ROW(61, 54, '2026-11-06', '2026-11-10', 1),
          ROW(62, 51, '2026-11-02', '2026-11-06', 1),
          ROW(63, 52, '2026-11-20', '2026-11-23', 1),
          ROW(64, 56, '2026-11-25', '2026-11-27', 1),
          ROW(67, 32, '2026-03-05', '2026-03-08', 1),
          ROW(68, 37, '2026-03-12', '2026-03-15', 1),
          ROW(69, 32, '2026-12-29', '2026-12-30', 1),
          ROW(70, 38, '2027-01-01', '2027-01-02', 1),
          ROW(71, 39, '2026-12-23', '2026-12-24', 1),
          ROW(72, 58, '2026-12-21', '2026-12-22', 1),
          ROW(73, 57, '2026-12-17', '2026-12-18', 1),
          ROW(75, 34, '2027-01-14', '2027-01-15', 1),
          ROW(77, 45, '2026-12-24', '2026-12-27', 1),
          ROW(78, 47, '2026-12-30', '2027-01-02', 1),
          ROW(79, 59, '2026-12-18', '2026-12-19', 2),
          ROW(81, 53, '2026-12-26', '2026-12-31', 1),
          ROW(83, 43, '2026-12-20', '2026-12-23', 1)
       ) AS x (booking_id, room_type_id, check_in, check_out, num_rooms)
  JOIN room_types rt ON rt.room_type_id = x.room_type_id
 ORDER BY x.booking_id;

-- Package items: people = travelers in the booking; subtotal = price per person x people.
INSERT INTO package_bookings (booking_id, schedule_id, num_people, subtotal)
SELECT x.booking_id, x.schedule_id, t.people, p.base_price * t.people
  FROM (VALUES
          ROW( 4,  4),
          ROW( 6,  1),
          ROW( 7, 10),
          ROW( 8,  1),
          ROW( 9,  7),
          ROW(10, 16),
          ROW(15, 13),
          ROW(18, 13),
          ROW(23, 22),
          ROW(24, 22),
          ROW(25, 19),
          ROW(26, 19),
          ROW(31,  5),
          ROW(32, 20),
          ROW(33, 11),
          ROW(35,  8),
          ROW(36,  3),
          ROW(38, 18),
          ROW(39,  6),
          ROW(40, 15),
          ROW(41, 26),
          ROW(43, 25),
          ROW(44, 25),
          ROW(45, 29),
          ROW(46, 29),
          ROW(47, 27),
          ROW(49, 28),
          ROW(50, 28),
          ROW(53, 30),
          ROW(57, 31),
          ROW(58, 31),
          ROW(65, 32),
          ROW(66, 32),
          ROW(69, 33),
          ROW(70, 37),
          ROW(71, 39),
          ROW(72, 41),
          ROW(73, 43),
          ROW(74, 45),
          ROW(75, 35),
          ROW(76, 47),
          ROW(79, 41),
          ROW(80, 39),
          ROW(82, 48),
          ROW(84, 38)
       ) AS x (booking_id, schedule_id)
  JOIN package_schedules s ON s.schedule_id = x.schedule_id
  JOIN tour_packages p     ON p.package_id = s.package_id
  JOIN (SELECT booking_id, COUNT(*) AS people FROM booking_travelers GROUP BY booking_id) t
    ON t.booking_id = x.booking_id
 ORDER BY x.booking_id;

-- Booking total = sum of the item subtotals of the three item tables.
UPDATE bookings b
   SET b.total_amount =
         (SELECT COALESCE(SUM(subtotal), 0) FROM flight_bookings  WHERE booking_id = b.booking_id)
       + (SELECT COALESCE(SUM(subtotal), 0) FROM hotel_bookings   WHERE booking_id = b.booking_id)
       + (SELECT COALESCE(SUM(subtotal), 0) FROM package_bookings WHERE booking_id = b.booking_id);

-- 86 payments; the amount is copied from the booking total.
INSERT INTO payments (booking_id, amount, method, status, paid_at)
SELECT x.booking_id, b.total_amount, x.method, x.status, x.paid_at
  FROM (VALUES
          ROW( 1, 'card',     'success', '2026-01-03 10:20:00'),
          ROW( 2, 'ewallet',  'success', '2026-01-10 14:34:00'),
          ROW( 3, 'card',     'failed',  '2026-01-22 09:10:00'),
          ROW( 4, 'transfer', 'success', '2026-02-02 19:52:00'),
          ROW( 5, 'card',     'failed',  '2026-02-05 11:03:00'),
          ROW( 5, 'ewallet',  'success', '2026-02-05 11:06:00'),
          ROW( 6, 'card',     'success', '2026-02-20 08:30:00'),
          ROW( 7, 'card',     'success', '2026-03-01 13:15:00'),
          ROW( 8, 'ewallet',  'success', '2026-03-02 09:04:00'),
          ROW( 9, 'transfer', 'success', '2026-03-10 20:12:00'),
          ROW(10, 'card',     'success', '2026-03-25 15:50:00'),
          ROW(11, 'ewallet',  'success', '2026-04-06 10:33:00'),
          ROW(13, 'card',     'success', '2026-04-28 12:05:00'),
          ROW(14, 'card',     'success', '2026-05-02 09:36:00'),
          ROW(15, 'ewallet',  'success', '2026-05-08 21:14:00'),
          ROW(16, 'card',     'success', '2026-05-15 14:03:00'),
          ROW(17, 'card',     'failed',  '2026-05-27 18:50:00'),
          ROW(18, 'card',     'failed',  '2026-06-03 10:04:00'),
          ROW(18, 'transfer', 'success', '2026-06-03 10:15:00'),
          ROW(19, 'ewallet',  'success', '2026-06-05 08:33:00'),
          ROW(20, 'transfer', 'success', '2026-06-14 19:20:00'),
          ROW(21, 'ewallet',  'success', '2026-06-22 12:18:00'),
          ROW(22, 'card',     'success', '2026-07-03 11:45:00'),
          ROW(23, 'card',     'success', '2026-07-09 16:05:00'),
          ROW(24, 'transfer', 'success', '2026-07-18 09:40:00'),
          ROW(25, 'ewallet',  'success', '2026-07-29 20:33:00'),
          ROW(26, 'card',     'success', '2026-08-04 10:16:00'),
          ROW(27, 'ewallet',  'success', '2026-08-12 13:34:00'),
          ROW(28, 'card',     'failed',  '2026-08-19 18:04:00'),
          ROW(29, 'card',     'success', '2026-08-25 09:50:00'),
          ROW(30, 'card',     'success', '2026-09-02 21:06:00'),
          ROW(31, 'transfer', 'success', '2026-09-08 10:45:00'),
          ROW(33, 'card',     'success', '2026-09-26 11:04:00'),
          ROW(34, 'card',     'failed',  '2026-10-03 19:34:00'),
          ROW(34, 'card',     'success', '2026-10-03 19:37:00'),
          ROW(35, 'ewallet',  'success', '2026-10-08 08:53:00'),
          ROW(36, 'card',     'success', '2026-10-12 14:26:00'),
          ROW(37, 'ewallet',  'success', '2026-10-14 10:03:00'),
          ROW(38, 'card',     'success', '2026-11-03 09:20:00'),
          ROW(39, 'ewallet',  'success', '2026-11-10 20:44:00'),
          ROW(40, 'card',     'success', '2026-11-20 13:05:00'),
          ROW(41, 'card',     'success', '2026-03-02 10:16:00'),
          ROW(42, 'card',     'success', '2026-03-12 15:44:00'),
          ROW(43, 'ewallet',  'success', '2026-04-20 19:08:00'),
          ROW(44, 'card',     'failed',  '2026-04-28 08:34:00'),
          ROW(45, 'transfer', 'success', '2026-05-10 13:41:00'),
          ROW(46, 'card',     'success', '2026-05-18 09:49:00'),
          ROW(47, 'card',     'failed',  '2026-06-01 20:18:00'),
          ROW(47, 'ewallet',  'success', '2026-06-01 20:22:00'),
          ROW(48, 'card',     'success', '2026-06-20 11:04:00'),
          ROW(49, 'ewallet',  'success', '2026-07-05 14:38:00'),
          ROW(50, 'transfer', 'success', '2026-07-12 10:26:00'),
          ROW(51, 'card',     'success', '2026-07-25 18:24:00'),
          ROW(52, 'card',     'success', '2026-08-03 09:14:00'),
          ROW(53, 'ewallet',  'success', '2026-08-15 16:48:00'),
          ROW(55, 'ewallet',  'success', '2026-09-02 08:28:00'),
          ROW(56, 'card',     'success', '2026-09-10 21:34:00'),
          ROW(57, 'ewallet',  'success', '2026-09-20 10:53:00'),
          ROW(58, 'card',     'success', '2026-09-24 19:03:00'),
          ROW(59, 'transfer', 'success', '2026-09-30 13:37:00'),
          ROW(60, 'card',     'success', '2026-10-05 09:44:00'),
          ROW(61, 'card',     'success', '2026-10-10 17:09:00'),
          ROW(62, 'ewallet',  'success', '2026-10-18 11:28:00'),
          ROW(63, 'card',     'success', '2026-11-02 14:04:00'),
          ROW(64, 'card',     'success', '2026-11-15 10:34:00'),
          ROW(65, 'card',     'success', '2026-01-08 09:19:00'),
          ROW(66, 'ewallet',  'success', '2026-01-12 20:43:00'),
          ROW(67, 'card',     'success', '2026-02-14 12:34:00'),
          ROW(68, 'card',     'success', '2026-02-20 16:14:00'),
          ROW(69, 'card',     'success', '2026-12-01 10:25:00'),
          ROW(70, 'ewallet',  'success', '2026-12-02 19:48:00'),
          ROW(71, 'card',     'success', '2026-12-03 08:59:00'),
          ROW(72, 'transfer', 'success', '2026-12-04 13:52:00'),
          ROW(73, 'card',     'failed',  '2026-12-05 10:04:00'),
          ROW(73, 'transfer', 'success', '2026-12-05 10:21:00'),
          ROW(74, 'ewallet',  'success', '2026-12-06 21:13:00'),
          ROW(75, 'card',     'success', '2026-12-07 15:29:00'),
          ROW(76, 'card',     'success', '2026-12-08 11:50:00'),
          ROW(77, 'card',     'success', '2026-12-09 09:09:00'),
          ROW(78, 'ewallet',  'success', '2026-12-10 20:03:00'),
          ROW(79, 'transfer', 'success', '2026-12-11 15:12:00'),
          ROW(80, 'card',     'failed',  '2026-12-12 18:34:00'),
          ROW(81, 'card',     'success', '2026-12-12 21:19:00'),
          ROW(82, 'ewallet',  'success', '2026-12-13 10:43:00'),
          ROW(83, 'ewallet',  'success', '2026-12-14 09:33:00'),
          ROW(84, 'card',     'success', '2026-12-14 11:04:00')
       ) AS x (booking_id, method, status, paid_at)
  JOIN bookings b ON b.booking_id = x.booking_id
 ORDER BY x.paid_at;

-- 21 reviews, each by a customer who completed a trip with the package.
INSERT INTO reviews (user_id, package_id, rating, comment, created_at) VALUES
  ( 4, 2, 5, 'Great family trip. The guide in Ubud was very patient with our son.',        '2026-02-18 20:10:00'),
  (14, 4, 4, 'Well organised. Sentosa was the highlight; the hotel was a bit far from the MRT.', '2026-03-10 09:30:00'),
  ( 3, 1, 5, 'Mount Fuji was clear and beautiful. Worth every rupiah.',                    '2026-03-26 19:45:00'),
  ( 7, 6, 4, 'The palaces and Nami Island were lovely. Day 4 felt rushed.',                '2026-04-10 21:00:00'),
  (12, 5, 4, 'The cooking class was the best part. Very hot weather though.',              '2026-06-24 08:15:00'),
  ( 9, 5, 3, 'Good food, but the floating market was too crowded.',                       '2026-06-25 12:40:00'),
  (13, 8, 5, 'Perfect honeymoon. The Blue Mountains trip was amazing.',                    '2026-08-15 10:00:00'),
  (11, 7, 4, 'Short but fun weekend. Batu Caves has a lot of stairs!',                     '2026-08-25 17:20:00'),
  ( 7, 7, 3, 'OK for a weekend. The hotel breakfast could be better.',                     '2026-08-26 22:05:00'),
  ( 9, 16, 4, 'Tokyo in winter is lovely. The illuminations in Roppongi were a nice surprise.', '2026-01-29 20:15:00'),
  ( 3, 16, 5, 'Our second trip with TravelGo, and everything ran on time again.',          '2026-01-30 11:30:00'),
  (17, 10, 5, 'Kyoto was magical. Fushimi Inari early in the morning had almost no crowds.', '2026-04-09 20:30:00'),
  (18,  9, 5, 'Snorkelling with turtles at Gili Trawangan was the highlight of my year.',  '2026-05-20 09:15:00'),
  ( 3, 13, 5, 'Very well organised. The guide made sure my mother was comfortable all the way.', '2026-06-09 12:05:00'),
  (20, 13, 4, 'Bromo at sunrise is unforgettable. The 3 a.m. jeep ride is cold, bring a jacket.', '2026-06-10 18:40:00'),
  (21, 11, 4, 'Victoria Peak at night was beautiful. Lots of walking, so wear good shoes.', '2026-07-22 21:00:00'),
  (23, 12, 5, 'Seeing Komodo dragons up close and the view from Padar were worth the trip.', '2026-08-19 08:30:00'),
  ( 9, 12, 4, 'Amazing scenery. The boat cabin was small but clean.',                      '2026-08-20 19:20:00'),
  (14, 14, 3, 'Nice islands, but the speedboat was late on the way back.',                 '2026-09-22 10:10:00'),
  (29, 15, 5, 'Kelingking Beach looks even better in person. Great value for three days.', '2026-10-13 16:45:00'),
  (12, 15, 4, 'Beautiful cliffs and clear water. The roads on Nusa Penida are bumpy.',     '2026-10-14 09:00:00');

-- Free seats = total seats - passengers of bookings that are not cancelled.
UPDATE flights f
   SET f.available_seats = f.total_seats - (
         SELECT COALESCE(SUM(fb.num_passengers), 0)
           FROM flight_bookings fb
           JOIN bookings b ON b.booking_id = fb.booking_id
          WHERE fb.flight_id = f.flight_id AND b.status <> 'cancelled');

-- Free slots = total slots - people of bookings that are not cancelled.
UPDATE package_schedules s
   SET s.available_slots = s.total_slots - (
         SELECT COALESCE(SUM(pb.num_people), 0)
           FROM package_bookings pb
           JOIN bookings b ON b.booking_id = pb.booking_id
          WHERE pb.schedule_id = s.schedule_id AND b.status <> 'cancelled');

-- Cover images.
UPDATE destinations SET image_url = CONCAT('/static/images/', CASE destination_id
  WHEN  1 THEN 'dest-01-jakarta.jpg'
  WHEN  2 THEN 'dest-02-tokyo.jpg'
  WHEN  3 THEN 'dest-03-bali.jpg'
  WHEN  4 THEN 'dest-04-yogyakarta.jpg'
  WHEN  5 THEN 'dest-05-surabaya.jpg'
  WHEN  6 THEN 'dest-06-singapore.jpg'
  WHEN  7 THEN 'dest-07-kuala-lumpur.jpg'
  WHEN  8 THEN 'dest-08-bangkok.jpg'
  WHEN  9 THEN 'dest-09-seoul.jpg'
  WHEN 10 THEN 'dest-10-sydney.jpg'
  WHEN 11 THEN 'dest-11-lombok.jpg'
  WHEN 12 THEN 'dest-12-osaka.jpg'
  WHEN 13 THEN 'dest-13-hong-kong.jpg'
  WHEN 14 THEN 'dest-14-labuan-bajo.jpg'
END);

UPDATE hotels SET image_url = CONCAT('/static/images/', CASE hotel_id
  WHEN  1 THEN 'hotel-01-shinjuku-grand.jpg'
  WHEN  2 THEN 'hotel-02-asakusa-riverside.jpg'
  WHEN  3 THEN 'hotel-03-ubud-jungle-retreat.jpg'
  WHEN  4 THEN 'hotel-04-kuta-beach.jpg'
  WHEN  5 THEN 'hotel-05-malioboro-heritage.jpg'
  WHEN  6 THEN 'hotel-06-marina-bay-view.jpg'
  WHEN  7 THEN 'hotel-07-bukit-bintang-suites.jpg'
  WHEN  8 THEN 'hotel-08-sukhumvit-central.jpg'
  WHEN  9 THEN 'hotel-09-myeongdong-plaza.jpg'
  WHEN 10 THEN 'hotel-10-darling-harbour.jpg'
  WHEN 11 THEN 'hotel-11-thamrin-city.jpg'
  WHEN 12 THEN 'hotel-12-surabaya-grand.jpg'
  WHEN 13 THEN 'hotel-13-senggigi-bay-villas.jpg'
  WHEN 14 THEN 'hotel-14-namba-garden.jpg'
  WHEN 15 THEN 'hotel-15-harbour-lights.jpg'
  WHEN 16 THEN 'hotel-16-komodo-bay-resort.jpg'
  WHEN 17 THEN 'hotel-17-prawirotaman-boutique.jpg'
  WHEN 18 THEN 'hotel-18-orchard-residence.jpg'
  WHEN 19 THEN 'hotel-19-klcc-skyline.jpg'
  WHEN 20 THEN 'hotel-20-chao-phraya-riverside.jpg'
  WHEN 21 THEN 'hotel-21-hongdae-stay.jpg'
  WHEN 22 THEN 'hotel-22-bondi-beach.jpg'
  WHEN 23 THEN 'hotel-23-sudirman-park.jpg'
  WHEN 24 THEN 'hotel-24-gubeng-business.jpg'
  WHEN 25 THEN 'hotel-25-kemang-garden.jpg'
  WHEN 26 THEN 'hotel-26-ancol-seaside.jpg'
  WHEN 27 THEN 'hotel-27-ginza-crown.jpg'
  WHEN 28 THEN 'hotel-28-shibuya-capsule.jpg'
  WHEN 29 THEN 'hotel-29-seminyak-sunset.jpg'
  WHEN 30 THEN 'hotel-30-nusa-dua-grand.jpg'
  WHEN 31 THEN 'hotel-31-sanur-bungalows.jpg'
  WHEN 32 THEN 'hotel-32-tugu-heritage.jpg'
  WHEN 33 THEN 'hotel-33-borobudur-hillside.jpg'
  WHEN 34 THEN 'hotel-34-tunjungan-plaza.jpg'
  WHEN 35 THEN 'hotel-35-juanda-airport.jpg'
  WHEN 36 THEN 'hotel-36-sentosa-beach.jpg'
  WHEN 37 THEN 'hotel-37-chinatown-heritage.jpg'
  WHEN 38 THEN 'hotel-38-petaling-street.jpg'
  WHEN 39 THEN 'hotel-39-bangsar-park.jpg'
  WHEN 40 THEN 'hotel-40-silom-garden.jpg'
  WHEN 41 THEN 'hotel-41-siam-square.jpg'
  WHEN 42 THEN 'hotel-42-gangnam-tower.jpg'
  WHEN 43 THEN 'hotel-43-insadong-hanok.jpg'
  WHEN 44 THEN 'hotel-44-circular-quay.jpg'
  WHEN 45 THEN 'hotel-45-surry-hills.jpg'
  WHEN 46 THEN 'hotel-46-kuta-lombok-surf.jpg'
  WHEN 47 THEN 'hotel-47-gili-beach-house.jpg'
  WHEN 48 THEN 'hotel-48-mataram-city.jpg'
  WHEN 49 THEN 'hotel-49-umeda-sky.jpg'
  WHEN 50 THEN 'hotel-50-shinsaibashi-boutique.jpg'
  WHEN 51 THEN 'hotel-51-osaka-bay.jpg'
  WHEN 52 THEN 'hotel-52-causeway-bay.jpg'
  WHEN 53 THEN 'hotel-53-central-peak.jpg'
  WHEN 54 THEN 'hotel-54-mong-kok-inn.jpg'
  WHEN 55 THEN 'hotel-55-labuan-bajo-harbour.jpg'
  WHEN 56 THEN 'hotel-56-pink-beach-lodge.jpg'
  WHEN 57 THEN 'hotel-57-flores-hilltop.jpg'
END);

UPDATE tour_packages SET image_url = CONCAT('/static/images/', CASE package_id
  WHEN 1 THEN 'pkg-01-tokyo-highlights.jpg'
  WHEN 2 THEN 'pkg-02-bali-culture-beaches.jpg'
  WHEN 3 THEN 'pkg-03-yogyakarta-temples.jpg'
  WHEN 4 THEN 'pkg-04-singapore-city-escape.jpg'
  WHEN 5 THEN 'pkg-05-bangkok-food-temples.jpg'
  WHEN 6 THEN 'pkg-06-seoul-seasons.jpg'
  WHEN 7 THEN 'pkg-07-kuala-lumpur-weekend.jpg'
  WHEN 8 THEN 'pkg-08-sydney-harbour-explorer.jpg'
  WHEN 9 THEN 'pkg-09-lombok-gili-islands.jpg'
  WHEN 10 THEN 'pkg-10-osaka-kyoto.jpg'
  WHEN 11 THEN 'pkg-11-hong-kong-city-lights.jpg'
  WHEN 12 THEN 'pkg-12-komodo-sailing.jpg'
  WHEN 13 THEN 'pkg-13-bromo-sunrise.jpg'
  WHEN 14 THEN 'pkg-14-thousand-islands.jpg'
  WHEN 15 THEN 'pkg-15-nusa-penida.jpg'
  WHEN 16 THEN 'pkg-16-tokyo-nights.jpg'
END);
