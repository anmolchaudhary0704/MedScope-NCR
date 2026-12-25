-- MedScope NCR: Relational Database Schema
CREATE DATABASE IF NOT EXISTS medscope_ncr
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE medscope_ncr;

-- 1. Regions / Districts reference table (for population-to-facility ratios)
CREATE TABLE IF NOT EXISTS dim_regions (
    region_id       INT AUTO_INCREMENT PRIMARY KEY,
    region_name     VARCHAR(100) NOT NULL UNIQUE,
    state_name      VARCHAR(100) NOT NULL,
    area_sq_km      DECIMAL(10, 2) NULL,
    population      INT NULL,
    public_beds     INT NULL,
    private_beds    INT NULL,
    data_year       INT NULL,
    source_note     VARCHAR(255) NULL
);

-- 2. Cleaned Healthcare Facilities table (from HDX / OpenStreetMap)
CREATE TABLE IF NOT EXISTS fact_facilities (
    facility_id     VARCHAR(20) PRIMARY KEY,
    name_clean      VARCHAR(255) NULL,
    facility_type   VARCHAR(30) NOT NULL,       -- hospital, clinic, doctors, other
    amenity         VARCHAR(50) NULL,
    healthcare      VARCHAR(50) NULL,
    operator_type   VARCHAR(50) NULL,           -- public / private / ngo / NULL
    emergency       VARCHAR(20) NULL,
    beds            INT NULL,                   -- strictly NULL when unverified
    region_name     VARCHAR(100) NULL,
    latitude        DECIMAL(10, 7) NOT NULL,
    longitude       DECIMAL(10, 7) NOT NULL,
    geom_source     VARCHAR(50) NULL,
    INDEX idx_facility_type (facility_type),
    INDEX idx_region_name (region_name),
    INDEX idx_lat_lon (latitude, longitude)
);