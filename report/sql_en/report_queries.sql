-- =====================================================================
-- report_queries.sql - the 23 report queries Q1-Q23. Run them one at a time.
-- Q6-Q8, Q10, Q11 and Q22 change data (Q11's DELETE fails on purpose with error 1451);
-- re-run init_all.sql afterwards. Parameters are session variables (@x); the back end runs the
-- same SQL with %(x)s placeholders. The sample data is built around 15 Dec 2026: flight 21
-- (GA874, 17 Dec 2026) must still be in the future for Q1 and Q6.
-- =====================================================================
USE travelgo;

-- =====================================================================
-- Q1 Flight search | flight search page | 4-table JOIN, range condition on the composite index
-- Flights on a route and day with enough free seats, cheapest first. The day is written as a range,
-- so idx_flights_search can use all three of its columns.
-- =====================================================================
SET @origin = 1, @dest = 2, @day = '2026-12-17', @people = 2;
SELECT f.flight_id, a.name AS airline, f.flight_no,
       o.airport_code AS origin, d.airport_code AS destination,
       f.depart_time, f.arrive_time, f.price, f.available_seats
  FROM flights f
  JOIN airlines a     ON a.airline_id = f.airline_id
  JOIN destinations o ON o.destination_id = f.origin_id
  JOIN destinations d ON d.destination_id = f.dest_id
 WHERE f.origin_id = @origin
   AND f.dest_id = @dest
   AND f.depart_time >= @day
   AND f.depart_time <  @day + INTERVAL 1 DAY
   AND f.depart_time > NOW()
   AND f.is_active = TRUE
   AND f.available_seats >= @people
 ORDER BY f.price;

-- =====================================================================
-- Q2 Hotels with free rooms | hotel search page | recursive CTE, GROUP BY, MAX
-- The CTE nights lists every night of the stay, nightly counts the rooms booked per room type and night,
-- and peak keeps the busiest night. A room type qualifies if total_rooms minus its busiest night is enough.
-- =====================================================================
SET @destination = 2, @check_in = '2026-12-17', @check_out = '2026-12-22', @rooms = 1;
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
),
peak AS (
  SELECT room_type_id, MAX(rooms_booked) AS max_booked
    FROM nightly
   GROUP BY room_type_id
)
SELECT h.hotel_id, h.name, h.star_rating,
       MIN(rt.price_per_night) AS price_from,
       SUM(rt.total_rooms - COALESCE(p.max_booked, 0)) AS rooms_left
  FROM hotels h
  JOIN room_types rt ON rt.hotel_id = h.hotel_id
  LEFT JOIN peak p   ON p.room_type_id = rt.room_type_id
 WHERE h.destination_id = @destination
   AND h.is_active = TRUE
   AND rt.total_rooms - COALESCE(p.max_booked, 0) >= @rooms
 GROUP BY h.hotel_id, h.name, h.star_rating
 ORDER BY price_from;

-- =====================================================================
-- Q3 Free rooms per room type | hotel detail page | recursive CTE, LEFT JOIN, MAX
-- The same per-night logic as Q2, listed per room type of one hotel (types with 0 left are kept).
-- =====================================================================
SET @hotel = 1, @check_in = '2026-12-17', @check_out = '2026-12-22';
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
       rt.total_rooms - COALESCE(MAX(nl.rooms_booked), 0) AS rooms_left
  FROM room_types rt
  LEFT JOIN nightly nl ON nl.room_type_id = rt.room_type_id
 WHERE rt.hotel_id = @hotel
 GROUP BY rt.room_type_id, rt.name, rt.capacity, rt.price_per_night, rt.total_rooms
 ORDER BY rt.price_per_night;

