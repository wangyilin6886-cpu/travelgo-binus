-- =====================================================================
-- 02_seed.sql —— TravelGo 测试数据
--
-- 作用：往 01_schema.sql 建好的空表里导入一套完整、前后一致的测试数据，
--       页面开发、接口测试、报表和演示都用它。
-- 执行时机：在 01_schema.sql 之后、04_triggers.sql 之前。
--   必须在触发器之前导入：触发器会拒绝已经起飞的航班、已经过去的入住日期，
--   而测试数据里有大量历史订单，有触发器时就插不进去了。
-- 必须在刚建好的空库上跑：下面写死了各表的编号（id），外键都按这些编号互相引用。
--   如果库里已经有数据，自增编号对不上，就会插错或报错。重跑 init_all.sql 即可。
--
-- 时间线按演示日 2026-12-15 设计：
--   历史：2026 年 1–11 月每月都有订单，报表才有 12 个月的数据；
--         completed（已完成）订单的行程都在 10 月 15 日前结束。
--   近期：10 月下旬到 11 月的航班和套餐出发日期，开发期间还能订。
--   未来：12 月 16 日以后的航班和出发日期，演示当天能订。
--   不放 pending（待付款）订单：建好 06_events.sql 后，超过 30 分钟没付款的订单会被事件自动取消。
--
-- 为了金额前后一致，下面这些数都不手写，而是让数据库按价格算：
--   明细的 subtotal（小计）、订单的 total_amount（总额）、付款的 amount（金额）。
--   剩余座位和剩余名额也不手写，脚本最后按订单统一重算。
--
-- 数据量：用户 16、目的地 10、航空公司 6、航班 40、酒店 12、房型 30、套餐 8、出发日期 24、
--         旅客 24、订单 40（24 completed、8 confirmed、8 cancelled）、付款 41、评价 9。
-- 图片：目的地、酒店、套餐的封面图地址在文件最后一节设置。
-- =====================================================================

USE travelgo;

-- Workbench 默认开着「安全更新模式」，不允许没有主键条件的 UPDATE。
-- 脚本最后几条 UPDATE 要改整张表，所以先在当前会话里关掉（只影响这次连接）。
SET SQL_SAFE_UPDATES = 0;


-- =====================================================================
-- 用户：1 个管理员 + 15 个客户
-- =====================================================================

-- 两个密码的 bcrypt 哈希先存进变量，下面每行直接用变量，不用重复写一长串。
-- 管理员密码 Admin@123，所有客户的密码都是 Customer@123。
SET @admin_hash    = '$2b$12$wisP.AvF8ybFY8mCmHGJu.K/4tEJcRm9iQrj3MTrdj.E2uYE/.hZe';
SET @customer_hash = '$2b$12$8E46RA.5tFE48PmAuIP.u.IUfnhxGYIQ96m6F9slw7tW9ncm99KEK';

-- 每行依次是：编号、邮箱、密码哈希、姓名、电话、角色、是否启用、注册时间。
-- 注册时间都早于这个用户的第一个订单。
INSERT INTO users (user_id, email, password_hash, full_name, phone, role, is_active, created_at) VALUES
  ( 1, 'admin@travelgo.com',  @admin_hash,    'TravelGo Admin',  NULL,           'admin',    TRUE,  '2025-12-01 09:00:00'),  -- 管理员账号
  ( 2, 'andi@example.com',    @customer_hash, 'Andi Wijaya',     '081234567890', 'customer', TRUE,  '2025-12-15 10:00:00'),  -- 开发和演示用的客户账号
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
  (16, 'arif@example.com',    @customer_hash, 'Arif Setiawan',   '081765432109', 'customer', FALSE, '2026-06-01 15:25:00');  -- 已停用、没有订单：测试停用后不能登录
-- 注意：接口测试会注册 dewi@example.com，所以这里不能有这个邮箱。


-- =====================================================================
-- 目的地 10 个、航空公司 6 家
-- =====================================================================

-- 每行依次是：编号、城市、国家、机场代码、介绍。图片地址不填（NULL），前端显示占位图。
-- 编号 1 = 雅加达、2 = 东京，和开发文档里的请求示例一致（origin_id=1&dest_id=2 就是雅加达飞东京）。
INSERT INTO destinations (destination_id, city, country, airport_code, description) VALUES
  ( 1, 'Jakarta',      'Indonesia',   'CGK', 'The capital of Indonesia: Kota Tua, the National Monument and endless street food.'),
  ( 2, 'Tokyo',        'Japan',       'NRT', 'Neon streets, quiet temples and the best train system in the world.'),
  ( 3, 'Bali',         'Indonesia',   'DPS', 'Beaches, rice terraces and Hindu temples on the Island of the Gods.'),
  ( 4, 'Yogyakarta',   'Indonesia',   'YIA', 'Gateway to Borobudur and Prambanan, and the heart of Javanese culture.'),
  ( 5, 'Surabaya',     'Indonesia',   'SUB', 'The busy port city of East Java, famous for its heroes and its food.'),   -- 有航班和酒店在用，报告 Q11 用它演示「删除被拒」
  ( 6, 'Singapore',    'Singapore',   'SIN', 'A garden city with world-class food, shopping and attractions.'),
  ( 7, 'Kuala Lumpur', 'Malaysia',    'KUL', 'Twin towers, colonial buildings and great Malaysian food.'),
  ( 8, 'Bangkok',      'Thailand',    'BKK', 'Golden temples, floating markets and famous street food.'),
  ( 9, 'Seoul',        'South Korea', 'ICN', 'Royal palaces, K-culture and four distinct seasons.'),
  (10, 'Sydney',       'Australia',   'SYD', 'The Opera House, the Harbour Bridge and beautiful beaches.');

