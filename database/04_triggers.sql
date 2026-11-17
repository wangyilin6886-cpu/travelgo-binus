-- =====================================================================
-- 04_triggers.sql —— TravelGo 触发器
--
-- 触发器是什么：绑在某张表上的一段 SQL，在这张表 INSERT / UPDATE / DELETE 时由 MySQL 自动执行，
--   不需要谁去调用。BEFORE 触发器在这一行真正写入之前执行，AFTER 触发器在写入之后执行。
--   FOR EACH ROW：每处理一行就执行一次。
--   触发器里用 NEW.列名 表示「将要写入的新值」，OLD.列名 表示「修改前的旧值」（只有 UPDATE 有）。
--   在 BEFORE 触发器里给 NEW.列名 赋值，就能改掉将要写入的值。
--
-- 作用：库存、订单状态、付款、评价资格这四类规则都放在这里，一共 12 个触发器：
--   flights            BEFORE INSERT / BEFORE UPDATE  维护剩余座位
--   package_schedules  BEFORE INSERT / BEFORE UPDATE  维护剩余名额
--   flight_bookings    BEFORE INSERT                  订机票：检查并扣座位
--   package_bookings   BEFORE INSERT                  订套餐：检查并扣名额
--   hotel_bookings     BEFORE INSERT                  订酒店：逐晚检查剩余房间
--   bookings           BEFORE UPDATE                  订单状态只能按规定变化
--   bookings           AFTER UPDATE                   订单取消后归还座位和名额
--   payments           BEFORE INSERT                  付款前检查订单状态和金额
--   payments           AFTER INSERT                   付款成功后把订单改成 confirmed
--   reviews            BEFORE INSERT                  写评价前检查是否完成过行程
-- 后端不重复写这些检查，只把这里的报错翻译成 HTTP 错误（core/errors.py）。
--
-- 执行时机：在 02_seed.sql 之后（先导入历史数据，再加规则）。必须用 root 执行：
--   开了二进制日志时，普通账号建触发器会报 1419。
--
-- 写法上的几个要点：
--   1. 检查都放在 BEFORE INSERT 里。SIGNAL 一报错，这条 INSERT 和触发器里已经执行的 UPDATE 会一起撤销，
--      不会出现「座位扣了但订单没插进去」的情况。
--   2. SIGNAL SQLSTATE '45000' 是主动报错，在 MySQL 里是 1644 号错误；MESSAGE_TEXT 是错误信息，
--      后端会原样显示给用户，所以用英文写。MESSAGE_TEXT 只能接变量或字面量，要拼接就先 SET v_msg = CONCAT(...)。
--   3. SELECT ... FOR UPDATE 读数据的同时锁住那一行，直到当前事务提交。
--      两个人同时订同一个航班时，后来的人在这里等前一个人提交，再读到最新的剩余座位，不会超卖。
--   4. 触发器不能修改触发它的那张表：payments 的触发器可以改 bookings，bookings 的触发器不能再改 bookings。
--   5. DECLARE 声明的是只在这个触发器里用的局部变量；SELECT ... INTO 把查询结果存进变量。
-- =====================================================================

USE travelgo;

-- 触发器内部有分号，如果还用分号当语句结束符，客户端会在触发器中间就把语句截断发出去。
-- 所以先把结束符换成 $$，每个触发器以 END$$ 结束，文件最后再换回分号。
DELIMITER $$


-- =====================================================================
-- 1. 容量：新建航班 / 出发日期时，剩余数 = 总数；后台修改总数时，剩余数跟着加减
-- =====================================================================

-- 新建航班时：不管插入语句里写了多少，剩余座位一律设成总座位（新航班还没人订）
CREATE TRIGGER trg_flights_before_insert
BEFORE INSERT ON flights FOR EACH ROW
BEGIN
  SET NEW.available_seats = NEW.total_seats;
END$$

-- 修改航班时：只有总座位变了才处理，剩余座位加上「总座位的变化量」。
-- 例：总座位 36、剩余 30（已售 6）；改成 40 后剩余变 34，改成 30 后剩余变 24，已售始终是 6。
-- 总座位改得比已售还少时，算出来的剩余是负数，CHECK 约束 chk_flights_seats 会拒绝这次修改。
-- 订票、取消时触发器也会 UPDATE flights，但那时总座位没变，这里什么也不做。
CREATE TRIGGER trg_flights_before_update
BEFORE UPDATE ON flights FOR EACH ROW
BEGIN
  IF NEW.total_seats <> OLD.total_seats THEN
    SET NEW.available_seats = OLD.available_seats + (NEW.total_seats - OLD.total_seats);
  END IF;
