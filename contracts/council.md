# Contract: council

**Script:** `skills/video-to-agent/scripts/council.py`

## Inputs

- `query` or `--file PATH` — the material to review. `--file` wraps the file
  contents in a `<material>` block.
- `runner(model_id, prompt) -> str|None` — default `resilient_runner`: direct
  OpenRouter HTTP, then `opencode run`. Tests inject a stub.
- `guard(model_id) -> True` — default `free_models.make_guard()`; refuses any
  model not verifiably $0/$0. Tests inject a pass-through or a spy.
- `catalogue_path` — optional path to an OpenRouter-shaped JSON snapshot. When
  set, the guard reads that file and touches no cache and no network.
- `models`, `chairman` — default `COUNCIL` (four voters) and `CHAIRMAN` from
  `council.py`. IDs are pinned there and recorded in `models.json`.

## Outputs

`run_full_council` returns:
```json
{
  "stage1": [{"model": "...", "persona": "...", "response": "..."}],
  "stage2": [{"model": "...", "parsed_ranking": ["Response A", "..."]}],
  "aggregate_rankings": [{"model": "...", "average_rank": 1.33, "rankings_count": 3}],
  "stage3": {"model": "...", "response": "..."}
}
```
- Stage 1 asks each voter independently, under its persona.
- Stage 2 shows each voter the other responses anonymized as `Response A/B/...`
  and parses a `FINAL RANKING:` list. Unparseable ballots become `[]` and do
  not count.
- Stage 3 asks the chairman to synthesize; if the chairman fails, the top
  aggregate model is tried, then the first stage-1 model.

## The one check

```sh
python3 -m pytest -q tests/test_roster.py
```

It proves, offline: the roster is four distinct `:free` voters plus one
distinct `:free` chairman; every ID is $0/$0 in the checked-in catalogue; and
`build_reviewers` / `assert_free` accept an injected catalogue without reading
the cache or the network. `make verify-network` additionally checks the live
catalogue.

## Failure modes

- A pinned model is missing from the catalogue → `SystemExit` from
  `assert_free` ("FAIL CLOSED"). No paid substitution.
- A pinned model is present but priced above $0 → `SystemExit` ("REFUSED").
- No OpenRouter key and no `opencode` binary → every stage-1 response is empty;
  the result has an error chairman and empty rankings. The CLI still prints
  JSON. This is a failed review, not a pass.
- One model returns nothing → it is dropped from stage 1; the council runs with
  the rest. If all stage-1 models fail, the result has an error chairman and
  empty rankings; the CLI still prints JSON. This is a failed review, not a
  pass.
- A ballot lacks `FINAL RANKING:` → `parsed_ranking` is `[]`; it contributes
  nothing to the aggregate.
- Chairman fails → fallback to the best-ranked voter; the output records the
  fallback model in `stage3.model`.

## Limits

Peer ranking is a model opinion, not a measurement. A single chairman
synthesis can be wrong even when every voter is right. The council does not
verify facts against the source video; that is the SPEC reconciliation and
human review step.