-- 每行依次是：编号、全称、二字码。
INSERT INTO airlines (airline_id, name, code) VALUES
  (1, 'Garuda Indonesia',   'GA'),
  (2, 'Lion Air',           'JT'),
  (3, 'Indonesia AirAsia',  'QZ'),
  (4, 'Singapore Airlines', 'SQ'),
  (5, 'Japan Airlines',     'JL'),
  (6, 'Korean Air',         'KE');


-- =====================================================================
-- 航班 40 班：1–20 是历史航班（2026 年 1–11 月），21–40 在 12 月 16 日以后
-- =====================================================================

-- 每行依次是：编号、航空公司、航班号、出发城市、到达城市、起飞时间、到达时间、每人票价、总座位数。
-- 时间一律是雅加达时间 WIB。例如东京当地 17:30 到达，存成 15:30（东京比雅加达快 2 小时）。
-- 座位数故意设得比真飞机小，航班满座率报表才看得出差别。
-- 23、29 两班只有 4 个座位，用来演示超卖保护（5 人订 4 座被拒）。
-- available_seats（剩余座位）这里不写，先用默认值 0，脚本最后按订单重算。
INSERT INTO flights (flight_id, airline_id, flight_no, origin_id, dest_id, depart_time, arrive_time, price, total_seats) VALUES
  -- 历史航班（2026 年 1–11 月）
  ( 1, 1, 'GA874',  1,  2, '2026-01-08 08:00', '2026-01-08 15:30', 6500000, 36),  -- 雅加达 → 东京
  ( 2, 1, 'GA875',  2,  1, '2026-01-15 09:30', '2026-01-15 17:15', 6300000, 36),  -- 东京 → 雅加达
  ( 3, 3, 'QZ7510', 1,  3, '2026-02-12 06:00', '2026-02-12 07:50', 1050000, 24),  -- 雅加达 → 巴厘岛
  ( 4, 3, 'QZ7511', 3,  1, '2026-02-16 08:30', '2026-02-16 10:20', 1000000, 24),  -- 巴厘岛 → 雅加达
  ( 5, 4, 'SQ957',  1,  6, '2026-03-05 08:45', '2026-03-05 10:30', 2300000, 30),  -- 雅加达 → 新加坡
  ( 6, 2, 'JT562',  1,  4, '2026-03-20 07:00', '2026-03-20 08:10',  750000, 24),  -- 雅加达 → 日惹
  ( 7, 6, 'KE628',  1,  9, '2026-04-02 22:50', '2026-04-03 05:50', 6800000, 36),  -- 雅加达 → 首尔，夜航，第二天到
  ( 8, 6, 'KE627',  9,  1, '2026-04-08 13:00', '2026-04-08 20:00', 6600000, 36),  -- 首尔 → 雅加达
  ( 9, 1, 'GA410',  1,  3, '2026-04-24 09:00', '2026-04-24 10:50', 1450000, 30),  -- 雅加达 → 巴厘岛
  (10, 5, 'JL726',  1,  2, '2026-05-14 06:30', '2026-05-14 14:15', 7200000, 36),  -- 雅加达 → 东京
  (11, 5, 'JL725',  2,  1, '2026-05-20 10:15', '2026-05-20 18:00', 7000000, 36),  -- 东京 → 雅加达
  (12, 1, 'GA866',  1,  8, '2026-06-18 08:40', '2026-06-18 12:00', 3400000, 30),  -- 雅加达 → 曼谷
  (13, 2, 'JT690',  1,  5, '2026-06-26 07:30', '2026-06-26 09:00',  820000, 24),  -- 雅加达 → 泗水
  (14, 3, 'QZ7510', 1,  3, '2026-07-02 06:00', '2026-07-02 07:50', 1050000, 24),  -- 雅加达 → 巴厘岛
  (15, 3, 'QZ7511', 3,  1, '2026-07-08 08:30', '2026-07-08 10:20', 1000000, 24),  -- 巴厘岛 → 雅加达
  (16, 1, 'GA712',  1, 10, '2026-08-06 21:00', '2026-08-07 04:40', 7800000, 36),  -- 雅加达 → 悉尼，夜航，第二天到
  (17, 3, 'QZ200',  1,  7, '2026-08-20 07:15', '2026-08-20 09:20', 1200000, 24),  -- 雅加达 → 吉隆坡
  (18, 1, 'GA874',  1,  2, '2026-09-10 08:00', '2026-09-10 15:30', 6500000, 36),  -- 雅加达 → 东京
  (19, 1, 'GA410',  1,  3, '2026-10-22 09:00', '2026-10-22 10:50', 1450000, 30),  -- 雅加达 → 巴厘岛（开发期间还能订）
  (20, 1, 'GA874',  1,  2, '2026-11-05 08:00', '2026-11-05 15:30', 6500000, 36),  -- 雅加达 → 东京；开发文档里搜索和下单示例用的就是这一班
  -- 未来航班（2026-12-16 以后，演示当天能订）
  (21, 1, 'GA874',  1,  2, '2026-12-17 08:00', '2026-12-17 15:30', 6500000, 36),  -- 雅加达 → 东京；和 22 同一天，演示按航司筛选、按价格排序
  (22, 5, 'JL726',  1,  2, '2026-12-17 06:30', '2026-12-17 14:15', 7200000, 36),  -- 雅加达 → 东京
  (23, 3, 'QZ7510', 1,  3, '2026-12-18 06:00', '2026-12-18 07:50', 1050000,  4),  -- 雅加达 → 巴厘岛；只有 4 座
  (24, 1, 'GA410',  1,  3, '2026-12-18 09:00', '2026-12-18 10:50', 1450000, 30),  -- 雅加达 → 巴厘岛
  (25, 4, 'SQ957',  1,  6, '2026-12-19 08:45', '2026-12-19 10:30', 2300000, 30),  -- 雅加达 → 新加坡
  (26, 6, 'KE628',  1,  9, '2026-12-19 22:50', '2026-12-20 05:50', 6800000, 36),  -- 雅加达 → 首尔，夜航
  (27, 1, 'GA866',  1,  8, '2026-12-20 08:40', '2026-12-20 12:00', 3400000, 30),  -- 雅加达 → 曼谷
  (28, 2, 'JT562',  1,  4, '2026-12-20 07:00', '2026-12-20 08:10',  750000, 24),  -- 雅加达 → 日惹
  (29, 1, 'GA874',  1,  2, '2026-12-21 08:00', '2026-12-21 15:30', 6500000,  4),  -- 雅加达 → 东京；只有 4 座
  (30, 2, 'JT690',  1,  5, '2026-12-22 07:30', '2026-12-22 09:00',  820000, 24),  -- 雅加达 → 泗水
  (31, 3, 'QZ200',  1,  7, '2026-12-22 07:15', '2026-12-22 09:20', 1200000, 24),  -- 雅加达 → 吉隆坡
  (32, 1, 'GA712',  1, 10, '2026-12-23 21:00', '2026-12-24 04:40', 7800000, 36),  -- 雅加达 → 悉尼，夜航
  (33, 1, 'GA875',  2,  1, '2026-12-24 09:30', '2026-12-24 17:15', 6300000, 36),  -- 东京 → 雅加达
  (34, 5, 'JL725',  2,  1, '2026-12-24 10:15', '2026-12-24 18:00', 7000000, 36),  -- 东京 → 雅加达
  (35, 3, 'QZ7511', 3,  1, '2026-12-24 08:30', '2026-12-24 10:20', 1000000, 24),  -- 巴厘岛 → 雅加达
  (36, 6, 'KE627',  9,  1, '2026-12-27 13:00', '2026-12-27 20:00', 6600000, 36),  -- 首尔 → 雅加达
  (37, 4, 'SQ958',  6,  1, '2026-12-27 11:30', '2026-12-27 13:15', 2250000, 30),  -- 新加坡 → 雅加达
  (38, 1, 'GA411',  3,  1, '2026-12-28 13:00', '2026-12-28 14:50', 1400000, 30),  -- 巴厘岛 → 雅加达
  (39, 1, 'GA713', 10,  1, '2026-12-30 07:00', '2026-12-30 15:15', 7600000, 36),  -- 悉尼 → 雅加达
  (40, 1, 'GA875',  2,  1, '2027-01-03 09:30', '2027-01-03 17:15', 6300000, 36);  -- 东京 → 雅加达


