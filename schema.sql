-- Həftə 3 — ulduz sxemi (DuckDB)
-- Domen: kitabxana (oxucu, kitab, götürmə) · ID: M2026201140
--
-- Fakt cədvəlinin dənəvərliyi: BİR SƏTİR = BİR GÖTÜRMƏ HADİSƏSİ
-- (bir oxucunun bir kitabı bir filialda, bir tarixdə götürməsi).

DROP TABLE IF EXISTS fact_loan;
DROP TABLE IF EXISTS dim_reader;
DROP TABLE IF EXISTS dim_book;
DROP TABLE IF EXISTS dim_branch;
DROP TABLE IF EXISTS dim_date;

-- ---------------------------------------------------------------------------
-- Ölçülər
-- ---------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key    INTEGER      PRIMARY KEY,
    full_date   DATE         NOT NULL UNIQUE,
    year        INTEGER      NOT NULL CHECK (year BETWEEN 2000 AND 2100),
    month       INTEGER      NOT NULL CHECK (month BETWEEN 1 AND 12),
    day         INTEGER      NOT NULL CHECK (day BETWEEN 1 AND 31),
    quarter     INTEGER      NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month_name  VARCHAR      NOT NULL,
    weekday     INTEGER      NOT NULL CHECK (weekday BETWEEN 0 AND 6),  -- 0 = bazar ertəsi
    is_weekend  BOOLEAN      NOT NULL
);

CREATE TABLE dim_branch (
    branch_key  INTEGER  PRIMARY KEY,
    branch_name VARCHAR  NOT NULL UNIQUE
);

CREATE TABLE dim_book (
    book_key  INTEGER       PRIMARY KEY,
    book_id   INTEGER       NOT NULL UNIQUE,
    title     VARCHAR       NOT NULL,
    category  VARCHAR       NOT NULL CHECK (category IN ('A', 'B', 'C', 'D')),
    price     DECIMAL(10,2) NOT NULL CHECK (price >= 0)
);

-- SCD Type 2: bir oxucunun bir neçə versiyası ola bilər
CREATE TABLE dim_reader (
    reader_key  INTEGER  PRIMARY KEY,
    reader_id   INTEGER  NOT NULL,
    name        VARCHAR  NOT NULL,
    branch_key  INTEGER  NOT NULL REFERENCES dim_branch(branch_key),
    plan        VARCHAR  NOT NULL CHECK (plan IN ('standart', 'premium')),
    valid_from  DATE     NOT NULL,
    valid_to    DATE,
    is_current  BOOLEAN  NOT NULL,
    UNIQUE (reader_id, valid_from),
    CHECK (valid_to IS NULL OR valid_to >= valid_from)
);

-- ---------------------------------------------------------------------------
-- Fakt
-- ---------------------------------------------------------------------------
CREATE TABLE fact_loan (
    loan_key    BIGINT        PRIMARY KEY,
    event_id    INTEGER       NOT NULL UNIQUE,   -- OLTP təbii açarı
    reader_key  INTEGER       NOT NULL REFERENCES dim_reader(reader_key),
    book_key    INTEGER       NOT NULL REFERENCES dim_book(book_key),
    branch_key  INTEGER       NOT NULL REFERENCES dim_branch(branch_key),
    date_key    INTEGER       NOT NULL REFERENCES dim_date(date_key),
    quantity    INTEGER       NOT NULL CHECK (quantity BETWEEN 1 AND 4),
    revenue     DECIMAL(12,2) NOT NULL CHECK (revenue >= 0)
);
