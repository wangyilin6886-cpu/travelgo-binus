-- =====================================================================
-- 01_schema.sql —— TravelGo 建表脚本
--
-- 作用：创建 travelgo 数据库和全部 16 张表，以及表上的约束和索引。
-- 执行时机：初始化数据库的第一步（init_all.sql 会按 01→06 依次执行）。
-- 可以反复重跑：每次都会先删掉整个库再重建，库里原有的数据全部清空，
--              测试数据由下一步 02_seed.sql 重新导入。
--
-- 建表顺序：外键引用的表必须先存在，所以按「用户 → 产品 → 订单 → 评价」的顺序建。
--
-- 约束的四种前缀：
--   uq_  唯一约束 UNIQUE：这一列（或几列的组合）的值不能重复，重复时报 1062
--   fk_  外键 FOREIGN KEY：这一列的值必须是另一张表里存在的编号，不存在时报 1452
--   chk_ 检查约束 CHECK：每一行都必须满足的条件，比如价格大于 0，不满足时报 3819
--   idx_ 普通索引 INDEX：不限制数据，只是让按这几列查询更快
-- 约束都要命名，格式是「前缀_表名_含义」：
--   违反约束时 MySQL 的报错里会带上这个名字，后端 errors.py 靠它把错误翻译成用户看得懂的话。
--   MySQL 要求外键名和 CHECK 名在整个库里唯一（不只是一张表里），所以名字里都带表名。
--   名字太长的表用缩写：package_schedules = schedules，flight_bookings = fb，
--   hotel_bookings = hb，package_bookings = pb，booking_travelers = bt。
--   chk_flights_*、chk_schedules_slots、chk_hb_dates 被 errors.py 引用，不要改名。
--
-- 外键的删除规则（被引用的那一行要被删除时怎么办）：
--   ON DELETE RESTRICT：不允许删，报 1451。例如还有航班飞往的目的地删不掉。
--   ON DELETE CASCADE ：允许删，引用它的行跟着一起删。例如删酒店时它的房型一起删掉。
--
-- 通用约定：
--   主键都是 INT AUTO_INCREMENT：插入时不写编号，MySQL 自动按 1、2、3… 分配。
--   NOT NULL 表示必填，NULL 表示可以不填；DEFAULT 是不填时自动使用的值。
--   金额用 DECIMAL(12,2)：一共 12 位数字，其中 2 位是小数，单位印尼盾。
--     不用 FLOAT，因为浮点数算钱会有误差（0.1 + 0.2 不等于 0.3）。
--   时间一律按雅加达时间（WIB）存成 DATETIME，页面上标 WIB。
--   BOOLEAN 在 MySQL 里实际存成 TINYINT(1)：TRUE = 1，FALSE = 0。
--   VARCHAR(n) 是最长 n 个字符的变长字符串；CHAR(n) 是固定 n 个字符；TEXT 用来存长文本。
-- =====================================================================

-- 删掉旧库（不存在就跳过），再新建一个空库。
-- 字符集 utf8mb4 能存所有文字，包括 emoji（MySQL 里叫 utf8 的那个是残缺版，不用）。
-- 排序规则 utf8mb4_0900_ai_ci：比较字符串时不区分大小写和重音，例如 'jakarta' = 'Jakarta'。
DROP DATABASE IF EXISTS travelgo;
CREATE DATABASE travelgo CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

-- 切换到这个库，后面所有语句都在 travelgo 里执行
USE travelgo;


-- =====================================================================
-- 用户
-- =====================================================================

-- users：客户和管理员共用一张表，用 role 区分。
-- 管理员只在测试数据里建；网站注册只能得到 customer。
CREATE TABLE users (
  user_id       INT AUTO_INCREMENT PRIMARY KEY,   -- 用户编号，自动分配
  email         VARCHAR(100) NOT NULL,            -- 登录用的邮箱
  password_hash VARCHAR(255) NOT NULL,            -- 密码的 bcrypt 哈希值；数据库里不存明文密码
  full_name     VARCHAR(100) NOT NULL,            -- 姓名
  phone         VARCHAR(20) NULL,                 -- 电话，可以不填
  role          ENUM('customer', 'admin') NOT NULL DEFAULT 'customer',  -- 角色：只能是这两个值之一，不填就是 customer
  is_active     BOOLEAN NOT NULL DEFAULT TRUE,    -- 账号是否启用；管理员把它改成 FALSE 后，这个账号不能再登录
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,            -- 注册时间，不填就自动取当前时间
  CONSTRAINT uq_users_email UNIQUE (email)        -- 同一个邮箱只能注册一次
);


