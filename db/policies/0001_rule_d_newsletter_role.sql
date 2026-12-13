-- Rule D: the newsletter's read-only role.
--
-- Track A (the statutory menu check) and Track B (the parent newsletter) share one
-- Postgres instance, which is correct and cheap. But Track B must never be able to
-- see a check result, a criterion ID or a standards version, because that is the one
-- place where the statutory check could leak into a nutrition judgement.
--
-- "A rule a tired operator must remember on a Thursday is not a rule." So this is
-- grants, and scripts/gates/rule_d.py fails the build if the grants ever drift.
--
-- Apply with: psql -f db/policies/0001_rule_d_newsletter_role.sql

BEGIN;

-- ---------------------------------------------------------------- Track A tables
CREATE TABLE IF NOT EXISTS caterers (
    slug            text PRIMARY KEY,
    name            text NOT NULL
);

CREATE TABLE IF NOT EXISTS schools (
    urn             integer PRIMARY KEY,          -- URN is the real key
    slug            text UNIQUE NOT NULL,          -- name-town, permanent, renames 301'd
    name            text NOT NULL,
    local_authority text,
    caterer_slug    text REFERENCES caterers(slug)
);

CREATE TABLE IF NOT EXISTS menus (
    id              bigserial PRIMARY KEY,
    caterer_slug    text NOT NULL REFERENCES caterers(slug),
    term            text NOT NULL,
    source_url      text NOT NULL,
    sha256          text NOT NULL,
    fetched_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS menu_dishes (
    id              bigserial PRIMARY KEY,
    menu_id         bigint NOT NULL REFERENCES menus(id),
    week_number     integer NOT NULL,
    day             text NOT NULL,
    slot            text NOT NULL,                 -- main | veg | side | dessert
    dish_name       text NOT NULL
);

-- The table Track B must never reach.
CREATE TABLE IF NOT EXISTS check_results (
    id                       bigserial PRIMARY KEY,
    caterer_slug             text NOT NULL REFERENCES caterers(slug),
    term                     text NOT NULL,
    standards_version        text NOT NULL,        -- rule 4
    menu_sha256              text NOT NULL,
    assessed_on              date NOT NULL,
    right_of_reply_opened_on date,
    published                boolean NOT NULL DEFAULT false,
    summary                  text NOT NULL
);

CREATE TABLE IF NOT EXISTS check_criteria (
    check_id        bigint NOT NULL REFERENCES check_results(id),
    criterion_id    text NOT NULL,                 -- SFS-01..07 / EYFS-01..07
    met             boolean NOT NULL,
    citation_url    text NOT NULL,
    PRIMARY KEY (check_id, criterion_id)
);

-- Layer 2 is the institution's own declaration. Separate table, rule 5.
CREATE TABLE IF NOT EXISTS provenance_declarations (
    id                           bigserial PRIMARY KEY,
    school_urn                   integer NOT NULL REFERENCES schools(urn),
    scratch_cooking_declaration  text,
    declared_by_role             text NOT NULL,
    declared_on                  date NOT NULL,
    renewal_due                  date NOT NULL
);

-- ------------------------------------------------- Track B's read-only surface
-- NOTE: DROP before CREATE. Postgres refuses CREATE OR REPLACE VIEW when the new
-- definition removes a column, so if a bad migration ever widened this view, a
-- re-apply of this file would roll back silently and leave the breach in place.
-- Found by running the rule-d gate against a widened view on 13 Dec 2026.
DROP VIEW IF EXISTS newsletter_menu_view;

-- school_slug, day and dish_name. No criterion ID, no result, no score, no version.
CREATE VIEW newsletter_menu_view AS
SELECT s.slug        AS school_slug,
       d.week_number,
       d.day,
       d.dish_name
FROM   menu_dishes d
JOIN   menus   m ON m.id = d.menu_id
JOIN   schools s ON s.caterer_slug = m.caterer_slug;

-- ------------------------------------------------------------------ the role
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'newsletter_ro') THEN
        CREATE ROLE newsletter_ro NOLOGIN;
    END IF;
END
$$;

-- Start from nothing, then grant exactly one view.
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM newsletter_ro;
REVOKE ALL ON SCHEMA public FROM newsletter_ro;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM newsletter_ro;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA public FROM newsletter_ro;

GRANT USAGE ON SCHEMA public TO newsletter_ro;
GRANT SELECT ON newsletter_menu_view TO newsletter_ro;

-- Future tables must not be granted to this role by default.
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM newsletter_ro;

COMMIT;
