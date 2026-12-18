# Contributing

Thanks for helping Kiwis save money — compliantly.

## Ground rules

1. **No new automated source without a SOURCES.md entry** classifying
   its terms/licence, robots rules, frequency and kill criteria.
   Unknown permission = manual workflow only.
2. **No scraped data in the repo.** Fixtures must be synthetic.
   A test enforces that `data/` and `cache/` never appear.
3. **Tests stay offline.** The suite disables sockets; keep it that way.
4. **Honest maths.** Cashback never subtracts from landed price;
   unknown fields stay unknown; no "all-time low" under 90 days.
5. Standard library only, unless a dependency is truly unavoidable
   and discussed in an issue first.

## Workflow

```bash
python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m nz_savings digest
```

Open an issue before large changes. Small fixes with tests are
welcome directly as PRs.