-- =====================================================================
-- 酒店 12 家、房型 30 种
-- =====================================================================

-- 每行依次是：编号、所在城市、酒店名、地址、星级、介绍。
INSERT INTO hotels (hotel_id, destination_id, name, address, star_rating, description) VALUES
  ( 1,  2, 'Shinjuku Grand Hotel',     'Nishi-Shinjuku 2-chome, Shinjuku, Tokyo', 4, 'Steps from Shinjuku Station, with city views from every floor.'),   -- 东京
  ( 2,  2, 'Asakusa Riverside Inn',    'Hanakawado 1-chome, Taito, Tokyo',        3, 'A quiet inn by the Sumida River, a short walk to Senso-ji.'),        -- 东京
  ( 3,  3, 'Ubud Jungle Retreat',      'Jl. Raya Sanggingan, Ubud, Bali',         5, 'Private villas above the jungle, with a spa and infinity pool.'),    -- 巴厘岛
  ( 4,  3, 'Kuta Beach Hotel',         'Jl. Pantai Kuta, Kuta, Bali',             3, 'Simple rooms across the road from Kuta Beach.'),                     -- 巴厘岛
  ( 5,  4, 'Malioboro Heritage Hotel', 'Jl. Malioboro, Yogyakarta',               4, 'A Javanese-style hotel on the famous Malioboro Street.'),            -- 日惹
  ( 6,  6, 'Marina Bay View Hotel',    'Raffles Avenue, Singapore',               5, 'Luxury rooms facing Marina Bay and Gardens by the Bay.'),            -- 新加坡
  ( 7,  7, 'Bukit Bintang Suites',     'Jalan Bukit Bintang, Kuala Lumpur',       4, 'Apartment-style suites in the shopping district.'),                  -- 吉隆坡
  ( 8,  8, 'Sukhumvit Central Hotel',  'Sukhumvit Soi 11, Bangkok',               4, 'Near the BTS Skytrain, with a rooftop bar.'),                        -- 曼谷
  ( 9,  9, 'Myeongdong Plaza Hotel',   'Myeongdong-gil, Jung-gu, Seoul',          4, 'In the middle of Myeongdong shopping street.'),                      -- 首尔
  (10, 10, 'Darling Harbour Hotel',    'Darling Drive, Sydney',                   4, 'Harbour views, ten minutes on foot to the city centre.'),            -- 悉尼
  (11,  1, 'Thamrin City Hotel',       'Jl. M.H. Thamrin, Jakarta',               4, 'A business hotel next to Grand Indonesia mall.'),                    -- 雅加达
  (12,  5, 'Surabaya Grand Hotel',     'Jl. Tunjungan, Surabaya',                 3, 'A classic hotel on Tunjungan Street.');                              -- 泗水

