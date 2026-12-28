-- =====================================================================
-- House Price Prediction System - Seed Data Script
-- Strictly aligns with documented 9-table schema
-- Tables: CUSTOMER, ADMIN, CATEGORY, PROPERTY, PREDICTION, SHORTLIST, PAYMENT, REVIEW, ML_MODEL
-- =====================================================================

USE `house_price_prediction`;

-- 1. Insert Initial Categories
INSERT INTO `CATEGORY` (`Category_ID`, `Category_Name`, `Description`, `Status`) VALUES
(1, 'Residential Apartment', 'Modern multi-family apartment units and residential flats', 'Active'),
(2, 'Luxury Villa', 'Individual premium detached villas and garden estates', 'Active'),
(3, 'Penthouse', 'Top-floor luxury residences with rooftop terraces and panoramic views', 'Active'),
(4, 'Premium Independent House', 'Standalone gated independent houses and duplexes', 'Active'),
(5, 'Commercial Office Space', 'Corporate business spaces, tech desks, and boutique offices', 'Active')
ON DUPLICATE KEY UPDATE `Category_Name` = VALUES(`Category_Name`);

-- 2. Insert Customers (Buyer & Seller)
-- Passwords hashed using standard Werkzeug scrypt format
-- Buyer: BuyerPass2026
-- Seller: SellerPass2026
INSERT INTO `CUSTOMER` (`Customer_ID`, `Name`, `Email`, `Password`, `Phone`, `Address`, `Role`, `Status`) VALUES
(101, 'Rahul Patel', 'buyer@example.com', 'scrypt:32768:8:1$lJ5tICobrgt6qPif$c095ac271b5c2437168a62630bff33de46b9d56eee1bd7a8e3fb961ef9fa4311a199ae167cc409eecd4b785855c593fb7be4d7234b69212b975b8cf902840bf7', '+91 9876543210', 'Bodakdev, Ahmedabad, Gujarat', 'Buyer', 'Active'),
(102, 'Aarav Patel', 'seller@example.com', 'scrypt:32768:8:1$vsHmnl6VWoznBLEh$17ee25b62133c92a6361bb2855000d1e00459ad91035ee1e283da6fdfa957a0ab4fdcacbda705e9b26a5565c945c2ada4f8b6f67b56e29aa742830b71b5ddef9', '+91 9898012345', 'Satellite, Ahmedabad, Gujarat', 'Seller', 'Active'),
(103, 'Priya Shah', 'priya.buyer@example.com', 'scrypt:32768:8:1$lJ5tICobrgt6qPif$c095ac271b5c2437168a62630bff33de46b9d56eee1bd7a8e3fb961ef9fa4311a199ae167cc409eecd4b785855c593fb7be4d7234b69212b975b8cf902840bf7', '+91 9825123456', 'Prahlad Nagar, Ahmedabad', 'Buyer', 'Active')
ON DUPLICATE KEY UPDATE `Name` = VALUES(`Name`);

-- 3. Insert Administrator
-- Admin: AdminPass2026
INSERT INTO `ADMIN` (`Admin_ID`, `Name`, `Email`, `Password`, `Status`) VALUES
(1, 'System Administrator', 'admin@housepredict.internal', 'scrypt:32768:8:1$1FXsFek71W9hq6Aa$1fe597115d41619829a6279b05cc6b59e84f9c4c4c2928862e019da4e7a517e21f0a04e670f33caec3f31dd6550063ee1bd9f4404110f5886a56f7ae95a7ea94', 'Active')
ON DUPLICATE KEY UPDATE `Name` = VALUES(`Name`);

