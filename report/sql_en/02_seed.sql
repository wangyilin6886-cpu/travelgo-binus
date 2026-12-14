-- =====================================================================
-- 02_seed.sql - sample data. Run after 01_schema.sql and before 04_triggers.sql
-- (the triggers would reject the historical bookings).
-- The timeline is built around the demonstration on 15 Dec 2026: bookings from Jan to Nov 2026,
-- future flights and departures after 16 Dec. Subtotals, totals, payment amounts and remaining stock
-- are computed by SQL. Demo logins: admin@travelgo.com / Admin@123, customers / Customer@123.
-- =====================================================================
USE travelgo;

SET SQL_SAFE_UPDATES = 0;

SET @admin_hash    = '$2b$12$wisP.AvF8ybFY8mCmHGJu.K/4tEJcRm9iQrj3MTrdj.E2uYE/.hZe';
SET @customer_hash = '$2b$12$8E46RA.5tFE48PmAuIP.u.IUfnhxGYIQ96m6F9slw7tW9ncm99KEK';

-- Users: 1 administrator and 15 customers. Both password hashes are bcrypt.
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
  (16, 'arif@example.com',    @customer_hash, 'Arif Setiawan',   '081765432109', 'customer', FALSE, '2026-06-01 15:25:00');

-- 10 destinations.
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
  (10, 'Sydney',       'Australia',   'SYD', 'The Opera House, the Harbour Bridge and beautiful beaches.');

-- 6 airlines.
INSERT INTO airlines (airline_id, name, code) VALUES
  (1, 'Garuda Indonesia',   'GA'),
  (2, 'Lion Air',           'JT'),
  (3, 'Indonesia AirAsia',  'QZ'),
  (4, 'Singapore Airlines', 'SQ'),
  (5, 'Japan Airlines',     'JL'),
  (6, 'Korean Air',         'KE');

-- 40 flights: past flights for the reports, future flights after 16 Dec 2026 for the demonstration.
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
  (40, 1, 'GA875',  2,  1, '2027-01-03 09:30', '2027-01-03 17:15', 6300000, 36);

-- 12 hotels.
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
  (12,  5, 'Surabaya Grand Hotel',     'Jl. Tunjungan, Surabaya',                 3, 'A classic hotel on Tunjungan Street.');

-- 30 room types.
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
  (30, 12, 'Family',          4, 1150000, 2);

-- 8 tour packages.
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
       6, 18500000);

-- 24 departures; each lasts exactly the package's duration.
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
  (24, 8, '2027-01-08', '2027-01-13', 10);

-- 24 travelers.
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
  (24, 'Wulan Hidayat',   'C3201237', '1993-04-18');

-- 40 bookings (24 completed, 8 confirmed, 8 cancelled); total_amount is computed below.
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
  (40, 'BK20261120B2E07D',  2, 'confirmed', '2026-11-20 13:00:00');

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
  (40,  1), (40,  2);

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
          ROW(40, 27)
       ) AS x (booking_id, flight_id)
  JOIN flights f ON f.flight_id = x.flight_id
  JOIN (SELECT booking_id, COUNT(*) AS people FROM booking_travelers GROUP BY booking_id) t
    ON t.booking_id = x.booking_id
 ORDER BY x.booking_id, x.flight_id;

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
          ROW(40, 18, '2026-12-20', '2026-12-21', 1)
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
          ROW(40, 15)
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

-- 41 payments; the amount is copied from the booking total.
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
          ROW(40, 'card',     'success', '2026-11-20 13:05:00')
       ) AS x (booking_id, method, status, paid_at)
  JOIN bookings b ON b.booking_id = x.booking_id
 ORDER BY x.paid_at;

-- 9 reviews, each by a customer who completed a trip with the package.
INSERT INTO reviews (user_id, package_id, rating, comment, created_at) VALUES
  ( 4, 2, 5, 'Great family trip. The guide in Ubud was very patient with our son.',        '2026-02-18 20:10:00'),
  (14, 4, 4, 'Well organised. Sentosa was the highlight; the hotel was a bit far from the MRT.', '2026-03-10 09:30:00'),
  ( 3, 1, 5, 'Mount Fuji was clear and beautiful. Worth every rupiah.',                    '2026-03-26 19:45:00'),
  ( 7, 6, 4, 'The palaces and Nami Island were lovely. Day 4 felt rushed.',                '2026-04-10 21:00:00'),
  (12, 5, 4, 'The cooking class was the best part. Very hot weather though.',              '2026-06-24 08:15:00'),
  ( 9, 5, 3, 'Good food, but the floating market was too crowded.',                       '2026-06-25 12:40:00'),
  (13, 8, 5, 'Perfect honeymoon. The Blue Mountains trip was amazing.',                    '2026-08-15 10:00:00'),
  (11, 7, 4, 'Short but fun weekend. Batu Caves has a lot of stairs!',                     '2026-08-25 17:20:00'),
  ( 7, 7, 3, 'OK for a weekend. The hotel breakfast could be better.',                     '2026-08-26 22:05:00');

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
END);