-- 每行依次是：编号、所属酒店、房型名、每间住几人、每间每晚价格、总间数。
-- 每家酒店 2–3 种房型。总间数也设得小，酒店入住率报表才看得出差别。
INSERT INTO room_types (room_type_id, hotel_id, name, capacity, price_per_night, total_rooms) VALUES
  ( 1,  1, 'Standard',        2, 1800000, 5),
  ( 2,  1, 'Deluxe',          2, 2500000, 4),  -- 开发文档下单示例用的房型：每晚 2,500,000
  ( 3,  1, 'Suite',           4, 4800000, 1),  -- 只有 1 间：演示逐晚检查（T7）和两人抢最后一间（T14）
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


-- =====================================================================
-- 套餐 8 个、出发日期 24 期
-- =====================================================================

-- 每个套餐依次是：编号、目的地、套餐名、简介、每天的行程、天数、每人价格。
-- 行程里的 \n 是换行符，一天一行，前端按换行分段显示。
INSERT INTO tour_packages (package_id, destination_id, title, description, itinerary, duration_days, base_price) VALUES
  -- 1 东京 5 天
  (1,  2, 'Tokyo Highlights',
       'Five days in Tokyo: Shinjuku, Asakusa, Shibuya and a day trip to Mount Fuji.',
       'Day 1: Arrive in Tokyo, check in, evening walk in Shinjuku\nDay 2: Asakusa, Senso-ji Temple and Tokyo Skytree\nDay 3: Day trip to Mount Fuji and Lake Kawaguchi\nDay 4: Shibuya, Harajuku and Meiji Shrine\nDay 5: Free morning, transfer to the airport',
       5, 12500000),
  -- 2 巴厘岛 4 天
  (2,  3, 'Bali Culture & Beaches',
       'Temples, rice terraces and sunsets in four relaxed days.',
       'Day 1: Arrive in Bali, sunset at Tanah Lot\nDay 2: Ubud rice terraces and Monkey Forest\nDay 3: Uluwatu Temple and Kecak dance\nDay 4: Free time at Kuta Beach, transfer to the airport',
       4, 4800000),
  -- 3 日惹 3 天（报告 Q11 用它演示停用套餐）
  (3,  4, 'Yogyakarta Temples Tour',
       'Sunrise at Borobudur and the royal city of Java.',
       'Day 1: Sunrise at Borobudur\nDay 2: Prambanan Temple and the Kraton palace\nDay 3: Malioboro Street, transfer to the airport',
       3, 2900000),
  -- 4 新加坡 3 天
  (4,  6, 'Singapore City Escape',
       'Marina Bay, Sentosa and the best hawker food in three days.',
       'Day 1: Marina Bay and Gardens by the Bay\nDay 2: Sentosa Island\nDay 3: Chinatown and Little India, transfer to the airport',
       3, 5600000),
  -- 5 曼谷 4 天
  (5,  8, 'Bangkok Food & Temples',
       'Golden temples by day, street food by night.',
       'Day 1: Arrive in Bangkok, night market dinner\nDay 2: Grand Palace and Wat Pho\nDay 3: Floating market and cooking class\nDay 4: Chatuchak Market, transfer to the airport',
       4, 5200000),
  -- 6 首尔 5 天
  (6,  9, 'Seoul Seasons Discovery',
       'Palaces, Nami Island and Korean food in five days.',
       'Day 1: Arrive in Seoul, Myeongdong\nDay 2: Gyeongbokgung Palace and Bukchon Hanok Village\nDay 3: Nami Island\nDay 4: N Seoul Tower and Hongdae\nDay 5: Free morning, transfer to the airport',
       5, 11800000),
  -- 7 吉隆坡 3 天
  (7,  7, 'Kuala Lumpur Weekend',
       'A short city break: towers, caves and shopping.',
       'Day 1: Petronas Twin Towers and KLCC Park\nDay 2: Batu Caves and Merdeka Square\nDay 3: Bukit Bintang shopping, transfer to the airport',
       3, 3900000),
  -- 8 悉尼 6 天
  (8, 10, 'Sydney Harbour Explorer',
       'The Opera House, coastal walks and the Blue Mountains.',
       'Day 1: Arrive in Sydney, Circular Quay\nDay 2: Opera House tour and Harbour Bridge\nDay 3: Bondi to Coogee coastal walk\nDay 4: Blue Mountains day trip\nDay 5: Taronga Zoo\nDay 6: Free morning, transfer to the airport',
       6, 18500000);

