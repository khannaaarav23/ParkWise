-- ═══════════════════════════════════════════════════
-- SMART PARKING SYSTEM - FINAL SAFE DATABASE FILE
-- (No data loss • No errors • Production ready)
-- ═══════════════════════════════════════════════════

-- ─────────────────────────────────────────────
-- 1. CREATE DATABASE
-- ─────────────────────────────────────────────
CREATE DATABASE IF NOT EXISTS smart_parking
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE smart_parking;

-- ─────────────────────────────────────────────
-- 2. CREATE TABLES (SAFE)
-- ─────────────────────────────────────────────

-- parking_slots
CREATE TABLE IF NOT EXISTS parking_slots (
    slot_id INT PRIMARY KEY,
    zone VARCHAR(10) NOT NULL,
    mst_weight INT NOT NULL,
    status ENUM('free','occupied') NOT NULL DEFAULT 'free',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- fastag_accounts
CREATE TABLE IF NOT EXISTS fastag_accounts (
    fastag_id VARCHAR(20) PRIMARY KEY,
    balance DECIMAL(10,2) NOT NULL DEFAULT 500.00,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- vehicles
CREATE TABLE IF NOT EXISTS vehicles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    fastag_id VARCHAR(20) NOT NULL,
    slot_id INT NOT NULL,
    entry_gate VARCHAR(10) NOT NULL,
    exit_gate VARCHAR(10),
    color_idx INT DEFAULT 0,
    entry_time DATETIME NOT NULL,
    exit_time DATETIME,
    fee DECIMAL(10,2),
    FOREIGN KEY (slot_id) REFERENCES parking_slots(slot_id),
    FOREIGN KEY (fastag_id) REFERENCES fastag_accounts(fastag_id)
);

-- transactions
CREATE TABLE IF NOT EXISTS transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    fastag_id VARCHAR(20) NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    type VARCHAR(30) DEFAULT 'parking_fee',
    slot_id INT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (fastag_id) REFERENCES fastag_accounts(fastag_id)
);

-- ─────────────────────────────────────────────
-- 3. INSERT SLOTS (SAFE)
-- ─────────────────────────────────────────────
INSERT IGNORE INTO parking_slots (slot_id, zone, mst_weight, status) VALUES
(1,'left',1,'free'),
(2,'left',2,'free'),
(3,'left',3,'free'),
(4,'left',4,'free'),
(5,'left',5,'free'),
(6,'left',6,'free'),
(7,'left',7,'free'),
(8,'left',8,'free'),
(9,'left',9,'free'),
(10,'left',10,'free'),
(11,'right',1,'free'),
(12,'right',2,'free'),
(13,'right',3,'free'),
(14,'right',4,'free'),
(15,'right',5,'free'),
(16,'right',6,'free'),
(17,'right',7,'free'),
(18,'right',8,'free'),
(19,'right',9,'free'),
(20,'right',10,'free');

-- ─────────────────────────────────────────────
-- 4. USEFUL QUERIES
-- ─────────────────────────────────────────────

-- View all slots
SELECT * FROM parking_slots ORDER BY slot_id;

-- Active vehicles
SELECT * FROM vehicles WHERE exit_time IS NULL;

-- Full vehicle history
SELECT * FROM vehicles ORDER BY entry_time DESC;

-- Transactions
SELECT * FROM transactions ORDER BY timestamp DESC;

-- Today's revenue
SELECT COALESCE(SUM(amount),0) AS today_revenue
FROM transactions
WHERE DATE(timestamp) = CURDATE();

-- ─────────────────────────────────────────────
-- 5. SAFE RESET (USE ONLY IF NEEDED)
-- ─────────────────────────────────────────────
-- Uncomment below if you want to reset system

-- UPDATE parking_slots SET status='free';
-- DELETE FROM vehicles;
-- DELETE FROM transactions;

-- ─────────────────────────────────────────────
-- 6. STATUS MESSAGE
-- ─────────────────────────────────────────────
SELECT 'Smart Parking DB Ready ✅' AS status;
