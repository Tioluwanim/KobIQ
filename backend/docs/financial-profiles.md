# Financial Profiles

`app/modules/financial_profiles/` is the source of truth for user-entered finance records.

Supported records:

- income
- expenses
- commitments
- balance snapshots
- financial preferences

Neutral `Kind` and `Frequency` types live in `financial_profiles/domain.py`; the intelligence engine consumes them and does not persist financial records.

The API:

- scopes every record to the authenticated owner
- validates dates and recurring frequencies
- stores Decimal/Numeric amounts in NGN
- treats missing information as unknown
- separates user-reported and estimated status from provider/system status
- prevents normal users from setting provider verification state
- prevents provider-verified records from unauthorised editing or deletion