-- 每行依次是：编号、所属套餐、出发日期、结束日期、总名额。
-- 每个套餐 3 期，编号按套餐排：套餐 1 是 1–3 期，套餐 2 是 4–6 期，依此类推。
--   第一期已经结束：有订单和评价，报表和评价列表有数据。
--   第二期在 10–11 月：开发期间能订。
--   第三期在 12 月 16 日以后：演示当天能订。
-- 结束日期 = 出发日期 + 天数 - 1。available_slots（剩余名额）先用默认值 0，脚本最后重算。
INSERT INTO package_schedules (schedule_id, package_id, start_date, end_date, total_slots) VALUES
  ( 1, 1, '2026-03-20', '2026-03-24', 16),  -- 东京
  ( 2, 1, '2026-11-12', '2026-11-16', 16),
  ( 3, 1, '2026-12-20', '2026-12-24',  4),  -- 名额少：订单 36 订走 2 个后只剩 2 个，会出现在 Dashboard 的低库存提醒里
  ( 4, 2, '2026-02-13', '2026-02-16', 20),  -- 巴厘岛
  ( 5, 2, '2026-10-24', '2026-10-27', 20),
  ( 6, 2, '2026-12-19', '2026-12-22', 20),
  ( 7, 3, '2026-03-21', '2026-03-23', 15),  -- 日惹
  ( 8, 3, '2026-11-07', '2026-11-09', 15),
  ( 9, 3, '2026-12-27', '2026-12-29', 15),
  (10, 4, '2026-03-06', '2026-03-08', 15),  -- 新加坡
  (11, 4, '2026-10-30', '2026-11-01', 15),
  (12, 4, '2026-12-19', '2026-12-21', 15),
  (13, 5, '2026-06-19', '2026-06-22', 15),  -- 曼谷
  (14, 5, '2026-11-19', '2026-11-22', 15),
  (15, 5, '2026-12-21', '2026-12-24', 12),
  (16, 6, '2026-04-03', '2026-04-07', 12),  -- 首尔
  (17, 6, '2026-11-04', '2026-11-08', 12),
  (18, 6, '2026-12-20', '2026-12-24', 12),
  (19, 7, '2026-08-21', '2026-08-23', 15),  -- 吉隆坡
  (20, 7, '2026-10-23', '2026-10-25', 15),
  (21, 7, '2026-12-18', '2026-12-20', 15),
  (22, 8, '2026-08-07', '2026-08-12', 10),  -- 悉尼
  (23, 8, '2026-11-20', '2026-11-25', 10),
  (24, 8, '2027-01-08', '2027-01-13', 10);


-- =====================================================================
-- 旅客 24 人
-- =====================================================================

-- 每行依次是：编号、姓名、护照号、出生日期。注释写的是这位旅客跟着哪个客户出行。
-- 开发文档的下单示例里，Rina Putri（护照 C3456789）是第一次下单时新建的旅客，所以这里不放她，
-- 否则报告 Q6 和接口测试插入她时会报护照号重复。
INSERT INTO travelers (traveler_id, full_name, passport_no, date_of_birth) VALUES
  ( 1, 'Andi Wijaya',     'B1234567', '1990-04-12'),  -- 客户 Andi 本人
  ( 2, 'Sari Wijaya',     'B2345678', '1992-08-21'),  -- Andi 的同行人
  ( 3, 'Siti Rahmawati',  'C1023456', '1988-02-14'),  -- 客户 Siti 本人
  ( 4, 'Ahmad Fauzi',     'C1034567', '1986-06-30'),  -- Siti 的同行人
  ( 5, 'Budi Santoso',    'B3045678', '1979-12-05'),  -- 客户 Budi 本人
  ( 6, 'Ratna Santoso',   'B3056789', '1981-03-17'),  -- Budi 的家人
  ( 7, 'Dimas Santoso',   'B3067890', '2010-07-09'),  -- Budi 的孩子
  ( 8, 'Agus Pratama',    'C2045671', '1993-10-02'),  -- 客户 Agus 本人
  ( 9, 'Maya Sari',       'B4056782', '1995-01-25'),  -- 客户 Maya 本人
  (10, 'Nadia Sari',      'B4067893', '1997-05-11'),  -- Maya 的同行人
  (11, 'Rizky Hidayat',   'C3078904', '1991-09-19'),  -- 客户 Rizky 本人
  (12, 'Putri Anggraini', 'B5089015', '1996-12-28'),  -- 客户 Putri 本人
  (13, 'Hendra Gunawan',  'C4090126', '1975-04-03'),  -- 客户 Hendra 本人
  (14, 'Linda Gunawan',   'C4101237', '1977-11-15'),  -- Hendra 的同行人
  (15, 'Lina Kusuma',     'B6112348', '1989-07-07'),  -- 客户 Lina 本人
  (16, 'Fajar Nugroho',   'C5123459', '1994-03-22'),  -- 客户 Fajar 本人
  (17, 'Indah Permata',   'B7134560', '1999-06-16'),  -- 客户 Indah 本人
  (18, 'Yusuf Halim',     'C6145671', '1985-08-08'),  -- 客户 Yusuf 本人
  (19, 'Aisyah Halim',    'C6156782', '1987-02-01'),  -- Yusuf 的同行人
  (20, 'Kevin Tan',       'B8167893', '1992-10-30'),  -- 客户 Kevin 本人
  (21, 'Mei Ling Chen',   'B9178904', '1990-05-05'),  -- 客户 Mei Ling 本人
  (22, 'Grace Tan',       'B8189015', '1994-12-12'),  -- Kevin 的同行人
  (23, 'Eko Prasetyo',    'B1190126', '1983-09-09'),  -- Rizky 的朋友
  (24, 'Wulan Hidayat',   'C3201237', '1993-04-18');  -- Rizky 的同行人


-- =====================================================================
-- 订单 40 个：24 completed、8 confirmed、8 cancelled
-- =====================================================================

