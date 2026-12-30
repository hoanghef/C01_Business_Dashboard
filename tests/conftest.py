import json

import pytest


@pytest.fixture
def observed(record_property):
    """Ghi giá trị đã kiểm tra vào kết quả JUnit của chính ca đó."""
    def record(**values):
        record_property("observed", json.dumps(values, ensure_ascii=False))

    return record
