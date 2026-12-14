-- =====================================================================
-- 05_procedures.sql - sp_cancel_booking(booking_id, user_id, is_admin)
-- Checks that the booking exists, belongs to the caller (unless admin), is pending or confirmed and,
-- for a customer, that the trip has not started; then sets it to cancelled and the triggers give
-- the stock back. It has no COMMIT: it runs inside the caller's transaction. Run as root.
-- =====================================================================
USE travelgo;

DROP PROCEDURE IF EXISTS sp_cancel_booking;

DELIMITER $$

CREATE PROCEDURE sp_cancel_booking(
  IN p_booking_id INT,
  IN p_user_id    INT,
  IN p_is_admin   BOOLEAN
)
BEGIN
  DECLARE v_owner INT;
  DECLARE v_status VARCHAR(20);
  DECLARE v_first_day DATE;

  SELECT user_id, status
    INTO v_owner, v_status
    FROM bookings
   WHERE booking_id = p_booking_id
     FOR UPDATE;

  IF v_owner IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Booking not found';
  END IF;

  IF NOT p_is_admin AND v_owner <> p_user_id THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'You can only cancel your own bookings';
  END IF;

  IF v_status NOT IN ('pending', 'confirmed') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only pending or confirmed bookings can be cancelled';
  END IF;

  IF NOT p_is_admin THEN
    SELECT MIN(start_date) INTO v_first_day
      FROM v_booking_items
     WHERE booking_id = p_booking_id;
    IF v_first_day <= CURDATE() THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'The trip has started; please contact the agency to cancel';
    END IF;
  END IF;

  UPDATE bookings SET status = 'cancelled' WHERE booking_id = p_booking_id;
END$$

DELIMITER ;
