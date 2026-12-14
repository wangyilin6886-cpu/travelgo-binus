-- =====================================================================
-- 04_triggers.sql - 12 triggers that keep stock, booking status, payments and reviews consistent.
-- Errors use SIGNAL SQLSTATE '45000' (MySQL error 1644); the back end shows MESSAGE_TEXT to the user.
-- Run as root: creating triggers with binary logging on needs extra privileges.
-- Statements inside a trigger end with ';', so the client delimiter is switched to $$ first.
-- =====================================================================
USE travelgo;

DELIMITER $$

-- New flight: every seat is free.
CREATE TRIGGER trg_flights_before_insert
BEFORE INSERT ON flights FOR EACH ROW
BEGIN
  SET NEW.available_seats = NEW.total_seats;
END$$

-- Changed total_seats: the free seats move by the same amount.
-- chk_flights_seats rejects a total below the seats already sold.
CREATE TRIGGER trg_flights_before_update
BEFORE UPDATE ON flights FOR EACH ROW
BEGIN
  IF NEW.total_seats <> OLD.total_seats THEN
    SET NEW.available_seats = OLD.available_seats + (NEW.total_seats - OLD.total_seats);
  END IF;
END$$

-- New departure: every slot is free.
CREATE TRIGGER trg_package_schedules_before_insert
BEFORE INSERT ON package_schedules FOR EACH ROW
BEGIN
  SET NEW.available_slots = NEW.total_slots;
END$$

-- Changed total_slots: the free slots move by the same amount.
CREATE TRIGGER trg_package_schedules_before_update
BEFORE UPDATE ON package_schedules FOR EACH ROW
BEGIN
  IF NEW.total_slots <> OLD.total_slots THEN
    SET NEW.available_slots = OLD.available_slots + (NEW.total_slots - OLD.total_slots);
  END IF;
END$$

-- Booking a flight: lock the flight row (FOR UPDATE), check that it is active and has not
-- departed, check the seats, then deduct them. Concurrent bookings of the flight wait here.
CREATE TRIGGER trg_flight_bookings_before_insert
BEFORE INSERT ON flight_bookings FOR EACH ROW
BEGIN
  DECLARE v_available INT;
  DECLARE v_active BOOLEAN;
  DECLARE v_depart DATETIME;

  SELECT available_seats, is_active, depart_time
    INTO v_available, v_active, v_depart
    FROM flights
   WHERE flight_id = NEW.flight_id
     FOR UPDATE;

  IF v_active IS NULL OR v_active = FALSE OR v_depart <= NOW() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This flight is not available for booking';
  END IF;

  IF v_available < NEW.num_passengers THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Not enough seats left on this flight';
  END IF;

  UPDATE flights
     SET available_seats = available_seats - NEW.num_passengers
   WHERE flight_id = NEW.flight_id;
END$$

-- Booking a departure: the same steps as a flight, locking only the departure row.
CREATE TRIGGER trg_package_bookings_before_insert
BEFORE INSERT ON package_bookings FOR EACH ROW
BEGIN
  DECLARE v_available INT;
  DECLARE v_start DATE;
  DECLARE v_active BOOLEAN;

  SELECT s.available_slots, s.start_date, p.is_active
    INTO v_available, v_start, v_active
    FROM package_schedules s
    JOIN tour_packages p ON p.package_id = s.package_id
   WHERE s.schedule_id = NEW.schedule_id
     FOR UPDATE OF s;

  IF v_active IS NULL OR v_active = FALSE OR v_start <= CURDATE() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This departure is not available for booking';
  END IF;

  IF v_available < NEW.num_people THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Not enough slots left on this departure';
  END IF;

  UPDATE package_schedules
     SET available_slots = available_slots - NEW.num_people
   WHERE schedule_id = NEW.schedule_id;
END$$