-- =====================================================================
-- Q4 Package list with ratings | package list page | view v_package_stats
-- Active packages in a price and duration range, best rated first, then best selling.
-- =====================================================================
SET @min_price = 0, @max_price = 15000000, @min_days = 1, @max_days = 7;
SELECT package_id, title, city, duration_days, base_price, avg_rating, review_count
  FROM v_package_stats
 WHERE is_active = TRUE AND base_price BETWEEN @min_price AND @max_price
   AND duration_days BETWEEN @min_days AND @max_days
 ORDER BY avg_rating DESC, people_sold DESC;

-- =====================================================================
-- Q5 Future departures of a package | package detail page | WHERE, ORDER BY
-- =====================================================================
SET @package = 1;
SELECT schedule_id, start_date, end_date, available_slots
  FROM package_schedules
 WHERE package_id = @package AND start_date > CURDATE()
 ORDER BY start_date;

-- =====================================================================
-- Q6 Create a booking | checkout | one transaction with several INSERTs; triggers check and reserve stock (changes data)
-- Andi (user 2) books flight 21 for 2 travelers and 5 nights in room type 2. Prices are read from the tables first.
-- =====================================================================
SET @flight = 21, @room_type = 2, @nights = 5, @people = 2;
SELECT price, DATE(arrive_time) INTO @fare, @check_in FROM flights WHERE flight_id = @flight;
SELECT price_per_night INTO @room_rate FROM room_types WHERE room_type_id = @room_type;
SET @check_out = @check_in + INTERVAL @nights DAY;
SET @flight_subtotal = @fare * @people, @hotel_subtotal = @room_rate * @nights;
START TRANSACTION;
INSERT INTO bookings (booking_code, user_id, total_amount)
VALUES ('BK20261017A3F9C2', 2, @flight_subtotal + @hotel_subtotal);
SET @bk = LAST_INSERT_ID();
INSERT INTO travelers (full_name, passport_no, date_of_birth) VALUES ('Rina Putri', 'C3456789', '1998-11-03');
INSERT INTO booking_travelers (booking_id, traveler_id) VALUES (@bk, 1), (@bk, LAST_INSERT_ID());
INSERT INTO flight_bookings (booking_id, flight_id, num_passengers, subtotal) VALUES (@bk, @flight, @people, @flight_subtotal);
INSERT INTO hotel_bookings (booking_id, room_type_id, check_in, check_out, num_rooms, subtotal)
VALUES (@bk, @room_type, @check_in, @check_out, 1, @hotel_subtotal);
COMMIT;

-- =====================================================================
-- Q7 Pay | checkout | INSERT + triggers (changes data; run after Q6)
-- The payment must equal the booking total, and the after-insert trigger confirms the booking. The amount is read
-- into a variable first because a trigger may not change a table that the same statement reads (error 1442).
-- =====================================================================
SELECT total_amount INTO @amount FROM bookings WHERE booking_id = @bk;
INSERT INTO payments (booking_id, amount, method, status) VALUES (@bk, @amount, 'ewallet', 'success');
SELECT booking_code, status FROM bookings WHERE booking_id = @bk;

-- =====================================================================
-- Q8 Cancel a booking | booking detail page | CALL a stored procedure (changes data; run after Q7)
-- Cancels as the owner; the after-update trigger gives the 2 seats back.
-- =====================================================================
CALL sp_cancel_booking(@bk, 2, FALSE);
SELECT b.status, f.available_seats
  FROM bookings b JOIN flight_bookings fb ON fb.booking_id = b.booking_id JOIN flights f ON f.flight_id = fb.flight_id
 WHERE b.booking_id = @bk;

-- =====================================================================
-- Q9 My bookings | my bookings page | view, GROUP_CONCAT, COUNT(DISTINCT)
-- One row per booking of a customer, with its item types, trip dates and number of travelers.
-- =====================================================================
SET @user = 3;
SELECT b.booking_id, b.booking_code, b.created_at, b.status, b.total_amount,
       GROUP_CONCAT(DISTINCT i.item_type ORDER BY i.item_type) AS item_types,
       MIN(i.start_date) AS trip_start, MAX(i.end_date) AS trip_end,
       COUNT(DISTINCT bt.traveler_id) AS travelers
  FROM bookings b
  JOIN v_booking_items i    ON i.booking_id = b.booking_id
  JOIN booking_travelers bt ON bt.booking_id = b.booking_id
 WHERE b.user_id = @user
 GROUP BY b.booking_id
 ORDER BY b.created_at DESC;

