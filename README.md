# FinOpsFlow Billing Data Utilities

This folder contains two Python scripts for preparing and reviewing FOCUS-shaped, multi-cloud billing data. Both scripts use `pandas` and preserve original billing fields; neither fills missing costs with invented values.

## `focus_mapper_clone.py`

Maps and standardizes the raw billing CSV.

- Checks the input against the expected FOCUS-shaped columns. Extra columns are preserved; strict mode reports missing expected columns.
- Normalizes known provider names while retaining unknown provider names.
- Converts date and numeric fields to usable types. Invalid values become missing.
- Adds `Savings` (`ListCost - EffectiveCost`), `DiscountPercent`, `IsDiscounted`, `IsUntagged`, and `IsOnDemand` fields.
- Writes the mapped CSV and a JSON quality report with schema details, savings by currency, and untagged and on-demand spend summaries.

Run from the project root:

```bash
python src/focus_mapper_clone.py \
  --input "data/raw/finops billing data (1).csv" \
  --output "data/focus/finops_focus.csv" \
  --report "reports/focus_quality_report.json"
```

Use `--allow-missing-columns` to continue when expected columns are missing. `ProviderName` is still required.

## `null_handler.py`

Audits missing values and annotates the mapped billing data.

- Reports missing count, percentage, present count, and a treatment note for each column.
- Validates tag JSON, preserves missing tags, and adds `TagsStatus`.
- Adds `CommitmentDataStatus` and `ResourceMetadataStatus` to show whether related metadata is available.
- Does not replace missing costs with zero or infer that missing commitment data means no commitment usage or savings.
- Writes a processed CSV and a missing-values CSV report.

Run from the project root after the mapper:

```bash
python src/null_handler.py
```

By default, it reads `data/focus/finops_focus.csv` and writes `data/processed/finops_cleaned.csv` and `reports/missing_values_report.csv`.

## Recommended order

```text
Raw billing CSV
    -> focus_mapper_clone.py
    -> data/focus/finops_focus.csv
    -> null_handler.py
    -> data/processed/finops_cleaned.csv
```

Install the project dependencies before running the scripts. Run commands from the project root so their relative paths resolve correctly.

## Notes

- Costs and savings are summarized by `BillingCurrency`. Do not combine currencies without conversion.
- `IsOnDemand` uses the pricing category, usage, and commitment metadata available in the input. Check the classification against your provider’s billing conventions before relying on it for financial decisions.
- The mapper handles a FOCUS-shaped dataset but does not claim full FOCUS specification compliance.