-- Booking a room: reject a past check-in or an inactive hotel, lock the room type, then check
-- every night from check_in to check_out - 1. The back end must use READ COMMITTED.
CREATE TRIGGER trg_hotel_bookings_before_insert
BEFORE INSERT ON hotel_bookings FOR EACH ROW
BEGIN
  DECLARE v_total INT;
  DECLARE v_active BOOLEAN;
  DECLARE v_night DATE;
  DECLARE v_booked INT;
  DECLARE v_msg VARCHAR(128);

  IF NEW.check_in < CURDATE() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Check-in date is in the past';
  END IF;

  SELECT rt.total_rooms, h.is_active
    INTO v_total, v_active
    FROM room_types rt
    JOIN hotels h ON h.hotel_id = rt.hotel_id
   WHERE rt.room_type_id = NEW.room_type_id
     FOR UPDATE OF rt;

  IF v_active IS NULL OR v_active = FALSE THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This hotel is not available for booking';
  END IF;

  SET v_night = NEW.check_in;
  WHILE v_night < NEW.check_out DO
    SELECT COALESCE(SUM(hb.num_rooms), 0)
      INTO v_booked
      FROM hotel_bookings hb
      JOIN bookings b ON b.booking_id = hb.booking_id
     WHERE hb.room_type_id = NEW.room_type_id
       AND b.status <> 'cancelled'
       AND hb.check_in <= v_night
       AND hb.check_out > v_night;

    IF v_booked + NEW.num_rooms > v_total THEN
      SET v_msg = CONCAT('Not enough rooms left on ', DATE_FORMAT(v_night, '%Y-%m-%d'));
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_msg;
    END IF;

    SET v_night = v_night + INTERVAL 1 DAY;
  END WHILE;
END$$

-- Booking status may only change pending -> confirmed or cancelled, and confirmed -> completed or cancelled.
CREATE TRIGGER trg_bookings_before_update
BEFORE UPDATE ON bookings FOR EACH ROW
BEGIN
  DECLARE v_msg VARCHAR(128);
  IF NEW.status <> OLD.status AND NOT (
       (OLD.status = 'pending'   AND NEW.status IN ('confirmed', 'cancelled'))
    OR (OLD.status = 'confirmed' AND NEW.status IN ('completed', 'cancelled'))
  ) THEN
    SET v_msg = CONCAT('Booking status cannot change from ', OLD.status, ' to ', NEW.status);
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_msg;
  END IF;
END$$

-- When a booking becomes cancelled, give its seats and slots back (summed per flight and departure first).
CREATE TRIGGER trg_bookings_after_update
AFTER UPDATE ON bookings FOR EACH ROW
BEGIN
  IF NEW.status = 'cancelled' AND OLD.status <> 'cancelled' THEN

    UPDATE flights f
      JOIN (SELECT flight_id, SUM(num_passengers) AS n
              FROM flight_bookings
             WHERE booking_id = NEW.booking_id
             GROUP BY flight_id) x ON x.flight_id = f.flight_id
       SET f.available_seats = f.available_seats + x.n;

    UPDATE package_schedules s
      JOIN (SELECT schedule_id, SUM(num_people) AS n
              FROM package_bookings
             WHERE booking_id = NEW.booking_id
             GROUP BY schedule_id) x ON x.schedule_id = s.schedule_id
       SET s.available_slots = s.available_slots + x.n;
  END IF;
END$$

-- A payment needs a pending booking and the exact booking total; the booking row is locked.
CREATE TRIGGER trg_payments_before_insert
BEFORE INSERT ON payments FOR EACH ROW
BEGIN
  DECLARE v_status VARCHAR(20);
  DECLARE v_total DECIMAL(12,2);

  SELECT status, total_amount
    INTO v_status, v_total
    FROM bookings
   WHERE booking_id = NEW.booking_id
     FOR UPDATE;

  IF v_status IS NULL OR v_status <> 'pending' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This booking is not waiting for payment';
  END IF;

  IF NEW.amount <> v_total THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Payment amount must equal the booking total';
  END IF;
END$$

-- A successful payment confirms the booking.
CREATE TRIGGER trg_payments_after_insert
AFTER INSERT ON payments FOR EACH ROW
BEGIN
  IF NEW.status = 'success' THEN
    UPDATE bookings SET status = 'confirmed' WHERE booking_id = NEW.booking_id;
  END IF;
END$$

-- A customer may review a package only after a completed booking that includes it.
CREATE TRIGGER trg_reviews_before_insert
BEFORE INSERT ON reviews FOR EACH ROW
BEGIN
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

DELIMITER ;