-- =====================================================================
-- 产品：目的地、航空公司、航班、酒店、房型、套餐、套餐出发日期
-- =====================================================================

-- destinations：城市。航班的出发地和目的地、酒店和套餐所在的城市都引用这张表。
CREATE TABLE destinations (
  destination_id INT AUTO_INCREMENT PRIMARY KEY,  -- 目的地编号
  city           VARCHAR(100) NOT NULL,           -- 城市名，如 Tokyo
  country        VARCHAR(100) NOT NULL,           -- 国家名，如 Japan
  airport_code   CHAR(3) NOT NULL,                -- 机场三字码，如 CGK；每个城市只算一个主机场
  description    TEXT NULL,                       -- 城市介绍，前台目的地卡片上显示
  image_url      VARCHAR(500) NULL,               -- 图片地址，可以不填
  CONSTRAINT uq_destinations_airport UNIQUE (airport_code)  -- 机场代码不能重复
);

-- airlines：航空公司。
CREATE TABLE airlines (
  airline_id INT AUTO_INCREMENT PRIMARY KEY,      -- 航空公司编号
  name       VARCHAR(100) NOT NULL,               -- 全称，如 Garuda Indonesia
  code       CHAR(2) NOT NULL,                    -- IATA 二字码，如 GA；航班号就是它加数字，如 GA874
  CONSTRAINT uq_airlines_code UNIQUE (code)       -- 二字码不能重复
);

-- flights：航班。每一行是某一天的某一班飞机，同一个航班号每天飞就有多行。
CREATE TABLE flights (
  flight_id       INT AUTO_INCREMENT PRIMARY KEY, -- 航班编号（系统内部用），不是航班号
  airline_id      INT NOT NULL,                   -- 哪家航空公司，引用 airlines
  flight_no       VARCHAR(10) NOT NULL,           -- 航班号，如 GA874
  origin_id       INT NOT NULL,                   -- 出发城市，引用 destinations
  dest_id         INT NOT NULL,                   -- 到达城市，引用 destinations
  depart_time     DATETIME NOT NULL,              -- 起飞时间（WIB）
  arrive_time     DATETIME NOT NULL,              -- 到达时间（WIB）；都按同一时区存，到达一定晚于起飞，飞行时长可以直接相减
  price           DECIMAL(12,2) NOT NULL,         -- 每位乘客的票价
  total_seats     INT NOT NULL,                   -- 总座位数，后台可以改
  available_seats INT NOT NULL DEFAULT 0,         -- 剩余座位数：只由触发器修改（新建时等于总数，订票时减，取消时加）
  is_active       BOOLEAN NOT NULL DEFAULT TRUE,  -- 是否启用；停用后前台搜不到、不能订
  -- 同一个航班号在同一个起飞时间只能有一班
  CONSTRAINT uq_flights_no_time UNIQUE (flight_no, depart_time),
  -- 航空公司、出发城市、到达城市必须存在；还有航班在用时，它们都不能删
  CONSTRAINT fk_flights_airline FOREIGN KEY (airline_id) REFERENCES airlines (airline_id) ON DELETE RESTRICT,
  CONSTRAINT fk_flights_origin  FOREIGN KEY (origin_id)  REFERENCES destinations (destination_id) ON DELETE RESTRICT,
  CONSTRAINT fk_flights_dest    FOREIGN KEY (dest_id)    REFERENCES destinations (destination_id) ON DELETE RESTRICT,
  -- 出发地和目的地不能是同一个城市
  CONSTRAINT chk_flights_route  CHECK (origin_id <> dest_id),
  -- 到达时间必须晚于起飞时间
  CONSTRAINT chk_flights_time   CHECK (arrive_time > depart_time),
  -- 票价必须大于 0
  CONSTRAINT chk_flights_price  CHECK (price > 0),
  -- 总座位大于 0，剩余座位在 0 和总座位之间。
  -- 后台把总座位改得比已售还少时，触发器算出的剩余座位会变成负数，就被这条拦住。
  CONSTRAINT chk_flights_seats  CHECK (total_seats > 0 AND available_seats BETWEEN 0 AND total_seats),
  -- 机票搜索按「出发地 + 目的地 + 日期」查，这个组合索引让搜索不用扫全表
  INDEX idx_flights_search (origin_id, dest_id, depart_time)
);

