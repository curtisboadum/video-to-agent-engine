"""Offline roster and catalogue-injection tests.

The default suite must never hit the network. These tests inject the checked-in
OpenRouter catalogue snapshot, so they prove the free-model guard can run
offline and that the pinned roster is exactly four free voters plus one free
chairman.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "openrouter-models.json"

sys.path.insert(0, str(ROOT / "skills" / "video-to-agent" / "scripts"))

import council  # noqa: E402
import free_models  # noqa: E402
import qa_council  # noqa: E402


def _payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _fail_network(*_args, **_kwargs):
    raise AssertionError("offline path must not fetch or read a live catalogue")


class TestCatalogueInjection:
    def test_assert_free_accepts_pinned_model_from_injected_catalogue(self):
        model = council.COUNCIL[0].model
        assert free_models.assert_free(
            model, catalogue_path=str(FIXTURE)) is True

    def test_assert_free_rejects_paid_counterpart_from_injected_catalogue(self):
        with pytest.raises(SystemExit):
            free_models.assert_free(
                "nvidia/nemotron-3-ultra-550b-a55b",
                catalogue_path=str(FIXTURE))

    def test_assert_free_rejects_unknown_model_from_injected_catalogue(self):
        with pytest.raises(SystemExit):
            free_models.assert_free(
                "openai/gpt-5.6", catalogue_path=str(FIXTURE))

    def test_build_reviewers_uses_injected_catalogue_without_network(
            self, monkeypatch):
        monkeypatch.setattr(free_models, "load_cache", _fail_network)
        monkeypatch.setattr(free_models, "_fetch_models", _fail_network)

        reviewers = qa_council.build_reviewers(catalogue_path=str(FIXTURE))

        assert len(reviewers) == len(qa_council.DEFAULT_REVIEWERS)
        assert len({r.name for r in reviewers}) == len(reviewers)
        for reviewer in reviewers:
            assert reviewer.model.endswith(":free")

    def test_build_reviewers_fails_closed_when_pinned_model_disappears(
            self, tmp_path):
        payload = _payload()
        missing = qa_council.DEFAULT_REVIEWERS[0].model
        payload["data"] = [m for m in payload["data"] if m["id"] != missing]
        catalogue = tmp_path / "catalogue.json"
        catalogue.write_text(json.dumps(payload), encoding="utf-8")

        with pytest.raises(SystemExit):
            qa_council.build_reviewers(catalogue_path=str(catalogue))

    def test_run_full_council_uses_injected_catalogue_without_network(
            self, monkeypatch):
        monkeypatch.setattr(free_models, "load_cache", _fail_network)
        monkeypatch.setattr(free_models, "_fetch_models", _fail_network)

        def runner(model_id, prompt):
            if "FINAL RANKING" in prompt:
                return "FINAL RANKING:\n1. Response A"
            if "Chairman" in prompt:
                return "synthesis"
            return "opinion"

        result = council.run_full_council(
            "offline question", runner=runner, catalogue_path=str(FIXTURE))
        assert result["stage3"]["response"] == "synthesis"
        assert len(result["stage1"]) == 4

    def test_run_gate_uses_injected_catalogue_without_network(self, monkeypatch):
        monkeypatch.setattr(free_models, "load_cache", _fail_network)
        monkeypatch.setattr(free_models, "_fetch_models", _fail_network)

        verdict = json.dumps({
            "scores": {"spec_compliance": 9, "completeness": 9,
                       "correctness": 9, "runnability": 9, "provenance": 9},
            "critical_issues": [],
            "notes": "ok",
        })

        result = qa_council.run_gate(
            "SPEC", "ARTIFACT", runner=lambda model_id, prompt: verdict,
            catalogue_path=str(FIXTURE))
        assert result["verdict"] == "PASS"

    def test_load_catalogue_rejects_malformed_payload(self, tmp_path):
        bad = tmp_path / "bad.json"
        bad.write_text('{"data": "not-a-list"}', encoding="utf-8")
        with pytest.raises(ValueError):
            free_models.load_catalogue(str(bad))


class TestPinnedRoster:
    def test_exactly_four_distinct_free_voters_and_one_free_chairman(self):
        voters = council.COUNCIL
        assert len(voters) == 4
        assert len({p.name for p in voters}) == 4
        assert len({p.model for p in voters}) == 4

        for persona in voters + [council.CHAIRMAN]:
            assert persona.model.endswith(":free"), persona.model

        assert council.CHAIRMAN.model not in {p.model for p in voters}
        assert len({p.model for p in voters} | {council.CHAIRMAN.model}) == 5

    def test_every_pinned_id_is_zero_priced_in_the_fixture(self):
        by_id = {m["id"]: m for m in _payload()["data"]}
        for persona in council.COUNCIL + [council.CHAIRMAN]:
            assert persona.model in by_id, persona.model
            assert free_models.is_free(by_id[persona.model]["pricing"]), \
                persona.model

    def test_models_json_matches_council(self):
        record = json.loads((ROOT / "models.json").read_text(encoding="utf-8"))
        assert [m["id"] for m in record["voters"]] == \
            [p.model for p in council.COUNCIL]
        assert record["chairman"]["id"] == council.CHAIRMAN.model
        assert record["verified_at"]

    def test_models_md_lists_every_pinned_id(self):
        text = (ROOT / "MODELS.md").read_text(encoding="utf-8")
        for persona in council.COUNCIL + [council.CHAIRMAN]:
            assert persona.model in text, persona.model