END$$

-- 新建出发日期时：剩余名额设成总名额（和航班一样）
CREATE TRIGGER trg_package_schedules_before_insert
BEFORE INSERT ON package_schedules FOR EACH ROW
BEGIN
  SET NEW.available_slots = NEW.total_slots;
END$$

-- 修改出发日期时：总名额变了，剩余名额加上变化量；改得比已售还少时由 chk_schedules_slots 拒绝
CREATE TRIGGER trg_package_schedules_before_update
BEFORE UPDATE ON package_schedules FOR EACH ROW
BEGIN
  IF NEW.total_slots <> OLD.total_slots THEN
    SET NEW.available_slots = OLD.available_slots + (NEW.total_slots - OLD.total_slots);
  END IF;
END$$


-- =====================================================================
-- 2. 订机票：每插入一行 flight_bookings 之前执行
--    步骤：锁住航班 → 检查能不能订 → 检查座位够不够 → 扣座位
-- =====================================================================
CREATE TRIGGER trg_flight_bookings_before_insert
BEFORE INSERT ON flight_bookings FOR EACH ROW
BEGIN
  DECLARE v_available INT;        -- 剩余座位
  DECLARE v_active BOOLEAN;       -- 航班是否启用
  DECLARE v_depart DATETIME;      -- 起飞时间

  -- 第 1 步：读出这个航班的剩余座位、是否启用、起飞时间，同时锁住这一行。
  -- 别人正在订同一个航班时，这里会等对方提交，然后读到对方扣完之后的剩余座位。
  SELECT available_seats, is_active, depart_time
    INTO v_available, v_active, v_depart
    FROM flights
   WHERE flight_id = NEW.flight_id
     FOR UPDATE;

  -- 第 2 步：航班不能订的三种情况——不存在（查不到行，变量保持 NULL）、已停用、已经起飞
  IF v_active IS NULL OR v_active = FALSE OR v_depart <= NOW() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This flight is not available for booking';
  END IF;

  -- 第 3 步：剩余座位少于这次要订的人数，拒绝
  IF v_available < NEW.num_passengers THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Not enough seats left on this flight';
  END IF;

  -- 第 4 步：检查都通过，扣掉座位
  UPDATE flights
     SET available_seats = available_seats - NEW.num_passengers
   WHERE flight_id = NEW.flight_id;
END$$


-- =====================================================================
-- 3. 订套餐：每插入一行 package_bookings 之前执行
--    步骤和机票一样：锁住出发日期 → 检查能不能订 → 检查名额够不够 → 扣名额
-- =====================================================================
CREATE TRIGGER trg_package_bookings_before_insert
BEFORE INSERT ON package_bookings FOR EACH ROW
BEGIN
  DECLARE v_available INT;        -- 剩余名额
  DECLARE v_start DATE;           -- 出发日期
  DECLARE v_active BOOLEAN;       -- 套餐是否启用

  -- 第 1 步：读出这一期的剩余名额和出发日期，以及所属套餐是否启用。
  -- FOR UPDATE OF s：只锁出发日期这一行（s），不锁套餐表，别人订同一套餐的其他期不用等。
  SELECT s.available_slots, s.start_date, p.is_active
    INTO v_available, v_start, v_active
    FROM package_schedules s
    JOIN tour_packages p ON p.package_id = s.package_id
   WHERE s.schedule_id = NEW.schedule_id
     FOR UPDATE OF s;

  -- 第 2 步：不能订的情况——出发日期不存在、套餐已停用、今天或之前已经出发
  IF v_active IS NULL OR v_active = FALSE OR v_start <= CURDATE() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This departure is not available for booking';
  END IF;

  -- 第 3 步：剩余名额不够，拒绝
  IF v_available < NEW.num_people THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Not enough slots left on this departure';
  END IF;

  -- 第 4 步：扣掉名额
  UPDATE package_schedules
     SET available_slots = available_slots - NEW.num_people
   WHERE schedule_id = NEW.schedule_id;
END$$


