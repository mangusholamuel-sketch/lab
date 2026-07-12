-- ============================================================
-- Sebei College Tegres — Supabase RLS Policies
-- Run this entire file in the Supabase SQL Editor
-- (https://supabase.com/dashboard → SQL Editor → New Query)
-- ============================================================

-- ──────────────────────────────────────────────────────────
-- 1. PROFILES
-- ──────────────────────────────────────────────────────────
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;

-- Drop existing policies to avoid conflicts
DROP POLICY IF EXISTS "anon_select_profiles"  ON profiles;
DROP POLICY IF EXISTS "anon_insert_profiles"  ON profiles;
DROP POLICY IF EXISTS "anon_update_profiles"  ON profiles;

-- Allow the browser anon key to read all profiles
CREATE POLICY "anon_select_profiles" ON profiles
    FOR SELECT TO anon, authenticated USING (true);

-- Allow the browser anon key to insert profiles (student provisioning)
CREATE POLICY "anon_insert_profiles" ON profiles
    FOR INSERT TO anon, authenticated WITH CHECK (true);

-- Allow updates (e.g. name changes)
CREATE POLICY "anon_update_profiles" ON profiles
    FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);


-- ──────────────────────────────────────────────────────────
-- 2. STUDENTS
-- ──────────────────────────────────────────────────────────
ALTER TABLE students ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "anon_select_students"  ON students;
DROP POLICY IF EXISTS "anon_insert_students"  ON students;
DROP POLICY IF EXISTS "anon_update_students"  ON students;
DROP POLICY IF EXISTS "anon_delete_students"  ON students;

CREATE POLICY "anon_select_students" ON students
    FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY "anon_insert_students" ON students
    FOR INSERT TO anon, authenticated WITH CHECK (true);

CREATE POLICY "anon_update_students" ON students
    FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

CREATE POLICY "anon_delete_students" ON students
    FOR DELETE TO anon, authenticated USING (true);


-- ──────────────────────────────────────────────────────────
-- 3. REPORT_CARDS  ← the table triggering the current error
-- ──────────────────────────────────────────────────────────
ALTER TABLE report_cards ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "anon_select_report_cards"  ON report_cards;
DROP POLICY IF EXISTS "anon_insert_report_cards"  ON report_cards;
DROP POLICY IF EXISTS "anon_update_report_cards"  ON report_cards;
DROP POLICY IF EXISTS "anon_delete_report_cards"  ON report_cards;

CREATE POLICY "anon_select_report_cards" ON report_cards
    FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY "anon_insert_report_cards" ON report_cards
    FOR INSERT TO anon, authenticated WITH CHECK (true);

CREATE POLICY "anon_update_report_cards" ON report_cards
    FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

CREATE POLICY "anon_delete_report_cards" ON report_cards
    FOR DELETE TO anon, authenticated USING (true);


-- ──────────────────────────────────────────────────────────
-- 4. FEES
-- ──────────────────────────────────────────────────────────
ALTER TABLE fees ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "anon_select_fees"  ON fees;
DROP POLICY IF EXISTS "anon_insert_fees"  ON fees;
DROP POLICY IF EXISTS "anon_update_fees"  ON fees;
DROP POLICY IF EXISTS "anon_delete_fees"  ON fees;

CREATE POLICY "anon_select_fees" ON fees
    FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY "anon_insert_fees" ON fees
    FOR INSERT TO anon, authenticated WITH CHECK (true);

CREATE POLICY "anon_update_fees" ON fees
    FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

CREATE POLICY "anon_delete_fees" ON fees
    FOR DELETE TO anon, authenticated USING (true);


-- ──────────────────────────────────────────────────────────
-- 5. ATTENDANCE
-- ──────────────────────────────────────────────────────────
ALTER TABLE attendance ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "anon_select_attendance"  ON attendance;
DROP POLICY IF EXISTS "anon_insert_attendance"  ON attendance;
DROP POLICY IF EXISTS "anon_update_attendance"  ON attendance;
DROP POLICY IF EXISTS "anon_delete_attendance"  ON attendance;

CREATE POLICY "anon_select_attendance" ON attendance
    FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY "anon_insert_attendance" ON attendance
    FOR INSERT TO anon, authenticated WITH CHECK (true);

CREATE POLICY "anon_update_attendance" ON attendance
    FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

CREATE POLICY "anon_delete_attendance" ON attendance
    FOR DELETE TO anon, authenticated USING (true);


-- ──────────────────────────────────────────────────────────
-- 6. ANNOUNCEMENTS
-- ──────────────────────────────────────────────────────────
ALTER TABLE announcements ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "anon_select_announcements"  ON announcements;
DROP POLICY IF EXISTS "anon_insert_announcements"  ON announcements;
DROP POLICY IF EXISTS "anon_update_announcements"  ON announcements;
DROP POLICY IF EXISTS "anon_delete_announcements"  ON announcements;

CREATE POLICY "anon_select_announcements" ON announcements
    FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY "anon_insert_announcements" ON announcements
    FOR INSERT TO anon, authenticated WITH CHECK (true);

CREATE POLICY "anon_update_announcements" ON announcements
    FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

CREATE POLICY "anon_delete_announcements" ON announcements
    FOR DELETE TO anon, authenticated USING (true);


-- ──────────────────────────────────────────────────────────
-- Done. All six tables now allow read/write via the anon key.
-- ──────────────────────────────────────────────────────────
