-- =====================================================================
-- report_queries.sql —— TravelGo 报告用查询 Q1–Q21
--
-- 作用：课程报告要求至少 10 条体现系统功能的查询，这里有 21 条，每条都对应系统里的一个页面，
--   报告附录直接用这份。后端对应的接口执行的也是同样的 SQL。
-- 参数：写成 @变量（MySQL 的会话变量），先用 SET 赋值，再在查询里使用，在 Workbench 里可以直接运行。
--   后端用 SQLAlchemy 的 text() 执行时，把 @x 换成 :x，参数由代码传进来。
-- 用法：一条一条执行（Workbench 里光标放在语句上按 Ctrl+Enter），不要整个文件一次跑完：
--   Q6–Q8、Q10、Q11 会改数据，Q11 的 DELETE 会故意报错（1451）。
--   跑完这几条想恢复原样，就重跑 init_all.sql。
-- 下面的参数值都按 02_seed.sql 的测试数据选好了，执行后能看到有意义的结果。
-- 每条开头的格式：编号 用途｜用在哪个页面｜用到的 SQL 知识点
-- =====================================================================

USE travelgo;


-- =====================================================================
-- Q1 机票搜索｜机票搜索结果页｜四表 JOIN + 索引
-- 按出发城市、到达城市、日期、人数找航班，按价格从低到高排。
-- 日期写成「大于等于当天、小于第二天」，索引 idx_flights_search 的三列（出发地、目的地、起飞时间）都能用上。
-- 如果写 DATE(depart_time) = @day，字段外面套了函数，索引只能用到前两列：
-- 先找到这条航线的全部航班，再一行行算 DATE() 去筛日期。
-- 在 SELECT 前加 EXPLAIN 对比：范围写法 key_len = 13、rows = 1；DATE() 写法 key_len = 8、rows = 7。
-- =====================================================================
SET @origin = 1, @dest = 2, @day = '2026-11-05', @people = 2;   -- 雅加达 → 东京，11 月 5 日，2 人
SELECT f.flight_id, a.name AS airline, f.flight_no,
       o.airport_code AS origin, d.airport_code AS destination,
       f.depart_time, f.arrive_time, f.price, f.available_seats
  FROM flights f
  JOIN airlines a     ON a.airline_id = f.airline_id          -- 取航空公司名
  JOIN destinations o ON o.destination_id = f.origin_id       -- 取出发机场代码（destinations 用别名 o）
  JOIN destinations d ON d.destination_id = f.dest_id         -- 取到达机场代码（destinations 再接一次，别名 d）
 WHERE f.origin_id = @origin
   AND f.dest_id = @dest
   AND f.depart_time >= @day                                  -- 当天 00:00 之后起飞
   AND f.depart_time <  @day + INTERVAL 1 DAY                 -- 第二天 00:00 之前起飞
   AND f.is_active = TRUE                                     -- 停用的航班不显示
   AND f.available_seats >= @people                           -- 剩余座位够这么多人
 ORDER BY f.price;

