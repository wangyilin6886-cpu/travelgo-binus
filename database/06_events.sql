-- =====================================================================
-- 06_events.sql —— TravelGo 事件
--
-- 事件是什么：MySQL 按时间表自动执行的 SQL，相当于数据库里的定时任务（类似闹钟）。
--   由 MySQL 的「事件调度器」负责按时执行，调度器关着时事件不会运行。
--
-- 作用：建两个定时事件，都只改订单状态：
--   ev_cancel_unpaid_bookings      每 5 分钟：下单超过 30 分钟还没付款的订单自动取消
--   ev_complete_finished_bookings  每天凌晨 1 点：行程已经结束的订单改成 completed
--   状态变化是否合法、座位和名额怎么还，仍由 bookings 表上的触发器处理，事件不用管。
-- 执行时机：初始化的最后一步，在 05_procedures.sql 之后。必须用 root 执行（要改全局设置）。
--
-- 演示时不想等 30 分钟：把某个 pending 订单的 created_at 改早 31 分钟，
-- 再手动执行一次第一个事件里的那条 UPDATE，就能看到它被取消、座位被还回去。
-- 调试后端时嫌自动取消碍事，可以临时关掉：ALTER EVENT ev_cancel_unpaid_bookings DISABLE;
-- 用完改回 ENABLE，或者直接重跑 init_all.sql。
-- =====================================================================

USE travelgo;

-- 打开事件调度器。MySQL 8 默认就是 ON，这句只是保证它开着。
-- 检查方法：SHOW VARIABLES LIKE 'event_scheduler';  结果是 ON 才会自动执行事件。
SET GLOBAL event_scheduler = ON;

-- 单独重跑本文件时，先删掉已有的同名事件，否则 CREATE 会报「已存在」。
-- 通过 init_all.sql 运行时，01 已经把整个库删了，这两句什么也不做。
DROP EVENT IF EXISTS ev_cancel_unpaid_bookings;
DROP EVENT IF EXISTS ev_complete_finished_bookings;

-- 未付款的订单最多占座 30 分钟。
-- 时间表：从现在起每 5 分钟执行一次。
-- 做的事：把「状态是 pending，并且下单时间早于 30 分钟前」的订单改成 cancelled。
-- 改成 cancelled 后，触发器 trg_bookings_after_update 自动把这些订单占的座位和名额还回去。
CREATE EVENT ev_cancel_unpaid_bookings
ON SCHEDULE EVERY 5 MINUTE
DO
  UPDATE bookings
     SET status = 'cancelled'
   WHERE status = 'pending'
     AND created_at < NOW() - INTERVAL 30 MINUTE;

-- 行程结束的订单自动变成 completed，之后客户才能写评价。
-- 时间表：每天执行一次，第一次在明天凌晨 1 点（今天日期 + 1 天 + 1 小时）。
-- 做的事：找出状态是 confirmed 的订单，从视图 v_booking_items 取它所有明细里最晚的结束日期，
--         这个日期早于今天（行程最后一天已经过去），就改成 completed。
CREATE EVENT ev_complete_finished_bookings
ON SCHEDULE EVERY 1 DAY STARTS (CURRENT_DATE + INTERVAL 1 DAY + INTERVAL 1 HOUR)
DO
  UPDATE bookings b
     SET b.status = 'completed'
   WHERE b.status = 'confirmed'
     AND (SELECT MAX(i.end_date) FROM v_booking_items i WHERE i.booking_id = b.booking_id) < CURDATE();
