# IPF population generator

The Python generator is the default because it accepts the repository's YAML
marginal format and writes JSONL agents. It implements iterative proportional
fitting over a seed-cell table, validates category support, records convergence,
and samples a reproducible synthetic population.

```bash
python -m phase2_twin.ipf.ipf_generator \
  --seed data/seed/population_seed.csv \
  --marginals data/seed/marginals.yaml \
  --output outputs/twin/agents_raw.jsonl
```

The R file is a dependency-free reference. It accepts a long-form marginal CSV
with columns `variable`, `category`, and `target_share`.

IPF matches supplied one-dimensional margins. It does not prove that inferred
joint relationships are correct. Compare the synthetic joint distribution with
held-out survey microdata before using it for decisions.