-- =====================================================================
-- Q2 有空房的酒店｜酒店搜索页｜递归 CTE + GROUP BY + MAX
-- 找某个城市在某几晚有空房的酒店，每家显示最低价和剩余房间数。
-- WITH 后面定义了三个临时结果（CTE），后一个可以用前一个，最后的 SELECT 再用它们：
--   nights：把入住到退房前一天的每一晚列出来，每晚一行（RECURSIVE 表示它会引用自己，一行行往下生成）
--   nightly：每种房型每晚已经订出去几间
--   peak：每种房型在这几晚里最忙的那一晚订出去几间；剩余房间 = 总间数 - 最忙那晚的已订数
-- 和触发器一样是逐晚算的，搜索结果和下单时的检查结论一致。
-- =====================================================================
SET @destination = 2, @check_in = '2026-11-05', @check_out = '2026-11-10', @rooms = 1;   -- 东京，住 5 晚，1 间
WITH RECURSIVE nights AS (
  SELECT CAST(@check_in AS DATE) AS night                                            -- 第一行：入住那晚
  UNION ALL
  SELECT night + INTERVAL 1 DAY FROM nights WHERE night + INTERVAL 1 DAY < @check_out  -- 每次加一天，直到退房前一晚
),
nightly AS (
  -- 一个订单「入住 <= 这一晚，且退房 > 这一晚」就是这晚住着；取消的不算
  SELECT hb.room_type_id, n.night, SUM(hb.num_rooms) AS rooms_booked
    FROM nights n
    JOIN hotel_bookings hb ON hb.check_in <= n.night AND hb.check_out > n.night
    JOIN bookings b        ON b.booking_id = hb.booking_id AND b.status <> 'cancelled'
   GROUP BY hb.room_type_id, n.night
),
peak AS (
  SELECT room_type_id, MAX(rooms_booked) AS max_booked
    FROM nightly
   GROUP BY room_type_id
)
SELECT h.hotel_id, h.name, h.star_rating,
       MIN(rt.price_per_night) AS price_from,                          -- 起价：这家酒店有空房的房型里最便宜的
       SUM(rt.total_rooms - COALESCE(p.max_booked, 0)) AS rooms_left   -- 这家酒店各房型剩余间数之和
  FROM hotels h
  JOIN room_types rt ON rt.hotel_id = h.hotel_id
  LEFT JOIN peak p   ON p.room_type_id = rt.room_type_id   -- 没人订的房型在 peak 里没有行，LEFT JOIN 保留它，已订数按 0 算
 WHERE h.destination_id = @destination
   AND h.is_active = TRUE
   AND rt.total_rooms - COALESCE(p.max_booked, 0) >= @rooms        -- 只留剩余间数够用的房型
 GROUP BY h.hotel_id, h.name, h.star_rating                        -- 一家酒店一行
 ORDER BY price_from;

-- =====================================================================
-- Q3 每种房型的剩余房间｜酒店详情页｜递归 CTE + LEFT JOIN + MAX
-- 和 Q2 一样逐晚算，但不汇总成酒店，而是列出这家酒店每种房型在这几晚还剩几间。
-- 剩余为 0 的房型也要显示（页面上灰掉），所以不加「剩余 >= 间数」的条件。
-- =====================================================================
SET @hotel = 1, @check_in = '2026-11-05', @check_out = '2026-11-10';   -- 新宿酒店，住 5 晚
WITH RECURSIVE nights AS (
  SELECT CAST(@check_in AS DATE) AS night
  UNION ALL
  SELECT night + INTERVAL 1 DAY FROM nights WHERE night + INTERVAL 1 DAY < @check_out
),
nightly AS (
  SELECT hb.room_type_id, n.night, SUM(hb.num_rooms) AS rooms_booked
    FROM nights n
    JOIN hotel_bookings hb ON hb.check_in <= n.night AND hb.check_out > n.night
    JOIN bookings b        ON b.booking_id = hb.booking_id AND b.status <> 'cancelled'
   GROUP BY hb.room_type_id, n.night
)
SELECT rt.room_type_id, rt.name, rt.capacity, rt.price_per_night,
       rt.total_rooms - COALESCE(MAX(nl.rooms_booked), 0) AS rooms_left   -- 总间数 - 最忙那晚的已订数
  FROM room_types rt
  LEFT JOIN nightly nl ON nl.room_type_id = rt.room_type_id   -- 没人订的房型也保留
 WHERE rt.hotel_id = @hotel
 GROUP BY rt.room_type_id, rt.name, rt.capacity, rt.price_per_night, rt.total_rooms   -- 一种房型一行
 ORDER BY rt.price_per_night;

-- =====================================================================
-- Q4 套餐列表和评分｜套餐列表页｜视图 v_package_stats
-- 按价格范围、天数范围筛选启用中的套餐，评分高的排前面，评分一样时卖得多的排前面。
-- 平均分、评价数、销量都在视图里算好了，这里只需要筛选和排序。
-- =====================================================================
SET @min_price = 0, @max_price = 15000000, @min_days = 1, @max_days = 7;   -- 1500 万以内、1–7 天
SELECT package_id, title, city, duration_days, base_price, avg_rating, review_count
  FROM v_package_stats
 WHERE is_active = TRUE AND base_price BETWEEN @min_price AND @max_price   -- BETWEEN 包含两端
   AND duration_days BETWEEN @min_days AND @max_days
 ORDER BY avg_rating DESC, people_sold DESC;                              -- DESC 是从大到小