-- hotels：酒店。
CREATE TABLE hotels (
  hotel_id       INT AUTO_INCREMENT PRIMARY KEY,  -- 酒店编号
  destination_id INT NOT NULL,                    -- 所在城市，引用 destinations
  name           VARCHAR(150) NOT NULL,           -- 酒店名
  address        VARCHAR(255) NOT NULL,           -- 地址
  star_rating    TINYINT NOT NULL,                -- 星级，1 到 5（TINYINT 是很小的整数类型，够用）
  description    TEXT NULL,                       -- 介绍
  image_url      VARCHAR(500) NULL,               -- 图片地址
  is_active      BOOLEAN NOT NULL DEFAULT TRUE,   -- 是否启用；停用后搜不到、不能订
  -- 所在城市必须存在；城市还有酒店时不能删
  CONSTRAINT fk_hotels_destination FOREIGN KEY (destination_id) REFERENCES destinations (destination_id) ON DELETE RESTRICT,
  -- 星级只能是 1 到 5
  CONSTRAINT chk_hotels_star       CHECK (star_rating BETWEEN 1 AND 5)
);

-- room_types：酒店的房型。每种房型有固定的总间数；
-- 某几晚还剩几间不存在表里，而是查询时按订单实时算（同一间房不同日期的剩余数不一样）。
CREATE TABLE room_types (
  room_type_id    INT AUTO_INCREMENT PRIMARY KEY, -- 房型编号
  hotel_id        INT NOT NULL,                   -- 属于哪家酒店，引用 hotels
  name            VARCHAR(50) NOT NULL,           -- 房型名，如 Standard、Deluxe
  capacity        INT NOT NULL,                   -- 每间最多住几个人
  price_per_night DECIMAL(12,2) NOT NULL,         -- 每间每晚的价格
  total_rooms     INT NOT NULL,                   -- 这种房型一共有几间
  -- 酒店删除时它的房型一起删除（CASCADE）
  CONSTRAINT fk_room_types_hotel     FOREIGN KEY (hotel_id) REFERENCES hotels (hotel_id) ON DELETE CASCADE,
  -- 人数、价格、间数都必须大于 0
  CONSTRAINT chk_room_types_capacity CHECK (capacity > 0),
  CONSTRAINT chk_room_types_price    CHECK (price_per_night > 0),
  CONSTRAINT chk_room_types_rooms    CHECK (total_rooms > 0)
);

-- tour_packages：旅游套餐（例如「东京 5 日游」）。具体哪天出发放在 package_schedules。
CREATE TABLE tour_packages (
  package_id     INT AUTO_INCREMENT PRIMARY KEY,  -- 套餐编号
  destination_id INT NOT NULL,                    -- 去哪个城市，引用 destinations
  title          VARCHAR(150) NOT NULL,           -- 套餐名
  description    TEXT NULL,                       -- 简介，列表页的卡片上显示
  itinerary      TEXT NULL,                       -- 每天的行程，一天一行，详情页按行分段显示
  duration_days  INT NOT NULL,                    -- 一共几天
  base_price     DECIMAL(12,2) NOT NULL,          -- 每人价格
  image_url      VARCHAR(500) NULL,               -- 图片地址
  is_active      BOOLEAN NOT NULL DEFAULT TRUE,   -- 是否启用；停用后列表里不显示、不能订
  -- 目的地必须存在；目的地还有套餐时不能删
  CONSTRAINT fk_tour_packages_destination FOREIGN KEY (destination_id) REFERENCES destinations (destination_id) ON DELETE RESTRICT,
  -- 天数和价格都必须大于 0
  CONSTRAINT chk_tour_packages_duration   CHECK (duration_days > 0),
  CONSTRAINT chk_tour_packages_price      CHECK (base_price > 0)
);

