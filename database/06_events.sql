
USE travelgo;

SET GLOBAL event_scheduler = ON;

DROP EVENT IF EXISTS ev_cancel_unpaid_bookings;
DROP EVENT IF EXISTS ev_complete_finished_bookings;

CREATE EVENT ev_cancel_unpaid_bookings
ON SCHEDULE EVERY 5 MINUTE
DO
  UPDATE bookings
     SET status = 'cancelled'
   WHERE status = 'pending'
     AND created_at < NOW() - INTERVAL 30 MINUTE;

CREATE EVENT ev_complete_finished_bookings
ON SCHEDULE EVERY 1 DAY STARTS (CURRENT_DATE + INTERVAL 1 DAY + INTERVAL 1 HOUR)
DO
  UPDATE bookings b
     SET b.status = 'completed'
   WHERE b.status = 'confirmed'
     AND (SELECT MAX(i.end_date) FROM v_booking_items i WHERE i.booking_id = b.booking_id) < CURDATE();
