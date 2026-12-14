-- =====================================================================
-- 03_views.sql - four views shared by the reports, the back end, the stored procedure and the events.
-- =====================================================================
USE travelgo;

-- v_booking_items: every booking item as (booking_id, item_type, subtotal, start_date, end_date).
CREATE OR REPLACE VIEW v_booking_items AS
SELECT fb.booking_id, 'flight' AS item_type, fb.subtotal,
       DATE(f.depart_time) AS start_date, DATE(f.arrive_time) AS end_date
  FROM flight_bookings fb
  JOIN flights f ON f.flight_id = fb.flight_id
UNION ALL
SELECT hb.booking_id, 'hotel', hb.subtotal, hb.check_in, hb.check_out
  FROM hotel_bookings hb
UNION ALL
SELECT pb.booking_id, 'package', pb.subtotal, s.start_date, s.end_date
  FROM package_bookings pb
  JOIN package_schedules s ON s.schedule_id = pb.schedule_id;

-- v_monthly_revenue: revenue per month and product type (confirmed and completed bookings only).
CREATE OR REPLACE VIEW v_monthly_revenue AS
SELECT DATE_FORMAT(b.created_at, '%Y-%m') AS month,
       i.item_type,
       COUNT(DISTINCT b.booking_id) AS bookings,
       SUM(i.subtotal) AS revenue
  FROM bookings b
  JOIN v_booking_items i ON i.booking_id = b.booking_id
 WHERE b.status IN ('confirmed', 'completed')
 GROUP BY DATE_FORMAT(b.created_at, '%Y-%m'), i.item_type;

-- v_package_stats: one row per package with average rating, review count, people sold and revenue.
CREATE OR REPLACE VIEW v_package_stats AS
SELECT p.package_id, p.title, p.destination_id, d.city, d.country,
       p.duration_days, p.base_price, p.image_url, p.is_active,
       COALESCE(r.avg_rating, 0)   AS avg_rating,
       COALESCE(r.review_count, 0) AS review_count,
       COALESCE(s.people_sold, 0)  AS people_sold,
       COALESCE(s.revenue, 0)      AS revenue
  FROM tour_packages p
  JOIN destinations d ON d.destination_id = p.destination_id
  LEFT JOIN (SELECT package_id, ROUND(AVG(rating), 1) AS avg_rating, COUNT(*) AS review_count
               FROM reviews GROUP BY package_id) r ON r.package_id = p.package_id
  LEFT JOIN (SELECT ps.package_id, SUM(pb.num_people) AS people_sold, SUM(pb.subtotal) AS revenue
               FROM package_bookings pb
               JOIN package_schedules ps ON ps.schedule_id = pb.schedule_id
               JOIN bookings b ON b.booking_id = pb.booking_id
              WHERE b.status IN ('confirmed', 'completed')
              GROUP BY ps.package_id) s ON s.package_id = p.package_id;

-- v_flight_load: seats sold and load factor (%) of every flight.
CREATE OR REPLACE VIEW v_flight_load AS
SELECT f.flight_id, a.code AS airline_code, f.flight_no,
       o.airport_code AS origin, d.airport_code AS destination,
       f.depart_time, f.total_seats,
       f.total_seats - f.available_seats AS seats_sold,
       ROUND((f.total_seats - f.available_seats) * 100 / f.total_seats, 1) AS load_factor_pct
  FROM flights f
  JOIN airlines a     ON a.airline_id = f.airline_id
  JOIN destinations o ON o.destination_id = f.origin_id
  JOIN destinations d ON d.destination_id = f.dest_id;