-- =====================================================================
-- Q10 Edit a flight | staff flights page | UPDATE + trigger (changes data)
-- Raising total_seats from 36 to 200 adds 164 free seats; the seats sold stay the same.
-- =====================================================================
SET @flight = 21;
SELECT total_seats, available_seats FROM flights WHERE flight_id = @flight;
UPDATE flights SET price = 6800000, total_seats = 200 WHERE flight_id = @flight;
SELECT total_seats, available_seats FROM flights WHERE flight_id = @flight;

-- =====================================================================
-- Q11 Deactivate a package; try to delete a destination | staff pages | UPDATE; DELETE rejected by a foreign key (changes data)
-- Booked products are deactivated, not deleted. Deleting Surabaya (destination 5) fails with error 1451
-- because flights and a hotel still reference it.
-- =====================================================================
UPDATE tour_packages SET is_active = FALSE WHERE package_id = 3;
DELETE FROM destinations WHERE destination_id = 5;

-- =====================================================================
-- Q12 Monthly revenue by product | reports page, dashboard | view + CASE WHEN pivot
-- =====================================================================
SELECT month,
       SUM(CASE WHEN item_type = 'flight'  THEN revenue ELSE 0 END) AS flights,
       SUM(CASE WHEN item_type = 'hotel'   THEN revenue ELSE 0 END) AS hotels,
       SUM(CASE WHEN item_type = 'package' THEN revenue ELSE 0 END) AS packages,
       SUM(revenue) AS total
  FROM v_monthly_revenue
 WHERE month BETWEEN '2026-01' AND '2026-12'
 GROUP BY month
 ORDER BY month;

-- =====================================================================
-- Q13 Best-selling packages, top 5 | reports page | view, ORDER BY, LIMIT
-- =====================================================================
SELECT title, city, people_sold, revenue, avg_rating
  FROM v_package_stats
 ORDER BY people_sold DESC, revenue DESC
 LIMIT 5;

-- =====================================================================
-- Q14 Popular destinations, top 5 | home and reports pages | UNION ALL derived table, COUNT(DISTINCT)
-- A confirmed or completed booking counts once for each city it visits by flight, hotel or package.
-- =====================================================================
SELECT d.city, d.country, COUNT(DISTINCT x.booking_id) AS bookings
  FROM (
        SELECT fb.booking_id, f.dest_id AS destination_id
          FROM flight_bookings fb JOIN flights f ON f.flight_id = fb.flight_id
        UNION ALL
        SELECT hb.booking_id, h.destination_id
          FROM hotel_bookings hb
          JOIN room_types rt ON rt.room_type_id = hb.room_type_id
          JOIN hotels h      ON h.hotel_id = rt.hotel_id
        UNION ALL
        SELECT pb.booking_id, p.destination_id
          FROM package_bookings pb
          JOIN package_schedules s ON s.schedule_id = pb.schedule_id
          JOIN tour_packages p     ON p.package_id = s.package_id
       ) x
  JOIN bookings b     ON b.booking_id = x.booking_id AND b.status IN ('confirmed', 'completed')
  JOIN destinations d ON d.destination_id = x.destination_id
 GROUP BY d.destination_id, d.city, d.country
 ORDER BY bookings DESC, d.city
 LIMIT 5;

-- =====================================================================
-- Q15 Flight load factor | reports page | view v_flight_load
-- =====================================================================
SET @date_from = '2026-01-01', @date_to = '2026-12-31 23:59:59';
SELECT flight_no, origin, destination, depart_time, total_seats, seats_sold, load_factor_pct
  FROM v_flight_load
 WHERE depart_time BETWEEN @date_from AND @date_to
 ORDER BY load_factor_pct DESC;