-- =====================================================================
-- Q5 套餐的出发日期｜套餐详情页｜WHERE + ORDER BY
-- 列出某个套餐今天以后出发的各期和剩余名额，按日期排；已经出发的不显示（也订不了）。
-- =====================================================================
SET @package = 1;   -- 东京套餐
SELECT schedule_id, start_date, end_date, available_slots
  FROM package_schedules
 WHERE package_id = @package AND start_date > CURDATE()   -- CURDATE() 是今天的日期
 ORDER BY start_date;

-- =====================================================================
-- Q6 下单｜结账页｜事务里的多条 INSERT，触发器检查库存（会改数据）
-- 这是后端 ORM 下单时在一个事务里发出的语句：要么全部成功，要么全部撤销。
-- 订单内容：2 位旅客——Andi（旅客 1，已存在）+ Rina（新旅客）；
--   机票 GA874 6,500,000 × 2 人 + 新宿 Deluxe 2,500,000 × 5 晚 = 25,500,000。
-- 插入机票和酒店明细时，触发器会检查座位和每晚的房间，并扣掉座位。
-- =====================================================================
START TRANSACTION;                                           -- 开始事务：下面的修改先不生效
-- 1. 订单主表，状态默认是 pending
INSERT INTO bookings (booking_code, user_id, total_amount) VALUES ('BK20261017A3F9C2', 2, 25500000);
SET @bk = LAST_INSERT_ID();                                  -- 记下刚插入的订单编号，后面的明细要用
-- 2. 新旅客 Rina
INSERT INTO travelers (full_name, passport_no, date_of_birth) VALUES ('Rina Putri', 'C3456789', '1998-11-03');
-- 3. 把两位旅客挂到订单上：旅客 1 是已有的 Andi，LAST_INSERT_ID() 是刚插入的 Rina
INSERT INTO booking_travelers (booking_id, traveler_id) VALUES (@bk, 1), (@bk, LAST_INSERT_ID());
-- 4. 机票明细：航班 20（GA874 2026-11-05），2 人；触发器在这里检查并扣座位
INSERT INTO flight_bookings (booking_id, flight_id, num_passengers, subtotal) VALUES (@bk, 20, 2, 13000000);
-- 5. 酒店明细：房型 2（新宿 Deluxe），11 月 5 日到 10 日，1 间；触发器在这里逐晚检查房间
INSERT INTO hotel_bookings (booking_id, room_type_id, check_in, check_out, num_rooms, subtotal)
VALUES (@bk, 2, '2026-11-05', '2026-11-10', 1, 12500000);
COMMIT;                                                      -- 提交：以上修改一起生效

-- =====================================================================
-- Q7 付款｜结账页｜INSERT + 触发器（会改数据，接着 Q6 执行）
-- 插入一条成功的付款，金额等于订单总额。
-- 付款前的触发器检查订单是 pending、金额正确；付款后的触发器把订单改成 confirmed。
-- 第二条 SELECT 用来确认状态已经变成 confirmed。
-- =====================================================================
INSERT INTO payments (booking_id, amount, method, status) VALUES (@bk, 25500000, 'ewallet', 'success');
SELECT booking_code, status FROM bookings WHERE booking_id = @bk;

-- =====================================================================
-- Q8 取消订单｜订单详情页｜CALL 存储过程（会改数据，接着 Q7 执行）
-- 以 Andi（用户 2，非管理员）的身份取消刚才的订单。
-- 存储过程检查订单归属、状态和是否已出发，再改成 cancelled；触发器把座位还回去。
-- 第二条 SELECT 用来确认订单已取消，航班的剩余座位也加回来了。
-- =====================================================================
CALL sp_cancel_booking(@bk, 2, FALSE);
SELECT b.status, f.available_seats
  FROM bookings b JOIN flight_bookings fb ON fb.booking_id = b.booking_id JOIN flights f ON f.flight_id = fb.flight_id
 WHERE b.booking_id = @bk;

