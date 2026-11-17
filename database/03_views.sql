-- =====================================================================
-- 03_views.sql —— TravelGo 视图
--
-- 视图是什么：一条起了名字、存在数据库里的 SELECT。查视图就像查一张表，
--   但它不存数据，每次查询都按当时各张表里的数据实时算一遍。
--   好处是复杂的 JOIN 和汇总只写一次，报表、后端、存储过程、事件都直接用。
-- 作用：建 4 个视图，给报表、列表页、存储过程和事件共用。
-- 执行时机：在 02_seed.sql 之后（视图不依赖数据，放在这里只是按 init_all.sql 的顺序）。
-- CREATE OR REPLACE：视图已存在就替换，所以本文件可以单独重跑。
-- 顺序：v_monthly_revenue 要用到 v_booking_items，所以 v_booking_items 先建。
-- =====================================================================

USE travelgo;


-- ---------------------------------------------------------------------
-- v_booking_items：把三种订单明细合成同一种形状
-- 每行是订单里的一项产品，列是：订单编号、类型（flight / hotel / package）、小计、开始日期、结束日期。
-- 谁在用：
--   v_monthly_revenue 按类型统计收入；
--   存储过程 sp_cancel_booking 取最早的开始日期，判断行程是否已开始；
--   事件 ev_complete_finished_bookings 取最晚的结束日期，判断行程是否已结束；
--   「我的订单」查询取行程起止日期。
-- 注意：这里不按订单状态过滤，已取消订单的明细也在里面；算收入时要自己加状态条件。
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_booking_items AS
-- 机票：开始和结束日期取起飞、到达时间的日期部分（DATE() 去掉时分秒）
SELECT fb.booking_id, 'flight' AS item_type, fb.subtotal,
       DATE(f.depart_time) AS start_date, DATE(f.arrive_time) AS end_date
  FROM flight_bookings fb
  JOIN flights f ON f.flight_id = fb.flight_id     -- 明细里只有航班编号，日期要从航班表取
-- UNION ALL：把上下几个 SELECT 的结果直接拼在一起（列数和顺序要一致，列名用第一个 SELECT 的）
UNION ALL
-- 酒店：入住日期就是开始，退房日期就是结束，明细表里本来就有
SELECT hb.booking_id, 'hotel', hb.subtotal, hb.check_in, hb.check_out
  FROM hotel_bookings hb
UNION ALL
-- 套餐：日期在出发日期表里，按出发日期编号取
SELECT pb.booking_id, 'package', pb.subtotal, s.start_date, s.end_date
  FROM package_bookings pb
  JOIN package_schedules s ON s.schedule_id = pb.schedule_id;


-- ---------------------------------------------------------------------
-- v_monthly_revenue：每个月、每种产品的订单数和收入
-- 每行是「某个月 + 某种产品」，列是：月份（如 2026-07）、类型、订单数、收入。
-- 只算 confirmed 和 completed 的订单（待付款和已取消的不算收入），按下单月份归属。
-- 谁在用：Dashboard 的近 12 个月收入折线图、收入构成饼图，报表页的月收入（报告 Q12）。
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_monthly_revenue AS
SELECT DATE_FORMAT(b.created_at, '%Y-%m') AS month,   -- 下单时间格式化成「年-月」
       i.item_type,
       COUNT(DISTINCT b.booking_id) AS bookings,      -- 这个月有几个订单包含这种产品；同一订单有两张机票也只算一次
       SUM(i.subtotal) AS revenue                     -- 这种产品的小计合计
  FROM bookings b
  JOIN v_booking_items i ON i.booking_id = b.booking_id   -- 每个订单接上它的所有明细
 WHERE b.status IN ('confirmed', 'completed')
 GROUP BY DATE_FORMAT(b.created_at, '%Y-%m'), i.item_type;  -- 按「月份 + 类型」分组汇总


-- ---------------------------------------------------------------------
-- v_package_stats：每个套餐一行，基本信息加上统计数字
-- 列是：套餐编号、名称、目的地编号、城市、国家、天数、每人价格、图片、是否启用、
--       平均分、评价数、售出人数、收入。
-- 做法：先在两个子查询里分别按套餐汇总评价和销量，再用 LEFT JOIN 接到套餐表上。
--   LEFT JOIN 保留左边（套餐表）的每一行，右边没有对应数据时补 NULL，
--   所以没有评价或没卖出的套餐也会出现；再用 COALESCE 把 NULL 换成 0。
--   注意：没有评价的套餐平均分显示 0，前端要看 review_count = 0 显示「暂无评价」而不是 0 星。
-- 谁在用：前台套餐列表（报告 Q4）、首页推荐套餐、报表的畅销套餐（Q13）；
--         后端把它映射成只读模型 PackageStats。
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_package_stats AS
SELECT p.package_id, p.title, p.destination_id, d.city, d.country,
       p.duration_days, p.base_price, p.image_url, p.is_active,
       COALESCE(r.avg_rating, 0)   AS avg_rating,      -- 平均分，保留 1 位小数
       COALESCE(r.review_count, 0) AS review_count,    -- 评价条数
       COALESCE(s.people_sold, 0)  AS people_sold,     -- 售出人数
       COALESCE(s.revenue, 0)      AS revenue          -- 收入
  FROM tour_packages p
  JOIN destinations d ON d.destination_id = p.destination_id   -- 取城市和国家名
  -- 子查询 r：每个套餐的平均分和评价数
  LEFT JOIN (SELECT package_id, ROUND(AVG(rating), 1) AS avg_rating, COUNT(*) AS review_count
               FROM reviews GROUP BY package_id) r ON r.package_id = p.package_id
  -- 子查询 s：每个套餐的售出人数和收入，只算 confirmed 和 completed 的订单。
  -- 订单明细里记的是出发日期编号，要先经过出发日期表找到套餐编号，再按套餐汇总。
  LEFT JOIN (SELECT ps.package_id, SUM(pb.num_people) AS people_sold, SUM(pb.subtotal) AS revenue
               FROM package_bookings pb
               JOIN package_schedules ps ON ps.schedule_id = pb.schedule_id
               JOIN bookings b ON b.booking_id = pb.booking_id
              WHERE b.status IN ('confirmed', 'completed')
              GROUP BY ps.package_id) s ON s.package_id = p.package_id;


-- ---------------------------------------------------------------------
-- v_flight_load：每个航班的已售座位和满座率
-- 列是：航班编号、航空公司二字码、航班号、出发机场、到达机场、起飞时间、总座位、已售座位、满座率（%）。
-- 已售 = 总座位 - 剩余座位（剩余座位由触发器维护，取消的订单已经还回去了）。
-- 谁在用：报表页的航班满座率（报告 Q15）。
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_flight_load AS
SELECT f.flight_id, a.code AS airline_code, f.flight_no,
       o.airport_code AS origin, d.airport_code AS destination,
       f.depart_time, f.total_seats,
       f.total_seats - f.available_seats AS seats_sold,
       -- 满座率 = 已售 ÷ 总座位 × 100，保留 1 位小数
       ROUND((f.total_seats - f.available_seats) * 100 / f.total_seats, 1) AS load_factor_pct
  FROM flights f
  JOIN airlines a     ON a.airline_id = f.airline_id
  -- destinations 表接两次：一次当出发城市（别名 o），一次当到达城市（别名 d）
  JOIN destinations o ON o.destination_id = f.origin_id
  JOIN destinations d ON d.destination_id = f.dest_id;
