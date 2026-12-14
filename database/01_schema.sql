
DROP DATABASE IF EXISTS travelgo;
CREATE DATABASE travelgo CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

USE travelgo;



CREATE TABLE users (
  user_id       INT AUTO_INCREMENT PRIMARY KEY,
  email         VARCHAR(100) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  full_name     VARCHAR(100) NOT NULL,
  phone         VARCHAR(20) NULL,
  role          ENUM('customer', 'admin') NOT NULL DEFAULT 'customer',
  is_active     BOOLEAN NOT NULL DEFAULT TRUE,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_users_email UNIQUE (email)
);



CREATE TABLE destinations (
  destination_id INT AUTO_INCREMENT PRIMARY KEY,
  city           VARCHAR(100) NOT NULL,
  country        VARCHAR(100) NOT NULL,
  airport_code   CHAR(3) NOT NULL,
  description    TEXT NULL,
  image_url      VARCHAR(500) NULL,
  CONSTRAINT uq_destinations_airport UNIQUE (airport_code)
);

CREATE TABLE airlines (
  airline_id INT AUTO_INCREMENT PRIMARY KEY,
  name       VARCHAR(100) NOT NULL,
  code       CHAR(2) NOT NULL,
  CONSTRAINT uq_airlines_code UNIQUE (code)
);

CREATE TABLE flights (
  flight_id       INT AUTO_INCREMENT PRIMARY KEY,
  airline_id      INT NOT NULL,
  flight_no       VARCHAR(10) NOT NULL,
  origin_id       INT NOT NULL,
  dest_id         INT NOT NULL,
  depart_time     DATETIME NOT NULL,
  arrive_time     DATETIME NOT NULL,
  price           DECIMAL(12,2) NOT NULL,
  total_seats     INT NOT NULL,
  available_seats INT NOT NULL DEFAULT 0,
  is_active       BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT uq_flights_no_time UNIQUE (flight_no, depart_time),
  CONSTRAINT fk_flights_airline FOREIGN KEY (airline_id) REFERENCES airlines (airline_id) ON DELETE RESTRICT,
  CONSTRAINT fk_flights_origin  FOREIGN KEY (origin_id)  REFERENCES destinations (destination_id) ON DELETE RESTRICT,
  CONSTRAINT fk_flights_dest    FOREIGN KEY (dest_id)    REFERENCES destinations (destination_id) ON DELETE RESTRICT,
  CONSTRAINT chk_flights_route  CHECK (origin_id <> dest_id),
  CONSTRAINT chk_flights_time   CHECK (arrive_time > depart_time),
  CONSTRAINT chk_flights_price  CHECK (price > 0),
  CONSTRAINT chk_flights_seats  CHECK (total_seats > 0 AND available_seats BETWEEN 0 AND total_seats),
  INDEX idx_flights_search (origin_id, dest_id, depart_time)
);

CREATE TABLE hotels (
  hotel_id       INT AUTO_INCREMENT PRIMARY KEY,
  destination_id INT NOT NULL,
  name           VARCHAR(150) NOT NULL,
  address        VARCHAR(255) NOT NULL,
  star_rating    TINYINT NOT NULL,
  description    TEXT NULL,
  image_url      VARCHAR(500) NULL,
  is_active      BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT fk_hotels_destination FOREIGN KEY (destination_id) REFERENCES destinations (destination_id) ON DELETE RESTRICT,
  CONSTRAINT chk_hotels_star       CHECK (star_rating BETWEEN 1 AND 5)
);

CREATE TABLE room_types (
  room_type_id    INT AUTO_INCREMENT PRIMARY KEY,
  hotel_id        INT NOT NULL,
  name            VARCHAR(50) NOT NULL,
  capacity        INT NOT NULL,
  price_per_night DECIMAL(12,2) NOT NULL,
  total_rooms     INT NOT NULL,
  CONSTRAINT uq_room_types_hotel_name UNIQUE (hotel_id, name),
  CONSTRAINT fk_room_types_hotel     FOREIGN KEY (hotel_id) REFERENCES hotels (hotel_id) ON DELETE CASCADE,
  CONSTRAINT chk_room_types_capacity CHECK (capacity > 0),
  CONSTRAINT chk_room_types_price    CHECK (price_per_night > 0),
  CONSTRAINT chk_room_types_rooms    CHECK (total_rooms > 0)
);

CREATE TABLE tour_packages (
  package_id     INT AUTO_INCREMENT PRIMARY KEY,
  destination_id INT NOT NULL,
  title          VARCHAR(150) NOT NULL,
  description    TEXT NULL,
  itinerary      TEXT NULL,
  duration_days  INT NOT NULL,
  base_price     DECIMAL(12,2) NOT NULL,
  image_url      VARCHAR(500) NULL,
  is_active      BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT fk_tour_packages_destination FOREIGN KEY (destination_id) REFERENCES destinations (destination_id) ON DELETE RESTRICT,
  CONSTRAINT chk_tour_packages_duration   CHECK (duration_days > 0),
  CONSTRAINT chk_tour_packages_price      CHECK (base_price > 0)
);

CREATE TABLE package_schedules (
  schedule_id     INT AUTO_INCREMENT PRIMARY KEY,
  package_id      INT NOT NULL,
  start_date      DATE NOT NULL,
  end_date        DATE NOT NULL,
  total_slots     INT NOT NULL,
  available_slots INT NOT NULL DEFAULT 0,
  CONSTRAINT fk_schedules_package FOREIGN KEY (package_id) REFERENCES tour_packages (package_id) ON DELETE CASCADE,
  CONSTRAINT chk_schedules_dates  CHECK (end_date >= start_date),
  CONSTRAINT chk_schedules_slots  CHECK (total_slots > 0 AND available_slots BETWEEN 0 AND total_slots),
  CONSTRAINT uq_schedules_package_date UNIQUE (package_id, start_date)
);