-- =====================================================================
-- Q9 我的订单｜我的订单页｜视图 + GROUP_CONCAT + COUNT(DISTINCT)
-- 列出某个客户的所有订单，每个订单一行：订单号、下单时间、状态、总额、包含哪几类产品、行程起止日期、旅客人数。
-- 一个订单接上明细（可能多行）和旅客（可能多行）后会变成「明细数 × 旅客数」行，
-- 所以计数和拼接都要用 DISTINCT 去重，再按订单 GROUP BY 合成一行。
-- =====================================================================
SET @user = 3;   -- Siti
SELECT b.booking_id, b.booking_code, b.created_at, b.status, b.total_amount,
       GROUP_CONCAT(DISTINCT i.item_type ORDER BY i.item_type) AS item_types,   -- 把类型拼成一个字符串，如 flight,hotel
       MIN(i.start_date) AS trip_start, MAX(i.end_date) AS trip_end,          -- 最早开始、最晚结束
       COUNT(DISTINCT bt.traveler_id) AS travelers                            -- 旅客人数
  FROM bookings b
  JOIN v_booking_items i    ON i.booking_id = b.booking_id      -- 接上所有明细
  JOIN booking_travelers bt ON bt.booking_id = b.booking_id     -- 接上所有旅客
 WHERE b.user_id = @user
 GROUP BY b.booking_id
 ORDER BY b.created_at DESC;                                    -- 最新的订单在最上面

-- =====================================================================
-- Q10 后台修改航班｜航班管理｜UPDATE + 触发器（会改数据）
-- 管理员把航班 20 的票价改成 6,800,000、总座位从 36 改成 200。
-- 触发器让剩余座位跟着加 164（已售座位数不变）。前后两条 SELECT 用来对比。
-- =====================================================================
SET @flight = 20;   -- GA874 2026-11-05
SELECT total_seats, available_seats FROM flights WHERE flight_id = @flight;
UPDATE flights SET price = 6800000, total_seats = 200 WHERE flight_id = @flight;
SELECT total_seats, available_seats FROM flights WHERE flight_id = @flight;

-- =====================================================================
-- Q11 停用套餐、删除目的地｜套餐管理、目的地管理｜UPDATE；DELETE 被外键拒绝（会改数据）
-- 规则：有订单的产品只停用、不删除。
-- 第一条：停用套餐 3，前台就搜不到、订不了，但历史订单和评价都还在。
-- 第二条：删除泗水（目的地 5）。还有航班和酒店引用它，外键 RESTRICT 会拒绝，报 1451。
-- =====================================================================
UPDATE tour_packages SET is_active = FALSE WHERE package_id = 3;
DELETE FROM destinations WHERE destination_id = 5;

-- =====================================================================
-- Q12 按产品类型的月收入｜报表页、Dashboard｜视图 + CASE WHEN 行转列
-- 视图 v_monthly_revenue 里每月每种产品一行；这里把它转成每月一行、三种产品各一列，再加一列合计。
-- 做法：按月分组，SUM(CASE WHEN 类型 = 'flight' THEN 收入 ELSE 0 END) 只把机票的收入加起来，其余两列同理。
-- =====================================================================
SELECT month,
       SUM(CASE WHEN item_type = 'flight'  THEN revenue ELSE 0 END) AS flights,
       SUM(CASE WHEN item_type = 'hotel'   THEN revenue ELSE 0 END) AS hotels,
       SUM(CASE WHEN item_type = 'package' THEN revenue ELSE 0 END) AS packages,
       SUM(revenue) AS total
  FROM v_monthly_revenue
 WHERE month BETWEEN '2026-01' AND '2026-12'   -- 月份是「年-月」格式的字符串，可以直接比较大小
 GROUP BY month
 ORDER BY month;

