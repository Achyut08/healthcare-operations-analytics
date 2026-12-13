# Data Quality & Reconciliation Report

- Fact rows: 18,000
- Unique EncounterID: 18,000
- Duplicate EncounterID rows: 0
- Date dimension rows: 1,826 (2023-01-01 to 2027-12-31)
- Fact foreign-key unmatched counts: 0 across Patient, Provider, Department, Payer, Diagnosis and Encounter Date.
- DischargeDateKey nulls: 4,003
- ClaimDateKey nulls: 4,003

## Appointment status
- Completed: 13,997
- Cancelled: 1,638
- No-show: 1,496
- Rescheduled: 869

## Financial reconciliation
- Billed amount: ₹76,946,550.00
- Collected amount: ₹59,828,736.30
- Operating cost: ₹46,808,703.49
- Collection rate: 77.75%

## Service metrics
- Completion rate: 77.76%
- Average wait (completed): 32.54 minutes
- Average consultation (completed): 28.17 minutes
- Average satisfaction: 4.07/5

Null discharge/claim dates are retained and should not be filled without a documented business rule. The assignment requires all scheduled appointments to remain valid operational records, including cancelled and no-show appointments.