-- =====================================================================
-- Q16 Hotel occupancy in a month | reports page | two derived tables, LEAST and GREATEST
-- Occupancy = room-nights sold / room-nights available; a stay crossing the month boundary counts only its nights in the month.
-- =====================================================================
SET @month_start = '2026-07-01';
SET @month_end = @month_start + INTERVAL 1 MONTH;
SELECT h.name,
       cap.room_nights AS room_nights_available,
       COALESCE(sold.room_nights, 0) AS room_nights_sold,
       ROUND(COALESCE(sold.room_nights, 0) * 100 / cap.room_nights, 1) AS occupancy_pct
  FROM hotels h
  JOIN (SELECT hotel_id, SUM(total_rooms) * DATEDIFF(@month_end, @month_start) AS room_nights
          FROM room_types GROUP BY hotel_id) cap ON cap.hotel_id = h.hotel_id
  LEFT JOIN (SELECT rt.hotel_id,
                    SUM(hb.num_rooms * DATEDIFF(LEAST(hb.check_out, @month_end),
                                                GREATEST(hb.check_in, @month_start))) AS room_nights
               FROM hotel_bookings hb
               JOIN room_types rt ON rt.room_type_id = hb.room_type_id
               JOIN bookings b    ON b.booking_id = hb.booking_id AND b.status IN ('confirmed', 'completed')
              WHERE hb.check_in < @month_end AND hb.check_out > @month_start
              GROUP BY rt.hotel_id) sold ON sold.hotel_id = h.hotel_id
 ORDER BY occupancy_pct DESC;

-- =====================================================================
-- Q17 Dashboard cards | dashboard | four scalar subqueries
-- =====================================================================
SELECT (SELECT COUNT(*) FROM bookings
         WHERE created_at >= CURDATE()
           AND created_at <  CURDATE() + INTERVAL 1 DAY) AS bookings_today,
       (SELECT COALESCE(SUM(total_amount), 0) FROM bookings
         WHERE status IN ('confirmed', 'completed')
           AND created_at >= DATE_FORMAT(CURDATE(), '%Y-%m-01')
           AND created_at <  DATE_FORMAT(CURDATE(), '%Y-%m-01') + INTERVAL 1 MONTH
       ) AS revenue_this_month,
       (SELECT COUNT(*) FROM users WHERE role = 'customer') AS customers,
       (SELECT COUNT(*) FROM bookings WHERE status = 'pending') AS pending_bookings;

-- =====================================================================
-- Q18 Low-stock alerts | dashboard | UNION ALL
-- Future flights with fewer than 5 seats and departures with fewer than 3 slots, lowest first.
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
 ORDER BY left_count;

-- =====================================================================
-- Q19 Top customers | reports page | GROUP BY + window function RANK()
-- =====================================================================
SELECT u.full_name, COUNT(*) AS bookings, SUM(b.total_amount) AS spent,
       RANK() OVER (ORDER BY SUM(b.total_amount) DESC) AS spend_rank
  FROM users u
  JOIN bookings b ON b.user_id = u.user_id
 WHERE b.status IN ('confirmed', 'completed')
 GROUP BY u.user_id, u.full_name;

-- =====================================================================
-- Q20 Lowest-fare calendar | flight search page | GROUP BY DATE(), MIN, index range
-- Cheapest fare and number of flights per day for the 7 days around the chosen date, never before today.
-- =====================================================================
SET @origin = 1, @dest = 2, @day = '2026-12-17', @people = 1;
SET @start = GREATEST(CAST(@day AS DATE) - INTERVAL 3 DAY, CURDATE());
SELECT DATE(f.depart_time) AS day, MIN(f.price) AS min_price, COUNT(*) AS flights
  FROM flights f
 WHERE f.origin_id = @origin
   AND f.dest_id = @dest
   AND f.depart_time >= @start
   AND f.depart_time < @start + INTERVAL 7 DAY
   AND f.depart_time > NOW()
   AND f.is_active = TRUE
   AND f.available_seats >= @people
 GROUP BY DATE(f.depart_time)
 ORDER BY day;

