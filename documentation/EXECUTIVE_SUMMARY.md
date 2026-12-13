# Executive Summary — Healthcare Operations Analytics

## Purpose
The report supports healthcare leadership with a consolidated view of appointment throughput, patient access, department workload, collections and patient experience. All observations below are calculated from the supplied synthetic assessment workbook.

## KPI snapshot
| Measure | Source-checked result |
|---|---:|
| Scheduled encounters | 18,000 |
| Completed encounters | 13,997 |
| Completion rate | 77.76% |
| Cancelled | 1,638 |
| No-show | 1,496 |
| Rescheduled | 869 |
| Billed amount | ₹76,946,550.00 |
| Collected amount | ₹59,828,736.30 |
| Operating cost | ₹46,808,703.49 |
| Average wait (completed only) | 32.54 minutes |
| Average consultation (completed only) | 28.17 minutes |
| Average satisfaction | 4.07 / 5 |

## Three insights
1. **Appointment throughput:** 13,997 of 18,000 scheduled encounters were completed, giving a 77.76% completion rate. The remaining 4,003 records comprise cancellations, no-shows and reschedules; they remain in the denominator because the assignment defines the fact grain as scheduled encounters.
2. **Department workload and completion:** General Medicine has the highest workload at 2,505 encounters. Oncology has the lowest department completion rate (76.7%), while Gynecology has the highest (79.3%). Differences are descriptive and should be investigated alongside visit mix and status composition.
3. **Financial conversion:** ₹59.83M was collected against ₹76.95M billed, an overall collection rate of approximately 77.76%. The dashboard should let managers identify payer and claim-date patterns for follow-up.

## Three recommendations
1. Segment cancelled, no-show and rescheduled appointments by department, visit type and month. Pilot targeted reminders and simpler rescheduling in the areas with the largest avoidable losses.
2. Review Oncology's appointment status mix and workflow, and examine capacity planning in General Medicine due to its highest encounter volume. Validate operational causes with department leaders before changing staffing or slots.
3. Use payer and claim-date views to prioritise outstanding collections. Monitor collection rate and ageing/claim follow-up where supporting fields are available; do not infer collection delay causes from this workbook alone.

## Definitions and caveats
- Completion rate = completed encounters / all scheduled encounters.
- Average wait and consultation duration are calculated for completed encounters only.
- Satisfaction is blank for non-completed encounters; the average excludes blanks.
- Readmission rate in the proposed model = readmission-flagged encounters / completed encounters.
- Net contribution = collected amount minus operating cost; this is a simplified operational metric, not audited profit.
- The data is synthetic. Findings must not be represented as actual hospital performance or causal conclusions.
