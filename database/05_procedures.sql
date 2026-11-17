-- =====================================================================
-- 05_procedures.sql —— TravelGo 存储过程
--
-- 存储过程是什么：存在数据库里、起了名字的一段 SQL，可以带参数，用 CALL 名字(参数) 调用，
--   相当于数据库里的函数。和触发器不同，它不会自动执行，要有人去 CALL。
--
-- 作用：建一个存储过程 sp_cancel_booking，用来取消订单。
--   客户只能取消自己的订单，而且要在第一项行程开始之前；管理员不受这两条限制。
--   它只做检查和改状态；改成 cancelled 之后，归还座位和名额由触发器 trg_bookings_after_update 完成。
-- 后端调用方式：CALL sp_cancel_booking(订单编号, 当前用户编号, 是否管理员)
--   对应接口 POST /api/bookings/{booking_id}/cancel。
--
-- 过程里不写 START TRANSACTION / COMMIT：由后端的数据库会话统一提交，这样和 ORM 的事务不冲突。
--   注意：在 Workbench 里直接 CALL 时默认是自动提交，过程里的 FOR UPDATE 读完那一行就释放了锁；
--   手动测并发时要先执行 START TRANSACTION。
-- 执行时机：在 04_triggers.sql 之后。必须用 root 执行（和触发器一样，普通账号会报 1419）。
-- =====================================================================

USE travelgo;

-- 单独重跑本文件时，先删掉已有的同名存储过程，否则 CREATE 会报「已存在」。
-- 通过 init_all.sql 运行时，01 已经把整个库删了，这句什么也不做。
DROP PROCEDURE IF EXISTS sp_cancel_booking;

-- 过程内部有分号，先把语句结束符换成 $$，过程以 END$$ 结束，文件最后再换回分号
DELIMITER $$

CREATE PROCEDURE sp_cancel_booking(
  IN p_booking_id INT,       -- 要取消的订单编号
  IN p_user_id    INT,       -- 发起取消的用户编号（后端从登录信息里取）
  IN p_is_admin   BOOLEAN    -- 发起人是不是管理员
)
BEGIN
  DECLARE v_owner INT;           -- 订单属于哪个用户
  DECLARE v_status VARCHAR(20);  -- 订单当前状态
  DECLARE v_first_day DATE;      -- 订单里最早一项行程的开始日期

  -- 第 1 步：读出订单的主人和状态，同时锁住订单行。
  -- 同一订单同时被取消和付款时，后到的一方要等前一方提交，再读到最新状态。
  SELECT user_id, status
    INTO v_owner, v_status
    FROM bookings
   WHERE booking_id = p_booking_id
     FOR UPDATE;

  -- 第 2 步：订单不存在时查不到行，变量保持 NULL
  IF v_owner IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Booking not found';
  END IF;

  -- 第 3 步：不是管理员，又不是订单的主人，不能取消别人的订单
  IF NOT p_is_admin AND v_owner <> p_user_id THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'You can only cancel your own bookings';
  END IF;

  -- 第 4 步：只有待付款和已付款的订单能取消；已完成、已取消的不行（管理员也不行）
  IF v_status NOT IN ('pending', 'confirmed') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only pending or confirmed bookings can be cancelled';
  END IF;

  -- 第 5 步：客户取消时，看行程是否已经开始。
  -- 从视图 v_booking_items 取这个订单所有明细（机票、酒店、套餐）里最早的开始日期，
  -- 如果是今天或更早，说明已经出发了，客户不能自己取消；管理员跳过这一步。
  IF NOT p_is_admin THEN
    SELECT MIN(start_date) INTO v_first_day
      FROM v_booking_items
     WHERE booking_id = p_booking_id;
    IF v_first_day <= CURDATE() THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'The trip has started; please contact the agency to cancel';
    END IF;
  END IF;

  -- 第 6 步：检查都通过，把订单改成 cancelled。
  -- 这条 UPDATE 会依次触发 bookings 上的两个触发器：
  --   trg_bookings_before_update 再确认一次状态变化合法；
  --   trg_bookings_after_update 把座位和名额还回去。
  UPDATE bookings SET status = 'cancelled' WHERE booking_id = p_booking_id;
END$$

-- 把语句结束符换回分号
DELIMITER ;