-- =====================================================================
-- Q13 畅销套餐 Top 5｜报表页｜视图 + ORDER BY + LIMIT
-- 按售出人数从多到少排，人数一样时收入高的排前面，只取前 5 个。
-- =====================================================================
SELECT title, city, people_sold, revenue, avg_rating
  FROM v_package_stats
 ORDER BY people_sold DESC, revenue DESC
 LIMIT 5;

-- =====================================================================
-- Q14 热门目的地 Top 5｜首页、报表页｜UNION ALL 派生表 + COUNT(DISTINCT)
-- 统计每个城市被多少个有效订单（confirmed、completed）去过，取前 5。
-- 一个订单只要有航班飞往、酒店位于或套餐去往某个城市，就算这个城市一次；
-- 同一订单对同一城市有好几项（例如机票加酒店），COUNT(DISTINCT) 保证只算一次。
-- 返程航班飞往雅加达，所以雅加达也会被算进去。
-- 排序多加一个城市名：订单数相同的城市（测试数据里有 4 个城市并列 3 单）按城市名排，
-- 否则 LIMIT 5 截到哪几个城市不固定，每次运行结果可能不一样，也可能和网页上显示的不一致。
-- =====================================================================
SELECT d.city, d.country, COUNT(DISTINCT x.booking_id) AS bookings
  FROM (
        -- 派生表 x：把三种明细都变成（订单编号, 城市编号）两列，再拼在一起
        -- 机票：到达城市
        SELECT fb.booking_id, f.dest_id AS destination_id
          FROM flight_bookings fb JOIN flights f ON f.flight_id = fb.flight_id
        UNION ALL
        -- 酒店：明细 → 房型 → 酒店 → 所在城市
        SELECT hb.booking_id, h.destination_id
          FROM hotel_bookings hb
          JOIN room_types rt ON rt.room_type_id = hb.room_type_id
          JOIN hotels h      ON h.hotel_id = rt.hotel_id
        UNION ALL
        -- 套餐：明细 → 出发日期 → 套餐 → 目的地
        SELECT pb.booking_id, p.destination_id
          FROM package_bookings pb
          JOIN package_schedules s ON s.schedule_id = pb.schedule_id
          JOIN tour_packages p     ON p.package_id = s.package_id
       ) x
  JOIN bookings b     ON b.booking_id = x.booking_id AND b.status IN ('confirmed', 'completed')   -- 只算有效订单
  JOIN destinations d ON d.destination_id = x.destination_id                                       -- 取城市名
 GROUP BY d.destination_id, d.city, d.country
 ORDER BY bookings DESC, d.city   -- 订单数相同时按城市名排，结果才固定
 LIMIT 5;

-- =====================================================================
-- Q15 航班满座率｜报表页｜视图 v_flight_load
-- 列出一段时间内起飞的航班，按满座率从高到低排。已售座位和满座率都在视图里算好了。
-- =====================================================================
SET @date_from = '2026-01-01', @date_to = '2026-12-31 23:59:59';   -- 2026 全年
SELECT flight_no, origin, destination, depart_time, total_seats, seats_sold, load_factor_pct
  FROM v_flight_load
 WHERE depart_time BETWEEN @date_from AND @date_to
 ORDER BY load_factor_pct DESC;

