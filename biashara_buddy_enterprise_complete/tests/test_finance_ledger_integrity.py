from pathlib import Path

APP = Path(__file__).resolve().parents[1] / 'app.py'


def test_verified_payment_ledger_is_idempotent():
    source = APP.read_text(encoding='utf-8')
    assert 'UNIQUE REFERENCES mpesa_payments(id)' in source
    assert 'INSERT OR IGNORE INTO payment_ledger' in source


def test_finance_exports_require_admin():
    source = APP.read_text(encoding='utf-8')
    route = source.split('@app.get("/admin/finance/reconciliation.csv")', 1)[1].split('@app.get("/admin/operations/metrics")', 1)[0]
    assert '@admin_required' in route


def test_operations_metrics_require_admin():
    source = APP.read_text(encoding='utf-8')
    route = source.split('@app.get("/admin/operations/metrics")', 1)[1].split('@app.get("/health")', 1)[0]
    assert '@admin_required' in route