-- =====================================================================
-- Q21 Flight deals | home page | window function ROW_NUMBER()
-- The cheapest future flight from Jakarta to each destination, top 5.
-- =====================================================================
SET @origin = 1;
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

-- =====================================================================
-- Q22 Delete a departure nobody has booked | staff package page | DELETE (changes data)
-- Compare with Q11: departure 24 has never been booked, so no foreign key blocks the DELETE and it removes 1 row.
-- =====================================================================
SET @schedule = 24;
SELECT s.schedule_id, p.title, s.start_date, s.total_slots, s.available_slots,
       (SELECT COUNT(*) FROM package_bookings pb WHERE pb.schedule_id = s.schedule_id) AS times_booked
  FROM package_schedules s
  JOIN tour_packages p ON p.package_id = s.package_id
 WHERE s.schedule_id = @schedule;
DELETE FROM package_schedules WHERE schedule_id = @schedule;
SELECT COUNT(*) AS rows_left FROM package_schedules WHERE schedule_id = @schedule;

-- =====================================================================
-- Q23 Reconcile the derived columns | Section 3.5 and pre-demo check | LEFT JOIN, GROUP BY, correlated subqueries, UNION ALL
-- Recomputes every stored derived value and lists only the mismatches: zero rows means the data is consistent.
-- =====================================================================
SELECT checked_column, row_id, stored_value, expected_value
  FROM (
        SELECT 'flights.available_seats' AS checked_column, f.flight_id AS row_id,
               f.available_seats AS stored_value,
               f.total_seats - COALESCE(SUM(IF(b.status <> 'cancelled', fb.num_passengers, 0)), 0) AS expected_value
          FROM flights f
          LEFT JOIN flight_bookings fb ON fb.flight_id = f.flight_id
          LEFT JOIN bookings b         ON b.booking_id = fb.booking_id
         GROUP BY f.flight_id
        UNION ALL
        SELECT 'package_schedules.available_slots', s.schedule_id, s.available_slots,
               s.total_slots - COALESCE(SUM(IF(b.status <> 'cancelled', pb.num_people, 0)), 0)
          FROM package_schedules s
          LEFT JOIN package_bookings pb ON pb.schedule_id = s.schedule_id
          LEFT JOIN bookings b          ON b.booking_id = pb.booking_id
         GROUP BY s.schedule_id
        UNION ALL
        SELECT 'bookings.total_amount', b.booking_id, b.total_amount,
               (SELECT COALESCE(SUM(subtotal), 0) FROM flight_bookings  WHERE booking_id = b.booking_id)
             + (SELECT COALESCE(SUM(subtotal), 0) FROM hotel_bookings   WHERE booking_id = b.booking_id)
             + (SELECT COALESCE(SUM(subtotal), 0) FROM package_bookings WHERE booking_id = b.booking_id)
          FROM bookings b
        UNION ALL
        SELECT 'flight_bookings.num_passengers', fb.id, fb.num_passengers,
               (SELECT COUNT(*) FROM booking_travelers bt WHERE bt.booking_id = fb.booking_id)
          FROM flight_bookings fb
        UNION ALL
        SELECT 'package_bookings.num_people', pb.id, pb.num_people,
               (SELECT COUNT(*) FROM booking_travelers bt WHERE bt.booking_id = pb.booking_id)
          FROM package_bookings pb
        UNION ALL
        SELECT 'payments.amount', p.payment_id, p.amount, b.total_amount
          FROM payments p
          JOIN bookings b ON b.booking_id = p.booking_id
         WHERE p.status = 'success'
       ) chk
 WHERE stored_value <> expected_value;