-- =====================================================================
-- Q16 酒店月入住率｜报表页｜两个派生表 + LEAST / GREATEST
-- 入住率 = 本月卖出的间夜数 ÷ 本月可卖的间夜数 × 100。一间房住一晚算 1 个间夜。
--   可卖（派生表 cap）：这家酒店所有房型的总间数 × 本月天数。
--   卖出（派生表 sold）：本月有效订单住的间夜数。跨月的住宿只算落在本月的那几晚：
--     起点取「入住日期」和「月初」里较晚的（GREATEST），终点取「退房日期」和「下月初」里较早的（LEAST），
--     两者相差的天数 × 间数就是落在本月的间夜数。
-- =====================================================================
SET @month_start = '2026-07-01';                      -- 统计 7 月
SET @month_end = @month_start + INTERVAL 1 MONTH;     -- 下月初 8 月 1 日（不含）
SELECT h.name,
       cap.room_nights AS room_nights_available,
       COALESCE(sold.room_nights, 0) AS room_nights_sold,
       ROUND(COALESCE(sold.room_nights, 0) * 100 / cap.room_nights, 1) AS occupancy_pct
  FROM hotels h
  -- 每家酒店本月可卖的间夜数
  JOIN (SELECT hotel_id, SUM(total_rooms) * DATEDIFF(@month_end, @month_start) AS room_nights
          FROM room_types GROUP BY hotel_id) cap ON cap.hotel_id = h.hotel_id
  -- 每家酒店本月卖出的间夜数；本月一晚都没卖出的酒店在这里没有行，LEFT JOIN 保留它，按 0 算
  LEFT JOIN (SELECT rt.hotel_id,
                    SUM(hb.num_rooms * DATEDIFF(LEAST(hb.check_out, @month_end),
                                                GREATEST(hb.check_in, @month_start))) AS room_nights
               FROM hotel_bookings hb
               JOIN room_types rt ON rt.room_type_id = hb.room_type_id
               JOIN bookings b    ON b.booking_id = hb.booking_id AND b.status IN ('confirmed', 'completed')
              WHERE hb.check_in < @month_end AND hb.check_out > @month_start   -- 只取和本月有重叠的住宿
              GROUP BY rt.hotel_id) sold ON sold.hotel_id = h.hotel_id
 ORDER BY occupancy_pct DESC;

-- =====================================================================
-- Q17 Dashboard 统计卡片｜Dashboard｜四个标量子查询
-- 一次查出 Dashboard 顶部的 4 个数字。每个括号是一个只返回一个值的子查询（标量子查询）：
--   今日订单数、本月收入（只算 confirmed 和 completed）、客户总数、待付款订单数。
-- DATE_FORMAT(CURDATE(), '%Y-%m-01') 得到本月 1 号。
-- 「今日」「本月」都写成「>= 起点 且 < 终点」：只写起点的话，下单时间在以后的订单也会被算进来
--   （测试数据里有几个 11 月下单的订单，为了 12 月演示时它们已是过去；在 10 月运行时它们还在「未来」）。
-- =====================================================================
SELECT (SELECT COUNT(*) FROM bookings
         WHERE created_at >= CURDATE()                                          -- 今天 00:00 起
           AND created_at <  CURDATE() + INTERVAL 1 DAY) AS bookings_today,     -- 到明天 00:00 前
       (SELECT COALESCE(SUM(total_amount), 0) FROM bookings
         WHERE status IN ('confirmed', 'completed')
           AND created_at >= DATE_FORMAT(CURDATE(), '%Y-%m-01')                       -- 本月 1 号起
           AND created_at <  DATE_FORMAT(CURDATE(), '%Y-%m-01') + INTERVAL 1 MONTH    -- 到下月 1 号前
       ) AS revenue_this_month,
       (SELECT COUNT(*) FROM users WHERE role = 'customer') AS customers,
       (SELECT COUNT(*) FROM bookings WHERE status = 'pending') AS pending_bookings;

-- =====================================================================
-- Q18 低库存提醒｜Dashboard｜UNION ALL
-- 把两种「快卖完」的产品拼成一个列表，剩余最少的排最前面：
--   还没起飞、启用中、剩余不到 5 座的航班；
--   还没出发、套餐启用中、剩余不到 3 个名额的出发日期。
-- 两段 SELECT 的列要对应：类型、名称（航班号或套餐名加日期）、剩余数量。
-- =====================================================================
SELECT 'flight' AS kind, CONCAT(f.flight_no, ' ', DATE_FORMAT(f.depart_time, '%Y-%m-%d')) AS item,
       f.available_seats AS left_count
  FROM flights f
 WHERE f.depart_time > NOW() AND f.is_active = TRUE AND f.available_seats < 5
UNION ALL
SELECT 'package', CONCAT(p.title, ' ', s.start_date), s.available_slots
  FROM package_schedules s
  JOIN tour_packages p ON p.package_id = s.package_id
 WHERE s.start_date > CURDATE() AND p.is_active = TRUE AND s.available_slots < 3
 ORDER BY left_count;   -- 对拼好的整个结果排序