-- 每行依次是：编号、订单号、下单客户、状态、下单时间。注释写的是这个订单里有什么。
-- total_amount（总额）这里不写，先用默认值 0，等明细都插完再统一算。
-- 状态和日期是对得上的：completed 的行程都已结束，confirmed 的行程都还没开始。
-- 订单号格式：BK + 下单日期 + 6 位十六进制随机数。
INSERT INTO bookings (booking_id, booking_code, user_id, status, created_at) VALUES
  ( 1, 'BK20260103A1C9E2',  2, 'completed', '2026-01-03 10:15:00'),  -- Andi + Sari：东京机票往返 + 新宿酒店 7 晚
  ( 2, 'BK202601107B3D41',  9, 'completed', '2026-01-10 14:30:00'),  -- Hendra + Linda：雅加达酒店 2 晚
  ( 3, 'BK20260122C04F18', 10, 'cancelled', '2026-01-22 09:05:00'),  -- Lina：日惹酒店 2 晚；付款失败，超时自动取消
  ( 4, 'BK202602029E21B7',  4, 'completed', '2026-02-02 19:40:00'),  -- Budi 一家 3 口：巴厘岛机票往返 + 巴厘岛套餐
  ( 5, 'BK2026020554AD03',  6, 'completed', '2026-02-05 11:00:00'),  -- Maya + Nadia：巴厘岛机票往返 + 库塔酒店 4 晚；第一次付款失败
  ( 6, 'BK20260220E7B660',  3, 'cancelled', '2026-02-20 08:25:00'),  -- Siti + Ahmad：东京套餐；付款后客户自己取消
  ( 7, 'BK202603013C8F9A', 14, 'completed', '2026-03-01 13:10:00'),  -- Kevin + Grace：新加坡机票 + 新加坡套餐
  ( 8, 'BK20260302D215E4',  3, 'completed', '2026-03-02 09:00:00'),  -- Siti + Ahmad：东京套餐（取消 6 号后重新订）
  ( 9, 'BK2026031068A0B1',  2, 'completed', '2026-03-10 20:00:00'),  -- Andi 一人：日惹机票 + 酒店 1 晚 + 日惹套餐（故意不写评价）
  (10, 'BK20260325F19C27',  7, 'completed', '2026-03-25 15:45:00'),  -- Rizky + Wulan：首尔机票往返 + 首尔套餐
  (11, 'BK202604060B6E85',  8, 'completed', '2026-04-06 10:30:00'),  -- Putri：巴厘岛机票 + 乌布别墅 4 晚
  (12, 'BK20260415A93D52', 11, 'cancelled', '2026-04-15 16:20:00'),  -- Fajar：巴厘岛机票；没付款，超时自动取消
  (13, 'BK2026042845F7C0', 13, 'completed', '2026-04-28 12:00:00'),  -- Yusuf + Aisyah：雅加达酒店套房 2 晚
  (14, 'BK20260502BC1A39',  2, 'completed', '2026-05-02 09:30:00'),  -- Andi + Sari：日航东京往返 + 浅草酒店 6 晚
  (15, 'BK202605087E64D8', 12, 'completed', '2026-05-08 21:10:00'),  -- Indah：曼谷机票 + 曼谷套餐
  (16, 'BK2026051513F2AB', 15, 'completed', '2026-05-15 14:00:00'),  -- Mei Ling：吉隆坡酒店 3 晚
  (17, 'BK20260527D85B06',  5, 'cancelled', '2026-05-27 18:45:00'),  -- Agus：泗水机票 + 酒店；付款失败，超时自动取消
  (18, 'BK202606032AC7F3',  9, 'completed', '2026-06-03 10:00:00'),  -- Hendra + Linda：曼谷机票 + 酒店 1 晚 + 曼谷套餐；第一次付款失败
  (19, 'BK20260605904E1D',  5, 'completed', '2026-06-05 08:30:00'),  -- Agus：泗水机票 + 酒店 2 晚（取消 17 号后重新订）
  (20, 'BK20260614E1D84A',  4, 'completed', '2026-06-14 19:00:00'),  -- Budi 一家 3 口：巴厘岛机票往返 + 库塔家庭房 6 晚
  (21, 'BK202606225F0B97', 10, 'completed', '2026-06-22 12:15:00'),  -- Lina：日惹酒店 2 晚
  (22, 'BK20260703C6A3E0', 14, 'completed', '2026-07-03 11:40:00'),  -- Kevin + Grace：新宿酒店 4 晚
  (23, 'BK2026070938D12F',  6, 'cancelled', '2026-07-09 16:00:00'),  -- Maya + Nadia：悉尼机票 + 悉尼套餐；付款后客户自己取消
  (24, 'BK20260718A47E5C', 13, 'completed', '2026-07-18 09:20:00'),  -- Yusuf + Aisyah：悉尼机票 + 悉尼套餐
  (25, 'BK20260729016BD4', 11, 'completed', '2026-07-29 20:30:00'),  -- Fajar：吉隆坡机票 + 吉隆坡套餐
  (26, 'BK20260804F7C28E',  7, 'completed', '2026-08-04 10:10:00'),  -- Rizky + Wulan + Eko：吉隆坡机票 + 酒店 1 晚 + 吉隆坡套餐
  (27, 'BK202608128B95A1',  8, 'completed', '2026-08-12 13:30:00'),  -- Putri：雅加达酒店 2 晚
  (28, 'BK20260819D3E07B', 12, 'cancelled', '2026-08-19 18:00:00'),  -- Indah：东京机票 + 新宿酒店；付款失败，超时自动取消
  (29, 'BK2026082546AF19',  3, 'completed', '2026-08-25 09:45:00'),  -- Siti + Ahmad：东京机票 + 新宿酒店 5 晚
  (30, 'BK20260902B9147C',  2, 'completed', '2026-09-02 21:00:00'),  -- Andi + Sari：新加坡酒店 3 晚
  (31, 'BK202609087DE3A6',  9, 'confirmed', '2026-09-08 10:30:00'),  -- Hendra + Linda：巴厘岛机票 + 乌布别墅 2 晚 + 巴厘岛套餐（10 月下旬）
  (32, 'BK20260915C25B80', 15, 'cancelled', '2026-09-15 15:15:00'),  -- Mei Ling：吉隆坡套餐；没付款，超时自动取消
  (33, 'BK20260926E06F4D', 13, 'confirmed', '2026-09-26 11:00:00'),  -- Yusuf + Aisyah：新加坡套餐（10 月底）
  (34, 'BK2026100391A8C5',  4, 'confirmed', '2026-10-03 19:30:00'),  -- Budi 一家 3 口：东京机票 + 浅草家庭房 5 晚（11 月）；第一次付款失败
  (35, 'BK2026100854D31E', 10, 'confirmed', '2026-10-08 08:50:00'),  -- Lina：日惹套餐（11 月）
  (36, 'BK20261012AF7B02', 14, 'confirmed', '2026-10-12 14:20:00'),  -- Kevin + Grace：东京机票往返 + 新宿酒店 3 晚 + 东京套餐（12 月）
  (37, 'BK202610143C9E67',  5, 'cancelled', '2026-10-14 10:00:00'),  -- Agus：新加坡机票（12 月）；付款后客户自己取消
  (38, 'BK20261103D41A9B',  7, 'confirmed', '2026-11-03 09:15:00'),  -- Rizky + Wulan：首尔机票往返 + 首尔套餐（12 月）
  (39, 'BK2026111068F5C3',  6, 'confirmed', '2026-11-10 20:40:00'),  -- Maya + Nadia：巴厘岛机票 + 库塔酒店 1 晚 + 巴厘岛套餐（12 月）
  (40, 'BK20261120B2E07D',  2, 'confirmed', '2026-11-20 13:00:00');  -- Andi + Sari：曼谷机票 + 酒店 1 晚 + 曼谷套餐（12 月）

