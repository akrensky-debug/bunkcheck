-- Rules the database enforces on camp facts, so a bad import, owner update or hand edit
-- fails loudly instead of reaching a parent: ages, grades and prices in range and in order,
-- a session that ends on or after it starts, a registration window that closes after it opens.
-- Every live row passed each rule on 31 December 2026. Idempotent: each is added once.
-- Grade -1 is pre-K and 0 kindergarten. The single-quoted bodies keep it applicable by hand.

DO '
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = ''camps_ages_sane'') THEN
        ALTER TABLE camps ADD CONSTRAINT camps_ages_sane
            CHECK ((age_min IS NULL OR age_min BETWEEN 0 AND 25) AND (age_max IS NULL OR age_max BETWEEN 0 AND 25) AND (age_min IS NULL OR age_max IS NULL OR age_min <= age_max));
    END IF;
END';

DO '
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = ''camps_grades_sane'') THEN
        ALTER TABLE camps ADD CONSTRAINT camps_grades_sane
            CHECK ((grade_min IS NULL OR grade_min BETWEEN -1 AND 12) AND (grade_max IS NULL OR grade_max BETWEEN -1 AND 12) AND (grade_min IS NULL OR grade_max IS NULL OR grade_min <= grade_max));
    END IF;
END';

DO '
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = ''camps_prices_sane'') THEN
        ALTER TABLE camps ADD CONSTRAINT camps_prices_sane
            CHECK ((price_per_week IS NULL OR price_per_week >= 0) AND (price_min IS NULL OR price_min >= 0) AND (price_max IS NULL OR price_max >= 0) AND (price_min IS NULL OR price_max IS NULL OR price_min <= price_max));
    END IF;
END';

DO '
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = ''camps_season_year_sane'') THEN
        ALTER TABLE camps ADD CONSTRAINT camps_season_year_sane
            CHECK (season_year IS NULL OR season_year BETWEEN 2020 AND 2100);
    END IF;
END';

DO '
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = ''camps_reviews_sane'') THEN
        ALTER TABLE camps ADD CONSTRAINT camps_reviews_sane
            CHECK ((parent_review_count IS NULL OR parent_review_count >= 0) AND (parent_review_avg IS NULL OR parent_review_avg BETWEEN 0 AND 5));
    END IF;
END';

DO '
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = ''sessions_dates_in_order'') THEN
        ALTER TABLE sessions ADD CONSTRAINT sessions_dates_in_order
            CHECK (start_date IS NULL OR end_date IS NULL OR end_date >= start_date);
    END IF;
END';

DO '
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = ''sessions_price_sane'') THEN
        ALTER TABLE sessions ADD CONSTRAINT sessions_price_sane
            CHECK (price IS NULL OR price >= 0);
    END IF;
END';

DO '
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = ''sessions_length_sane'') THEN
        ALTER TABLE sessions ADD CONSTRAINT sessions_length_sane
            CHECK ((length_days IS NULL OR length_days >= 0) AND (length_weeks IS NULL OR length_weeks >= 0));
    END IF;
END';

DO '
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = ''registration_windows_in_order'') THEN
        ALTER TABLE registration_windows ADD CONSTRAINT registration_windows_in_order
            CHECK (closes_at IS NULL OR opens_at IS NULL OR closes_at >= opens_at);
    END IF;
END';