CREATE TABLE bookings (
  booking_id   INT AUTO_INCREMENT PRIMARY KEY,
  booking_code VARCHAR(20) NOT NULL,
  user_id      INT NOT NULL,
  total_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
  status       ENUM('pending', 'confirmed', 'completed', 'cancelled') NOT NULL DEFAULT 'pending',
  created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_bookings_code   UNIQUE (booking_code),
  CONSTRAINT fk_bookings_user   FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE RESTRICT,
  CONSTRAINT chk_bookings_total CHECK (total_amount >= 0),
  INDEX idx_bookings_user   (user_id, created_at),
  INDEX idx_bookings_status (status, created_at)
);


CREATE TABLE flight_bookings (
  id             INT AUTO_INCREMENT PRIMARY KEY,
  booking_id     INT NOT NULL,
  flight_id      INT NOT NULL,
  num_passengers INT NOT NULL,
  subtotal       DECIMAL(12,2) NOT NULL,
  CONSTRAINT fk_fb_booking        FOREIGN KEY (booking_id) REFERENCES bookings (booking_id) ON DELETE CASCADE,
  CONSTRAINT fk_fb_flight         FOREIGN KEY (flight_id)  REFERENCES flights (flight_id)   ON DELETE RESTRICT,
  CONSTRAINT uq_fb_booking_flight UNIQUE (booking_id, flight_id),
  CONSTRAINT chk_fb_passengers    CHECK (num_passengers > 0),
  CONSTRAINT chk_fb_subtotal      CHECK (subtotal >= 0)
);

CREATE TABLE hotel_bookings (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  booking_id   INT NOT NULL,
  room_type_id INT NOT NULL,
  check_in     DATE NOT NULL,
  check_out    DATE NOT NULL,
  num_rooms    INT NOT NULL,
  subtotal     DECIMAL(12,2) NOT NULL,
  CONSTRAINT fk_hb_booking   FOREIGN KEY (booking_id)   REFERENCES bookings (booking_id)     ON DELETE CASCADE,
  CONSTRAINT fk_hb_room_type FOREIGN KEY (room_type_id) REFERENCES room_types (room_type_id) ON DELETE RESTRICT,
  CONSTRAINT chk_hb_dates    CHECK (check_out > check_in),
  CONSTRAINT chk_hb_rooms    CHECK (num_rooms > 0),
  CONSTRAINT chk_hb_subtotal CHECK (subtotal >= 0),
  INDEX idx_hb_room_dates (room_type_id, check_in, check_out)
);

CREATE TABLE package_bookings (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  booking_id  INT NOT NULL,
  schedule_id INT NOT NULL,
  num_people  INT NOT NULL,
  subtotal    DECIMAL(12,2) NOT NULL,
  CONSTRAINT fk_pb_booking          FOREIGN KEY (booking_id)  REFERENCES bookings (booking_id)           ON DELETE CASCADE,
  CONSTRAINT fk_pb_schedule         FOREIGN KEY (schedule_id) REFERENCES package_schedules (schedule_id) ON DELETE RESTRICT,
  CONSTRAINT uq_pb_booking_schedule UNIQUE (booking_id, schedule_id),
  CONSTRAINT chk_pb_people          CHECK (num_people > 0),
  CONSTRAINT chk_pb_subtotal        CHECK (subtotal >= 0)
);

CREATE TABLE travelers (
  traveler_id   INT AUTO_INCREMENT PRIMARY KEY,
  full_name     VARCHAR(100) NOT NULL,
  passport_no   VARCHAR(20) NOT NULL,
  date_of_birth DATE NOT NULL,
  CONSTRAINT uq_travelers_passport UNIQUE (passport_no)
);

CREATE TABLE booking_travelers (
  booking_id  INT NOT NULL,
  traveler_id INT NOT NULL,
  PRIMARY KEY (booking_id, traveler_id),
  CONSTRAINT fk_bt_booking  FOREIGN KEY (booking_id)  REFERENCES bookings (booking_id)   ON DELETE CASCADE,
  CONSTRAINT fk_bt_traveler FOREIGN KEY (traveler_id) REFERENCES travelers (traveler_id) ON DELETE RESTRICT
);

CREATE TABLE payments (
  payment_id INT AUTO_INCREMENT PRIMARY KEY,
  booking_id INT NOT NULL,
  amount     DECIMAL(12,2) NOT NULL,
  method     ENUM('card', 'ewallet', 'transfer') NOT NULL,
  status     ENUM('pending', 'success', 'failed') NOT NULL,
  paid_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_payments_booking FOREIGN KEY (booking_id) REFERENCES bookings (booking_id) ON DELETE RESTRICT,
  CONSTRAINT chk_payments_amount CHECK (amount > 0),
  INDEX idx_payments_booking (booking_id, status)
);



CREATE TABLE reviews (
  review_id  INT AUTO_INCREMENT PRIMARY KEY,
  user_id    INT NOT NULL,
  package_id INT NOT NULL,
  rating     TINYINT NOT NULL,
  comment    TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_reviews_user_package UNIQUE (user_id, package_id),
  CONSTRAINT fk_reviews_user         FOREIGN KEY (user_id)    REFERENCES users (user_id)            ON DELETE RESTRICT,
  CONSTRAINT fk_reviews_package      FOREIGN KEY (package_id) REFERENCES tour_packages (package_id) ON DELETE CASCADE,
  CONSTRAINT chk_reviews_rating      CHECK (rating BETWEEN 1 AND 5)
);