-- package_schedules：套餐的出发日期（一个套餐有好几期），每期有固定的名额。
CREATE TABLE package_schedules (
  schedule_id     INT AUTO_INCREMENT PRIMARY KEY, -- 出发日期编号（一期一个编号）
  package_id      INT NOT NULL,                   -- 属于哪个套餐，引用 tour_packages
  start_date      DATE NOT NULL,                  -- 出发日期
  end_date        DATE NOT NULL,                  -- 结束日期
  total_slots     INT NOT NULL,                   -- 这一期总共收几个人
  available_slots INT NOT NULL DEFAULT 0,         -- 剩余名额：只由触发器修改（和航班的剩余座位一样）
  -- 套餐删除时它的出发日期一起删除（CASCADE）
  CONSTRAINT fk_schedules_package FOREIGN KEY (package_id) REFERENCES tour_packages (package_id) ON DELETE CASCADE,
  -- 结束日期不能早于出发日期（一日游时两者相同）
  CONSTRAINT chk_schedules_dates  CHECK (end_date >= start_date),
  -- 总名额大于 0，剩余名额在 0 和总名额之间；总名额改得比已售还少时被这条拦住
  CONSTRAINT chk_schedules_slots  CHECK (total_slots > 0 AND available_slots BETWEEN 0 AND total_slots),
  -- 详情页按「套餐 + 日期」列出各期，这个索引让它更快
  INDEX idx_schedules_package (package_id, start_date)
);


-- =====================================================================
-- 订单：订单主表、三种明细、旅客、订单与旅客的关联、付款
-- 一个订单（bookings 一行）可以同时包含机票、酒店、套餐，分别放在三张明细表里。
-- 订单一律不 DELETE，只把状态改成 cancelled：
--   MySQL 的级联删除不会触发触发器，如果直接删订单，占用的座位和名额就不会归还。
-- =====================================================================

-- bookings：订单主表，一行是客户的一次下单。
CREATE TABLE bookings (
  booking_id   INT AUTO_INCREMENT PRIMARY KEY,    -- 订单编号（系统内部用）
  booking_code VARCHAR(20) NOT NULL,              -- 给客户看的订单号，后端生成，如 BK20261017A3F9C2
  user_id      INT NOT NULL,                      -- 下单的客户，引用 users
  total_amount DECIMAL(12,2) NOT NULL DEFAULT 0,  -- 订单总额，等于所有明细的 subtotal 之和（后端算好再存）
  -- 订单状态：pending 待付款 → confirmed 已付款 → completed 行程结束；pending 或 confirmed 时可以取消 → cancelled。
  -- 只能按这个顺序变，由触发器 trg_bookings_before_update 检查。
  status       ENUM('pending', 'confirmed', 'completed', 'cancelled') NOT NULL DEFAULT 'pending',
  created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,  -- 下单时间；收入报表按它的月份统计
  CONSTRAINT uq_bookings_code   UNIQUE (booking_code),       -- 订单号不能重复
  -- 下单的用户必须存在；用户有订单时不能删
  CONSTRAINT fk_bookings_user   FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE RESTRICT,
  -- 总额不能是负数
  CONSTRAINT chk_bookings_total CHECK (total_amount >= 0),
  -- 「我的订单」按用户查、按时间排序，用这个索引
  INDEX idx_bookings_user   (user_id, created_at),
  -- 后台订单列表按状态筛选、按时间排序，用这个索引
  INDEX idx_bookings_status (status, created_at)
);

-- 三张明细表的共同点：
--   每行是订单里的一项产品；subtotal 是下单时的价格 × 数量，之后产品改价也不影响已下的订单。
--   机票的乘客数、套餐的人数一律等于这个订单的旅客人数，由后端填，前端不传。
--   booking_id 用 CASCADE：万一订单被删，明细跟着删（正常流程不会删订单）。
--   产品用 RESTRICT：被订过的航班、房型、出发日期不能删，只能停用。