-- =====================================================================
-- 4. 订酒店：每插入一行 hotel_bookings 之前执行
--    剩余房间不存在表里，要从入住那晚到退房前一晚，逐晚数「已经订出去几间」。
--    步骤：检查入住日期 → 锁住房型 → 检查酒店是否启用 → 逐晚检查房间够不够
--
--    为什么必须逐晚检查：例如一种房型只有 1 间，A 住 1–3 号，B 住 5–7 号，C 想住 3–5 号。
--    如果把所有和 C 日期重叠的订单加起来，A、B 共 2 间，会拒绝 C；
--    但 C 住的是 3 号、4 号两晚，这两晚其实都空着，应该能订。
--
--    这里数房间用的是普通 SELECT（不加锁的读）。它要看到别人刚提交的订单，
--    所以后端连接必须用 READ COMMITTED 隔离级别（见开发文档第 6 节和测试 T14）。
-- =====================================================================
CREATE TRIGGER trg_hotel_bookings_before_insert
BEFORE INSERT ON hotel_bookings FOR EACH ROW
BEGIN
  DECLARE v_total INT;            -- 这种房型的总间数
  DECLARE v_active BOOLEAN;       -- 酒店是否启用
  DECLARE v_night DATE;           -- 正在检查的那一晚
  DECLARE v_booked INT;           -- 那一晚已经订出去的间数
  DECLARE v_msg VARCHAR(128);     -- 拼好的错误信息

  -- 第 1 步：入住日期不能早于今天
  IF NEW.check_in < CURDATE() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Check-in date is in the past';
  END IF;

  -- 第 2 步：读出房型的总间数和酒店是否启用，同时锁住这个房型。
  -- 同时订这种房型的人在这里排队，前一个人提交后，后一个人才开始数房间。
  SELECT rt.total_rooms, h.is_active
    INTO v_total, v_active
    FROM room_types rt
    JOIN hotels h ON h.hotel_id = rt.hotel_id
   WHERE rt.room_type_id = NEW.room_type_id
     FOR UPDATE OF rt;

  -- 第 3 步：房型不存在（变量为 NULL）或酒店已停用，拒绝
  IF v_active IS NULL OR v_active = FALSE THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This hotel is not available for booking';
  END IF;

  -- 第 4 步：从入住那晚开始，一晚一晚往后检查，直到退房前一晚（退房那天早上就走了，不算一晚）
  SET v_night = NEW.check_in;
  WHILE v_night < NEW.check_out DO
    -- 数这一晚这种房型已经订出去几间：
    -- 某个订单「入住日期 <= 这一晚，且退房日期 > 这一晚」，就说明它这一晚住着；取消的订单不算。
    SELECT COALESCE(SUM(hb.num_rooms), 0)
      INTO v_booked
      FROM hotel_bookings hb
      JOIN bookings b ON b.booking_id = hb.booking_id
     WHERE hb.room_type_id = NEW.room_type_id
       AND b.status <> 'cancelled'
       AND hb.check_in <= v_night
       AND hb.check_out > v_night;

    -- 已订的加上这次要订的超过总间数，拒绝，并在错误信息里说出是哪一晚满了
    IF v_booked + NEW.num_rooms > v_total THEN
      SET v_msg = CONCAT('Not enough rooms left on ', DATE_FORMAT(v_night, '%Y-%m-%d'));
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_msg;
    END IF;

    -- 检查下一晚
    SET v_night = v_night + INTERVAL 1 DAY;
  END WHILE;
  -- 每一晚都够，触发器正常结束，这一行就会被插入（酒店不用扣库存，剩余数下次查询时实时算）
END$$


-- =====================================================================
-- 5. 订单状态：每次修改 bookings 之前执行，只允许状态图里的 4 种变化
--    pending → confirmed（付款成功）     pending → cancelled（客户取消或超时）
--    confirmed → completed（行程结束）   confirmed → cancelled（客户或管理员取消）
--    其余变化一律拒绝，例如 cancelled 改回 confirmed、pending 直接跳到 completed。
-- =====================================================================
CREATE TRIGGER trg_bookings_before_update
BEFORE UPDATE ON bookings FOR EACH ROW
BEGIN
  DECLARE v_msg VARCHAR(128);
  -- 状态没变（例如只改了别的列）就不检查；状态变了，且不在允许的 4 种之内，才报错
  IF NEW.status <> OLD.status AND NOT (
       (OLD.status = 'pending'   AND NEW.status IN ('confirmed', 'cancelled'))
    OR (OLD.status = 'confirmed' AND NEW.status IN ('completed', 'cancelled'))
  ) THEN
    -- 错误信息写明从哪个状态改到哪个状态，例如 cannot change from cancelled to confirmed
    SET v_msg = CONCAT('Booking status cannot change from ', OLD.status, ' to ', NEW.status);
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_msg;
  END IF;
END$$


