"""Live-catalogue checks. Excluded by default; run with `pytest -q -m network`.

These tests read the public OpenRouter models endpoint. They need no API key
and make no completion call. The default suite must stay offline.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "video-to-agent" / "scripts"))

import council  # noqa: E402
import free_models  # noqa: E402

pytestmark = pytest.mark.network


def test_live_catalogue_still_contains_every_pinned_model_at_zero(tmp_path):
    cache = tmp_path / "models-cache.json"
    models = free_models.refresh_cache(cache_path=str(cache))
    by_id = {m.get("id"): m for m in models}

    missing = []
    paid = []
    for persona in council.COUNCIL + [council.CHAIRMAN]:
        model = by_id.get(persona.model)
        if model is None:
            missing.append(persona.model)
        elif not free_models.is_free(model.get("pricing")):
            paid.append((persona.model, model.get("pricing")))
    assert not missing, "pinned models disappeared: %s" % missing
    assert not paid, "pinned models are no longer $0/$0: %s" % paid