-- 每个订单有哪些旅客，每对是（订单编号, 旅客编号），一行写一个订单。
-- 旅客人数决定了下面机票的乘客数和套餐的人数。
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


-- =====================================================================
-- 三种订单明细：用 INSERT ... SELECT 让数据库算人数和小计
-- =====================================================================
-- 写法说明（下面三段都是这个结构）：
--   (VALUES ROW(...), ROW(...)) AS x (列名, ...)
--     在查询里临时造一张小表 x，每个 ROW 是一行，括号里给各列起名。这里只写「订单订了什么」。
--   JOIN flights / room_types / ...
--     按编号去产品表取当时的价格。
--   JOIN (SELECT booking_id, COUNT(*) AS people FROM booking_travelers GROUP BY booking_id) t
--     先把每个订单的旅客数数出来（t.people），再按订单编号接上。
--   INSERT INTO ... SELECT ...
--     把 SELECT 算出来的每一行插进明细表，所以人数和小计都是算出来的，不会和价格对不上。
--   ORDER BY 让明细的编号按订单顺序分配，查看时更整齐。

-- 机票明细：只写（订单编号, 航班编号）。
-- 乘客数 = 这个订单的旅客数；小计 = 票价 × 乘客数。
INSERT INTO flight_bookings (booking_id, flight_id, num_passengers, subtotal)
SELECT x.booking_id, x.flight_id, t.people, f.price * t.people
  FROM (VALUES
          ROW( 1,  1), ROW( 1,  2),   -- 订单 1：东京去程、回程
          ROW( 4,  3), ROW( 4,  4),   -- 订单 4：巴厘岛去程、回程
          ROW( 5,  3), ROW( 5,  4),   -- 订单 5：同一对航班
          ROW( 7,  5),
          ROW( 9,  6),
          ROW(10,  7), ROW(10,  8),   -- 订单 10：首尔去程、回程
          ROW(11,  9),
          ROW(12,  9),
          ROW(14, 10), ROW(14, 11),   -- 订单 14：日航东京去程、回程
          ROW(15, 12),
          ROW(17, 13),
          ROW(18, 12),
          ROW(19, 13),
          ROW(20, 14), ROW(20, 15),   -- 订单 20：巴厘岛去程、回程
          ROW(23, 16),
          ROW(24, 16),
          ROW(25, 17),
          ROW(26, 17),
          ROW(28, 18),
          ROW(29, 18),
          ROW(31, 19),
          ROW(34, 20),
          ROW(36, 21), ROW(36, 33),   -- 订单 36：12 月东京去程、回程
          ROW(37, 25),
          ROW(38, 26), ROW(38, 36),   -- 订单 38：12 月首尔去程、回程
          ROW(39, 24),
          ROW(40, 27)
       ) AS x (booking_id, flight_id)
  JOIN flights f ON f.flight_id = x.flight_id                -- 取票价
  JOIN (SELECT booking_id, COUNT(*) AS people FROM booking_travelers GROUP BY booking_id) t
    ON t.booking_id = x.booking_id                           -- 取这个订单的旅客数
 ORDER BY x.booking_id, x.flight_id;

-- 酒店明细：写（订单编号, 房型编号, 入住日期, 退房日期, 间数）。
-- 小计 = 每晚价格 × 晚数 × 间数，晚数用 DATEDIFF(退房, 入住) 算。
-- 每间住得下的人数 × 间数 >= 旅客数（例如 3 口之家订 4 人的家庭房）。
-- 同时订了套餐的订单，酒店只订到套餐开始前，不和套餐的日子重叠。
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
  JOIN room_types rt ON rt.room_type_id = x.room_type_id     -- 取每晚价格
 ORDER BY x.booking_id;

-- 套餐明细：只写（订单编号, 出发日期编号）。
-- 人数 = 这个订单的旅客数；小计 = 套餐每人价格 × 人数。
-- 价格在套餐表里，所以要先从出发日期找到套餐（两次 JOIN）。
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
  JOIN package_schedules s ON s.schedule_id = x.schedule_id  -- 出发日期 → 属于哪个套餐
  JOIN tour_packages p     ON p.package_id = s.package_id    -- 套餐 → 每人价格
  JOIN (SELECT booking_id, COUNT(*) AS people FROM booking_travelers GROUP BY booking_id) t
    ON t.booking_id = x.booking_id                           -- 取这个订单的旅客数
 ORDER BY x.booking_id;