-- 4. Insert Verified Property Listings
INSERT INTO `PROPERTY` (`Property_ID`, `Seller_ID`, `Category_ID`, `Property_Name`, `Property_Type`, `Address`, `Area`, `Bedrooms`, `Bathrooms`, `Listed_Price`, `Description`, `Image_Path`, `Status`, `Created_Date`) VALUES
(1001, 102, 1, 'Skyline Premium Residence', 'Apartment', 'Bodakdev, Ahmedabad', 1450.00, 3, 2, 8200000.00, 'Skyline Premium Residence is a modern 3BHK apartment in Bodakdev, Ahmedabad, designed for comfortable urban living with spacious interiors, contemporary finishes and convenient access to key city destinations.', 'assets/images/properties/architectural_photograph_of_a_luxury_modern_apartment_building_exterior_in.png', 'Available', '2026-09-19'),
(1002, 102, 2, 'Tranquil Garden Villa', 'Villa', 'Prahlad Nagar, Ahmedabad', 2800.00, 4, 4, 18500000.00, 'Tranquil Garden Villa offers unmatched luxury living nestled in lush greenery, featuring private landscaped garden, home automation, and expansive sunlit rooms.', 'assets/images/properties/architectural_photograph_of_a_tranquil_luxury_modern_garden_villa_in_prahlad.png', 'Available', '2026-09-20'),
(1003, 102, 3, 'The Crown Sky Penthouse', 'Penthouse', 'SG Highway, Ahmedabad', 3500.00, 4, 5, 27500000.00, 'Panoramic city skyline vistas with exclusive private elevator access, infinite rooftop terrace, and Italian marble finishes throughout.', 'assets/images/properties/architectural_photography_of_a_luxury_penthouse_rooftop_terrace_apartment_with.png', 'Available', '2026-09-22'),
(1004, 102, 1, 'Serene Lakeview Residency', 'Apartment', 'Vastrapur, Ahmedabad', 1150.00, 2, 2, 6200000.00, 'Elegant 2 BHK apartment near Vastrapur Lake, offering calm environment, modular kitchen, dedicated basement parking, and clubhouse access.', 'assets/images/properties/interior_photography_of_a_luxury_modern_apartment_living_room_in_ahmedabad.png', 'Available', '2026-09-24'),
(1005, 102, 4, 'Emerald Estate Duplex', 'Premium Home', 'Satellite, Ahmedabad', 2200.00, 3, 3, 13500000.00, 'A masterfully constructed 3 BHK duplex home with private driveway, modern wooden decks, and proximity to leading international schools.', 'assets/images/properties/architectural_photograph_of_a_modern_luxury_skyline_villa_in_sg_highway.png', 'Available', '2026-09-25'),
(1006, 102, 1, 'Westgate Executive Suite', 'Apartment', 'Thaltej, Ahmedabad', 1650.00, 3, 3, 9800000.00, 'High-rise executive apartment equipped with state-of-the-art gym, Olympic lap pool, round-the-clock concierge, and EV charging points.', 'assets/images/properties/interior_photography_of_a_modern_master_bedroom_in_a_luxury_apartment_plush.png', 'Available', '2026-09-26')
ON DUPLICATE KEY UPDATE `Property_Name` = VALUES(`Property_Name`);

-- 5. Insert Sample ML Model Record
INSERT INTO `ML_MODEL` (`Model_ID`, `Model_Name`, `Version`, `Accuracy`, `R2_Score`, `RMSE`, `Artifact_Path`, `Training_Date`, `Status`) VALUES
(1, 'Random Forest Regressor', 'v2.0', 91.80, 0.9180, 385000.00, 'ml/artifacts/rf_model_v2.joblib', '2026-09-15', 'Active')
ON DUPLICATE KEY UPDATE `Model_Name` = VALUES(`Model_Name`);

-- 6. Insert Historical Prediction Records
INSERT INTO `PREDICTION` (`Prediction_ID`, `Customer_ID`, `Property_ID`, `Area`, `Location`, `Bedrooms`, `Bathrooms`, `Property_Type`, `Predicted_Price`, `Model_Version`, `Prediction_Date`) VALUES
(2001, 101, 1001, 1450.00, 'Bodakdev, Ahmedabad', 3, 2, 'Apartment', 7850000.00, 'v2.0', '2026-09-19 10:30:00'),
(2002, 101, 1002, 2800.00, 'Prahlad Nagar, Ahmedabad', 4, 4, 'Villa', 17900000.00, 'v2.0', '2026-09-20 14:15:00'),
(2003, 103, 1004, 1150.00, 'Vastrapur, Ahmedabad', 2, 2, 'Apartment', 5950000.00, 'v2.0', '2026-09-25 16:40:00')
ON DUPLICATE KEY UPDATE `Predicted_Price` = VALUES(`Predicted_Price`);

-- 7. Insert Initial Shortlist Records
INSERT INTO `SHORTLIST` (`Shortlist_ID`, `Customer_ID`, `Property_ID`, `Added_Date`) VALUES
(301, 101, 1001, '2026-09-19'),
(302, 101, 1002, '2026-09-20'),
(303, 103, 1004, '2026-09-25')
ON DUPLICATE KEY UPDATE `Added_Date` = VALUES(`Added_Date`);

-- 8. Insert Initial Reviews
INSERT INTO `REVIEW` (`Review_ID`, `Customer_ID`, `Property_ID`, `Rating`, `Comment`, `Review_Date`) VALUES
(601, 101, 1001, 5, 'Spacious 3 BHK apartment with exceptional light and prime connectivity in Bodakdev. Great community.', '2026-09-20'),
(602, 103, 1004, 4, 'Peaceful area near Vastrapur lake with quick metro access. Maintenance is well managed.', '2026-09-26')
ON DUPLICATE KEY UPDATE `Comment` = VALUES(`Comment`);

-- 9. Insert Simulated Demo Payment Record (College Demonstration Tagged)
INSERT INTO `PAYMENT` (`Payment_ID`, `Customer_ID`, `Property_ID`, `Payment_Type`, `Amount`, `Payment_Method`, `Transaction_ID`, `Payment_Date`, `Payment_Status`, `Is_Demo`) VALUES
(401, 101, 1001, 'Token Booking (Simulated)', 8200.00, 'UPI (Demo)', 'TXN-DEMO-2026-458921', '2026-09-29 11:30:00', 'Successful', 1)
ON DUPLICATE KEY UPDATE `Payment_Status` = VALUES(`Payment_Status`);