-- flight_bookings：订单里的机票。 
CREATE TABLE flight_bookings (
  id             INT AUTO_INCREMENT PRIMARY KEY,  -- 明细编号
  booking_id     INT NOT NULL,                    -- 属于哪个订单，引用 bookings
  flight_id      INT NOT NULL,                    -- 订的哪个航班，引用 flights
  num_passengers INT NOT NULL,                    -- 乘客人数（= 订单旅客数）
  subtotal       DECIMAL(12,2) NOT NULL,          -- 小计 = 票价 × 乘客人数
  CONSTRAINT fk_fb_booking        FOREIGN KEY (booking_id) REFERENCES bookings (booking_id) ON DELETE CASCADE,
  CONSTRAINT fk_fb_flight         FOREIGN KEY (flight_id)  REFERENCES flights (flight_id)   ON DELETE RESTRICT,
  -- 同一个订单不能重复订同一个航班
  CONSTRAINT uq_fb_booking_flight UNIQUE (booking_id, flight_id),
  -- 乘客至少 1 人，小计不能是负数
  CONSTRAINT chk_fb_passengers    CHECK (num_passengers > 0),
  CONSTRAINT chk_fb_subtotal      CHECK (subtotal >= 0)
);

-- hotel_bookings：订单里的酒店房间。一行 = 某种房型、某几晚、订几间。
CREATE TABLE hotel_bookings (
  id           INT AUTO_INCREMENT PRIMARY KEY,    -- 明细编号
  booking_id   INT NOT NULL,                      -- 属于哪个订单，引用 bookings
  room_type_id INT NOT NULL,                      -- 订的哪种房型，引用 room_types
  check_in     DATE NOT NULL,                     -- 入住日期
  check_out    DATE NOT NULL,                     -- 退房日期；住的晚数 = 退房日期 - 入住日期
  num_rooms    INT NOT NULL,                      -- 订几间
  subtotal     DECIMAL(12,2) NOT NULL,            -- 小计 = 每晚价格 × 晚数 × 间数
  CONSTRAINT fk_hb_booking   FOREIGN KEY (booking_id)   REFERENCES bookings (booking_id)     ON DELETE CASCADE,
  CONSTRAINT fk_hb_room_type FOREIGN KEY (room_type_id) REFERENCES room_types (room_type_id) ON DELETE RESTRICT,
  -- 退房必须晚于入住（至少住一晚）
  CONSTRAINT chk_hb_dates    CHECK (check_out > check_in),
  -- 至少订 1 间，小计不能是负数
  CONSTRAINT chk_hb_rooms    CHECK (num_rooms > 0),
  CONSTRAINT chk_hb_subtotal CHECK (subtotal >= 0),
  -- 触发器和搜索要按「房型 + 日期」数每晚已订了几间，用这个索引
  INDEX idx_hb_room_dates (room_type_id, check_in, check_out)
);

-- package_bookings：订单里的套餐。一行 = 某个套餐的某一期。
CREATE TABLE package_bookings (
  id          INT AUTO_INCREMENT PRIMARY KEY,     -- 明细编号
  booking_id  INT NOT NULL,                       -- 属于哪个订单，引用 bookings
  schedule_id INT NOT NULL,                       -- 订的哪一期，引用 package_schedules
  num_people  INT NOT NULL,                       -- 人数（= 订单旅客数）
  subtotal    DECIMAL(12,2) NOT NULL,             -- 小计 = 套餐每人价格 × 人数
  CONSTRAINT fk_pb_booking          FOREIGN KEY (booking_id)  REFERENCES bookings (booking_id)           ON DELETE CASCADE,
  CONSTRAINT fk_pb_schedule         FOREIGN KEY (schedule_id) REFERENCES package_schedules (schedule_id) ON DELETE RESTRICT,
  -- 同一个订单不能重复订同一期
  CONSTRAINT uq_pb_booking_schedule UNIQUE (booking_id, schedule_id),
  -- 至少 1 人，小计不能是负数
  CONSTRAINT chk_pb_people          CHECK (num_people > 0),
  CONSTRAINT chk_pb_subtotal        CHECK (subtotal >= 0)
);