-- =====================================================================
-- Q19 客户消费排行｜报表页｜窗口函数 RANK()
-- 每个客户一行：有效订单数、消费总额、排名。
-- 先 GROUP BY 算出每人的订单数和消费，再用窗口函数 RANK() OVER (ORDER BY 消费 DESC) 排名；
-- 窗口函数不会把行合并，只是给每行多算一列。消费相同的人名次相同，下一名会跳号（如 1、1、3）。
-- =====================================================================
SELECT u.full_name, COUNT(*) AS bookings, SUM(b.total_amount) AS spent,
       RANK() OVER (ORDER BY SUM(b.total_amount) DESC) AS spend_rank
  FROM users u
  JOIN bookings b ON b.user_id = u.user_id
 WHERE b.status IN ('confirmed', 'completed')   -- 只算有效订单
 GROUP BY u.user_id, u.full_name;

-- =====================================================================
-- Q20 机票低价日历｜机票搜索结果页顶部｜GROUP BY DATE() + MIN + 范围条件走索引
-- 一条航线在连续 7 天里，每天能订的航班的最低价和班次数。
-- 7 天从「所选日期的前 3 天」开始，但不早于今天：GREATEST 取两者中较晚的那个。
-- 日期条件写成范围（>= 起点 且 < 起点 + 7 天），和 Q1 一样能用上索引 idx_flights_search 的三列；
-- GROUP BY DATE(f.depart_time) 把同一天的航班分成一组，MIN 取每组最低价，COUNT(*) 数每组几班。
-- 没有航班的日子查不出来，后端再按 7 天补成空的一格（前端显示「—」）。
-- =====================================================================
SET @origin = 1, @dest = 2, @day = '2026-12-17', @people = 1;   -- 雅加达 → 东京，12 月 17 日前后，1 人
SET @start = GREATEST(CAST(@day AS DATE) - INTERVAL 3 DAY, CURDATE());
SELECT DATE(f.depart_time) AS day, MIN(f.price) AS min_price, COUNT(*) AS flights
  FROM flights f
 WHERE f.origin_id = @origin
   AND f.dest_id = @dest
   AND f.depart_time >= @start
   AND f.depart_time < @start + INTERVAL 7 DAY
   AND f.depart_time > NOW()                 -- 已经起飞的不算
   AND f.is_active = TRUE
   AND f.available_seats >= @people          -- 座位不够的不算，和 Q1 的条件一致
 GROUP BY DATE(f.depart_time)
 ORDER BY day;

-- =====================================================================
-- Q21 特价机票｜首页｜窗口函数 ROW_NUMBER() 取每组第一行
-- 从雅加达出发，飞到每个目的地最便宜的那一班，整体按价格从低到高取前 5。
-- ROW_NUMBER() OVER (PARTITION BY f.dest_id ORDER BY f.price, f.depart_time)：
--   按目的地分组，组内按票价从低到高编号 1、2、3……（同价时先飞的在前），外层只留编号 1 的行。
-- 为什么不用 GROUP BY dest_id + MIN(price)：那样只能算出最低价是多少，
--   取不出「是哪一班、哪天起飞」——GROUP BY 把一组合并成一行，组里各行的其他列就没法确定了。
--   窗口函数不合并行，只给每行多算一个编号，所以整行的航班编号、起飞时间都还在。
-- =====================================================================
SET @origin = 1;   -- 雅加达
SELECT x.flight_id, d.city, d.airport_code, x.price, x.depart_time
  FROM (
        SELECT f.flight_id, f.dest_id, f.price, f.depart_time,
               ROW_NUMBER() OVER (PARTITION BY f.dest_id ORDER BY f.price, f.depart_time) AS rn
          FROM flights f
         WHERE f.origin_id = @origin
           AND f.depart_time > NOW()
           AND f.is_active = TRUE
           AND f.available_seats > 0
       ) x
  JOIN destinations d ON d.destination_id = x.dest_id
 WHERE x.rn = 1
 ORDER BY x.price, d.city
 LIMIT 5;
