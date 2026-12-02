"""Regression tests for the Unified Agent SQL guard (read-only, allowlist)."""

import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "agents"))

from unified_agent import clamp_limit, validate_sql  # noqa: E402


@pytest.mark.parametrize("sql", [
    'SELECT * FROM "auth_user"',
    'SELECT 1 UNION SELECT * FROM "auth_user"',
    "SELECT query_to_xml('select * from '||'auth_user', true, false, '') FROM leads_leads",
    'SELECT * FROM leads_leads, auth_user',
    'SELECT * FROM auth_user',
    'SELECT * FROM public.auth_user',
    'SELECT pg_sleep(10) FROM leads_leads',
    "SELECT current_setting('data_directory') FROM leads_leads",
    'SELECT * FROM leads_leads; DROP TABLE leads_leads',
    'SELECT * FROM leads_leads /* x */',
    'SELECT * FROM leads_leads FETCH FIRST 5 ROWS ONLY',
    'SELECT email INTO dump FROM leads_leads',
])
def test_guard_blocks_dangerous_sql(sql):
    ok, _ = validate_sql(sql)
    assert not ok


@pytest.mark.parametrize("sql", [
    'SELECT name FROM leads_leads LIMIT 1',
    "SELECT * FROM leads_leads WHERE name = 'drop table'",
    "SELECT * FROM leads_leads WHERE status = 'do'",
    "SELECT * FROM leads_leads WHERE name LIKE 'a;b'",
    'SELECT * FROM public.leads_leads LIMIT 1',
    'WITH x AS (SELECT * FROM leads_leads) SELECT count(*) FROM x',
    'SELECT l.name, c.name FROM leads_leads l JOIN leads_companies c ON l.company = c.name',
    'SELECT count(*) AS n FROM leads_leads',
    "SELECT date_trunc('day', now()), upper(name) FROM leads_leads",
    'WITH RECURSIVE t AS (SELECT * FROM leads_leads) SELECT * FROM t',
    'SELECT a, b FROM leads_leads WHERE x IN (1, 2)',
    'SELECT * FROM leads_leads WHERE NOT (x = 1)',
])
def test_guard_allows_crm_selects(sql):
    ok, why = validate_sql(sql)
    assert ok, why


@pytest.mark.parametrize("sql,expected", [
    ('SELECT * FROM leads_leads', 'SELECT * FROM leads_leads LIMIT 100'),
    ('SELECT * FROM leads_leads LIMIT 5', 'SELECT * FROM leads_leads LIMIT 5'),
    ('SELECT * FROM leads_leads LIMIT 100000', 'SELECT * FROM leads_leads LIMIT 100'),
    ('SELECT * FROM leads_leads LIMIT ALL', 'SELECT * FROM leads_leads LIMIT 100'),
])
def test_clamp_limit(sql, expected):
    assert clamp_limit(sql) == expected


def test_mask_pii_keeps_dates_and_numbers():
    from unified_agent import mask_pii
    assert mask_pii("date 2026-12-01 score 0.123456789") == "date 2026-12-01 score 0.123456789"
    assert mask_pii("phone +1 (415) 555-0100") == "phone [phone]"
    assert mask_pii("mail a@b.co") == "mail [email]"