-- travelers：旅客（实际出行的人，可以不是下单的用户本人）。
-- 同一个人会出现在多个订单里，所以按护照号复用同一行，表里不存订单编号；
-- 订单和旅客是多对多关系，靠下面的 booking_travelers 连接。
CREATE TABLE travelers (
  traveler_id   INT AUTO_INCREMENT PRIMARY KEY,   -- 旅客编号
  full_name     VARCHAR(100) NOT NULL,            -- 姓名（和护照上一致）
  passport_no   VARCHAR(20) NOT NULL,             -- 护照号
  date_of_birth DATE NOT NULL,                    -- 出生日期
  CONSTRAINT uq_travelers_passport UNIQUE (passport_no)  -- 一个护照号只对应一位旅客
);

-- booking_travelers：订单和旅客的关联表，一行 =「某个订单里有某位旅客」。
-- 一个订单有多位旅客，一位旅客也可以出现在多个订单里。
CREATE TABLE booking_travelers (
  booking_id  INT NOT NULL,                       -- 订单编号，引用 bookings
  traveler_id INT NOT NULL,                       -- 旅客编号，引用 travelers
  -- 联合主键：两列合起来唯一，同一位旅客不会在同一个订单里出现两次。整个库里只有这张表用联合主键。
  PRIMARY KEY (booking_id, traveler_id),
  CONSTRAINT fk_bt_booking  FOREIGN KEY (booking_id)  REFERENCES bookings (booking_id)   ON DELETE CASCADE,
  CONSTRAINT fk_bt_traveler FOREIGN KEY (traveler_id) REFERENCES travelers (traveler_id) ON DELETE RESTRICT
);

-- payments：付款记录。一个订单可以有多条（例如先失败一次再成功），成功的只能有一条（由触发器保证）。
CREATE TABLE payments (
  payment_id INT AUTO_INCREMENT PRIMARY KEY,      -- 付款编号
  booking_id INT NOT NULL,                        -- 给哪个订单付款，引用 bookings
  amount     DECIMAL(12,2) NOT NULL,              -- 金额，必须等于订单总额（触发器检查）
  method     ENUM('card', 'ewallet', 'transfer') NOT NULL,           -- 付款方式：信用卡、电子钱包、转账
  status     ENUM('pending', 'success', 'failed') NOT NULL,          -- 付款结果；模拟付款只用 success 和 failed
  paid_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,            -- 付款时间
  -- RESTRICT：有付款记录的订单不能删
  CONSTRAINT fk_payments_booking FOREIGN KEY (booking_id) REFERENCES bookings (booking_id) ON DELETE RESTRICT,
  -- 金额必须大于 0
  CONSTRAINT chk_payments_amount CHECK (amount > 0),
  -- 订单详情页查这个订单的付款记录，用这个索引
  INDEX idx_payments_booking (booking_id, status)
);


-- =====================================================================
-- 评价
-- =====================================================================

-- reviews：客户对套餐的评价。只有完成过这个套餐行程的客户才能评（触发器检查）。
CREATE TABLE reviews (
  review_id  INT AUTO_INCREMENT PRIMARY KEY,      -- 评价编号
  user_id    INT NOT NULL,                        -- 谁写的，引用 users
  package_id INT NOT NULL,                        -- 评的哪个套餐，引用 tour_packages
  rating     TINYINT NOT NULL,                    -- 评分，1 到 5 星
  comment    TEXT NULL,                           -- 评论内容，可以只打分不写字
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,  -- 评价时间
  -- 每人每个套餐只能评一次
  CONSTRAINT uq_reviews_user_package UNIQUE (user_id, package_id),
  -- 用户有评价时不能删；套餐删除时它的评价一起删除
  CONSTRAINT fk_reviews_user         FOREIGN KEY (user_id)    REFERENCES users (user_id)            ON DELETE RESTRICT,
  CONSTRAINT fk_reviews_package      FOREIGN KEY (package_id) REFERENCES tour_packages (package_id) ON DELETE CASCADE,
  -- 评分只能是 1 到 5
  CONSTRAINT chk_reviews_rating      CHECK (rating BETWEEN 1 AND 5)
);