-- 订单总额 = 这个订单在三张明细表里的 subtotal 之和。
-- 三个括号是三个子查询，各自算一张明细表的合计；某个订单没有某种明细时 SUM 是 NULL，用 COALESCE 换成 0。
UPDATE bookings b
   SET b.total_amount =
         (SELECT COALESCE(SUM(subtotal), 0) FROM flight_bookings  WHERE booking_id = b.booking_id)
       + (SELECT COALESCE(SUM(subtotal), 0) FROM hotel_bookings   WHERE booking_id = b.booking_id)
       + (SELECT COALESCE(SUM(subtotal), 0) FROM package_bookings WHERE booking_id = b.booking_id);


-- =====================================================================
-- 付款 41 条：金额直接取订单总额
-- =====================================================================
-- 临时表 x 的每行依次是：订单编号、付款方式、结果、付款时间；金额从 bookings 取 total_amount。
-- 规律：
--   confirmed 和 completed 的订单都有一条成功付款；5、18、34 号先失败一次，几分钟后再成功。
--   取消的订单分三种：付款失败后超时（3、17、28），没付款就超时（12、32，所以这里没有它们），
--   付款成功后客户自己取消（6、23、37）。
-- ORDER BY x.paid_at 让付款编号按时间先后分配。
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
  JOIN bookings b ON b.booking_id = x.booking_id             -- 取订单总额作为付款金额
 ORDER BY x.paid_at;


-- =====================================================================
-- 评价 9 条
-- =====================================================================
-- 每行依次是：客户、套餐、评分、评论、评价时间。
-- 每条都来自这个客户 completed 的套餐订单，评价时间在行程结束之后（和触发器的规则一致）。
-- 故意不给 Andi（订单 9，套餐 3）写评价：用测试账号登录就能试「写评价」，
-- 套餐 3 也能看到没有评价时页面的样子。
INSERT INTO reviews (user_id, package_id, rating, comment, created_at) VALUES
  ( 4, 2, 5, 'Great family trip. The guide in Ubud was very patient with our son.',        '2026-02-18 20:10:00'),  -- Budi，订单 4
  (14, 4, 4, 'Well organised. Sentosa was the highlight; the hotel was a bit far from the MRT.', '2026-03-10 09:30:00'),  -- Kevin，订单 7
  ( 3, 1, 5, 'Mount Fuji was clear and beautiful. Worth every rupiah.',                    '2026-03-26 19:45:00'),  -- Siti，订单 8
  ( 7, 6, 4, 'The palaces and Nami Island were lovely. Day 4 felt rushed.',                '2026-04-10 21:00:00'),  -- Rizky，订单 10
  (12, 5, 4, 'The cooking class was the best part. Very hot weather though.',              '2026-06-24 08:15:00'),  -- Indah，订单 15
  ( 9, 5, 3, 'Good food, but the floating market was too crowded.',                       '2026-06-25 12:40:00'),  -- Hendra，订单 18
  (13, 8, 5, 'Perfect honeymoon. The Blue Mountains trip was amazing.',                    '2026-08-15 10:00:00'),  -- Yusuf，订单 24
  (11, 7, 4, 'Short but fun weekend. Batu Caves has a lot of stairs!',                     '2026-08-25 17:20:00'),  -- Fajar，订单 25
  ( 7, 7, 3, 'OK for a weekend. The hotel breakfast could be better.',                     '2026-08-26 22:05:00');  -- Rizky，订单 26


-- =====================================================================
-- 按订单重算剩余座位和剩余名额
-- =====================================================================
-- 剩余 = 总数 - 所有未取消订单占用的数量（取消的订单不占座）。
-- 子查询对每个航班 / 每期出发日期单独算一次占用数；没有订单时 SUM 是 NULL，用 COALESCE 换成 0。
-- 有了触发器以后，剩余数由触发器实时维护；这里是因为导入时还没有触发器，才需要一次性算好。

-- 航班：剩余座位 = 总座位 - 未取消订单的乘客数之和
UPDATE flights f
   SET f.available_seats = f.total_seats - (
         SELECT COALESCE(SUM(fb.num_passengers), 0)
           FROM flight_bookings fb
           JOIN bookings b ON b.booking_id = fb.booking_id
          WHERE fb.flight_id = f.flight_id AND b.status <> 'cancelled');

-- 套餐出发日期：剩余名额 = 总名额 - 未取消订单的人数之和
UPDATE package_schedules s
   SET s.available_slots = s.total_slots - (
         SELECT COALESCE(SUM(pb.num_people), 0)
           FROM package_bookings pb
           JOIN bookings b ON b.booking_id = pb.booking_id
          WHERE pb.schedule_id = s.schedule_id AND b.status <> 'cancelled');


-- =====================================================================
-- 图片：目的地、酒店、套餐的封面图
-- =====================================================================
-- 图片文件放在 backend/static/images/，数据库里只存访问地址；后端把 static/ 挂在 /static 下，
-- 浏览器按地址直接取文件（开发时经过前端 vite.config.js 的 /static 代理）。
-- 30 条数据各有一张图（1200×800 JPG），命名规则：dest-编号-城市.jpg、hotel-编号-名称.jpg、pkg-编号-名称.jpg。
-- 雅加达那张是 AI 生成的，其余 29 张来自 Unsplash，每张的出处见 backend/static/images/CREDITS.md。
-- CASE 按编号给每一行选文件名，一张表只要一条 UPDATE。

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
