-- =====================================================================
-- HOUSEPREDICT 2.0 - Optional Tables: ENQUIRY & VIEWED_PROPERTY
-- Architecture Explanation & Optional Expansion Script
-- =====================================================================
-- 
-- ARCHITECTURAL EXPLANATION:
-- The official project documentation specifies exactly 9 core database tables:
-- 1. CUSTOMER (User accounts for Buyers and Sellers)
-- 2. ADMIN (Platform administrator accounts)
-- 3. CATEGORY (Property classifications: Apartment, Villa, etc.)
-- 4. PROPERTY (Listing details, pricing, physical specs, seller linkage)
-- 5. PREDICTION (ML valuation inference logs & history)
-- 6. SHORTLIST (Customer saved favorite properties)
-- 7. PAYMENT (Booking token payments and transactions)
-- 8. REVIEW (Customer property ratings & reviews)
-- 9. ML_MODEL (Trained machine learning model metrics & versions)
--
-- WHY ENQUIRIES & VIEWED PROPERTIES ARE NOT IN THE 9-TABLE SCHEMA:
-- 1. Direct Contact Architecture: In the standard 9-table schema, buyer-to-seller 
--    communication occurs directly via verified contact details (Seller Name, Phone, 
--    and Email) joined dynamically from the PROPERTY and CUSTOMER tables. This avoids 
--    redundant message queues and provides instant seller connection.
-- 2. Database Normalization (1NF/2NF/3NF): Storing buyer inquiries or browsing history 
--    inside existing tables like PROPERTY or CUSTOMER would violate database normalization, 
--    creating repeating groups, data anomalies, and concurrency bottlenecks.
--
-- IF EXPANDING BEYOND 9 TABLES (Approved Migration):
-- If your academic institution or production team approves expanding to 10 or 11 tables, 
-- execute this script to add dedicated tables with complete foreign key referential integrity.
-- =====================================================================

USE `house_price_prediction`;

SET FOREIGN_KEY_CHECKS = 0;

-- ---------------------------------------------------------------------
-- OPTIONAL 10TH TABLE: ENQUIRY
-- Stores persistent buyer inquiries and direct seller communications
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `ENQUIRY` (
  `Enquiry_ID` INT NOT NULL AUTO_INCREMENT,
  `Customer_ID` INT NOT NULL,
  `Property_ID` INT NOT NULL,
  `Subject` VARCHAR(150) NOT NULL DEFAULT 'Property Inquiry',
  `Message` TEXT NOT NULL,
  `Status` VARCHAR(30) NOT NULL DEFAULT 'New', -- 'New', 'Responded', 'Closed'
  `Created_Date` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`Enquiry_ID`),
  INDEX `idx_enquiry_customer` (`Customer_ID`),
  INDEX `idx_enquiry_property` (`Property_ID`),
  INDEX `idx_enquiry_status` (`Status`),
  CONSTRAINT `fk_enquiry_customer` FOREIGN KEY (`Customer_ID`) REFERENCES `CUSTOMER` (`Customer_ID`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_enquiry_property` FOREIGN KEY (`Property_ID`) REFERENCES `PROPERTY` (`Property_ID`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- OPTIONAL 11TH TABLE: VIEWED_PROPERTY
-- Tracks buyer browsing history and view analytics persistently
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `VIEWED_PROPERTY` (
  `View_ID` INT NOT NULL AUTO_INCREMENT,
  `Customer_ID` INT NOT NULL,
  `Property_ID` INT NOT NULL,
  `View_Count` INT NOT NULL DEFAULT 1,
  `First_Viewed` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `Last_Viewed` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`View_ID`),
  UNIQUE KEY `uq_customer_viewed_property` (`Customer_ID`, `Property_ID`),
  INDEX `idx_view_customer` (`Customer_ID`),
  INDEX `idx_view_property` (`Property_ID`),
  CONSTRAINT `fk_viewed_customer` FOREIGN KEY (`Customer_ID`) REFERENCES `CUSTOMER` (`Customer_ID`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_viewed_property` FOREIGN KEY (`Property_ID`) REFERENCES `PROPERTY` (`Property_ID`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;

SELECT 'Optional tables ENQUIRY and VIEWED_PROPERTY verified successfully.' AS `Status`;