-- =====================================================================
-- 6. 取消订单：bookings 修改之后执行，订单刚变成 cancelled 时归还座位和名额
--    酒店房间不用还：剩余房间是查询时实时算的，取消的订单本来就不计入。
--    付款、客户取消、管理员取消、超时事件，最后都只是改 bookings.status，
--    所以归还逻辑只需要写在这一处，所有取消方式都会经过这里。
-- =====================================================================
CREATE TRIGGER trg_bookings_after_update
AFTER UPDATE ON bookings FOR EACH ROW
BEGIN
  -- 只在「从别的状态变成 cancelled」时归还，避免重复归还
  IF NEW.status = 'cancelled' AND OLD.status <> 'cancelled' THEN

    -- 归还座位：先在子查询 x 里算出这个订单在每个航班上订了几个人，再加回对应航班。
    -- 必须先 SUM 再 JOIN：MySQL 的多表 UPDATE 里同一行只会被更新一次，
    -- 如果直接 JOIN 明细表，同一航班有多行明细时只会加回其中一行的人数。
    UPDATE flights f
      JOIN (SELECT flight_id, SUM(num_passengers) AS n
              FROM flight_bookings
             WHERE booking_id = NEW.booking_id
             GROUP BY flight_id) x ON x.flight_id = f.flight_id
       SET f.available_seats = f.available_seats + x.n;

    -- 归还名额：同样的做法，按出发日期汇总后加回去
    UPDATE package_schedules s
      JOIN (SELECT schedule_id, SUM(num_people) AS n
              FROM package_bookings
             WHERE booking_id = NEW.booking_id
             GROUP BY schedule_id) x ON x.schedule_id = s.schedule_id
       SET s.available_slots = s.available_slots + x.n;
  END IF;
END$$


-- =====================================================================
-- 7. 付款前：每插入一行 payments 之前执行
--    订单必须在等待付款（pending），付款金额必须等于订单总额。
--    失败的付款也要满足这两条，所以付款失败后订单仍是 pending，可以再付。
-- =====================================================================
CREATE TRIGGER trg_payments_before_insert
BEFORE INSERT ON payments FOR EACH ROW
BEGIN
  DECLARE v_status VARCHAR(20);         -- 订单当前状态
  DECLARE v_total DECIMAL(12,2);        -- 订单总额

  -- 读出订单的状态和总额，同时锁住订单行：同一订单的两次付款不会同时进行，
  -- 第二次会等第一次提交后再读，那时订单已经是 confirmed，就会被下面拒绝
  SELECT status, total_amount
    INTO v_status, v_total
    FROM bookings
   WHERE booking_id = NEW.booking_id
     FOR UPDATE;

  -- 订单不存在（变量为 NULL）或不是待付款状态（已付、已完成、已取消），拒绝
  IF v_status IS NULL OR v_status <> 'pending' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This booking is not waiting for payment';
  END IF;

  -- 金额和订单总额不一致，拒绝
  IF NEW.amount <> v_total THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Payment amount must equal the booking total';
  END IF;
END$$


-- =====================================================================
-- 8. 付款后：每插入一行 payments 之后执行
--    付款成功就把订单改成 confirmed；失败的付款什么也不做，订单保持 pending，可以重试。
--    这条 UPDATE 又会触发上面 5 号触发器检查状态变化（pending → confirmed 是允许的）。
-- =====================================================================
CREATE TRIGGER trg_payments_after_insert
AFTER INSERT ON payments FOR EACH ROW
BEGIN
  IF NEW.status = 'success' THEN
    UPDATE bookings SET status = 'confirmed' WHERE booking_id = NEW.booking_id;
  END IF;
END$$


-- =====================================================================
-- 9. 写评价前：每插入一行 reviews 之前执行
--    这个客户必须有一个包含这个套餐、而且状态是 completed 的订单，才能评价。
--    每人每个套餐只能评一次，由 reviews 表的 UNIQUE 约束保证，这里不用再查。
-- =====================================================================
CREATE TRIGGER trg_reviews_before_insert
BEFORE INSERT ON reviews FOR EACH ROW
BEGIN
  -- 查这个客户的订单：订单 → 套餐明细 → 出发日期 → 套餐编号，看有没有一条满足条件的。
  -- EXISTS 只关心有没有，不关心有几条；一条都没有就拒绝。
  IF NOT EXISTS (
    SELECT 1
      FROM bookings b
      JOIN package_bookings pb ON pb.booking_id = b.booking_id
      JOIN package_schedules s ON s.schedule_id = pb.schedule_id
     WHERE b.user_id = NEW.user_id
       AND s.package_id = NEW.package_id
       AND b.status = 'completed'
  ) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'You can review a package only after completing a trip with it';
  END IF;
END$$


-- 把语句结束符换回分号
DELIMITER ;
