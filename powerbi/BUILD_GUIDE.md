# Power BI Build Guide — Healthcare Operations Analytics

## Assignment alignment
Build four report pages: Executive Overview, Department Operations, Financial & Payer Analysis, Patient Experience. The workbook is synthetic educational data. Do not publish the workbook or patient-level rows publicly. Use INR for currency.

## 1. Import and Power Query
1. Power BI Desktop → Get Data → Excel → select `Module07_Healthcare_Assessment_Dataset.xlsx`.
2. Load `Fact_Encounters`, `Dim_Patient`, `Dim_Provider`, `Dim_Department`, `Dim_Payer`, `Dim_Diagnosis`, `Dim_Date`. Keep `Security_User_Department` disconnected unless implementing and testing a secure RLS design.
3. Set data types: keys as Whole Number; date as Date; `EncounterID` and descriptive fields as Text; amounts and minutes as numeric; `SatisfactionScore` as Decimal; `ReadmissionFlag` as Whole Number.
4. Rename queries consistently (same names as table names are fine). Disable load for any staging queries.
5. Do not remove cancelled/no-show/rescheduled records. They are valid scheduled encounters. Remove only proven duplicate EncounterID rows after investigating; source has 18,000 unique encounter IDs.
6. `DischargeDateKey` and `ClaimDateKey` have blanks for 4,003 rows each. Retain blanks; these are not automatically data errors. Nulls are expected for appointments without discharge/claim events.

Import mode is appropriate because this is a compact assessment workbook and users need interactive slicing over an imported model. DirectQuery is more appropriate when data must remain in a supported source system, is very large or near-real-time, and the source can handle query load. For a cloud warehouse, authenticate to the warehouse, select curated views, preserve surrogate keys and query folding where applicable, and configure gateway/credentials and scheduled refresh as required.

## 2. Star schema
Create one-to-many, single-direction relationships from each dimension to the fact:
- Dim_Patient[PatientKey] → Fact_Encounters[PatientKey]
- Dim_Provider[ProviderKey] → Fact_Encounters[ProviderKey]
- Dim_Department[DepartmentKey] → Fact_Encounters[DepartmentKey]
- Dim_Payer[PayerKey] → Fact_Encounters[PayerKey]
- Dim_Diagnosis[DiagnosisKey] → Fact_Encounters[DiagnosisKey]
- Dim_Date[DateKey] → Fact_Encounters[EncounterDateKey] (ACTIVE)
- Dim_Date[DateKey] → Fact_Encounters[DischargeDateKey] (INACTIVE)
- Dim_Date[DateKey] → Fact_Encounters[ClaimDateKey] (INACTIVE)

Keep Security_User_Department disconnected in the base model. For row-level security, create a role using USERPRINCIPALNAME() to filter a secured bridge/department dimension and validate with View As; do not assume a disconnected table alone enforces security.

Mark Dim_Date as the date table using Dim_Date[Date]. Sort MonthName by MonthNumber and MonthYear by YearMonth. Confirm DateKey unique. If using a role-playing date dimension instead, duplicate Dim_Date into Encounter Date, Discharge Date and Claim Date tables, relate each actively to its matching fact key, and use role-specific slicers/measures.

## 3. Four-page visual blueprint

### Page 1 — Executive Overview
Canvas 16:9, light background, dark navy title, teal accent. Header: `Healthcare Operations | Executive Overview` and subtitle `Scheduled encounter performance • INR • Synthetic training data`.
Top KPI cards (5): Total Encounters, Completion Rate, Average Wait (min), Collected Amount (₹), Average Satisfaction.
Middle: monthly trend (line: Total Encounters and Completed Encounters); department comparison (clustered bar: Total vs Completed).
Bottom: status mix (donut), collection trend (line), and a compact insights text box.
Slicers: Date/MonthYear, Region, Department, VisitType, AppointmentStatus. Sync date and department slicers across pages.

### Page 2 — Department Operations
Top cards: Total Encounters, Completion Rate, No-Show Rate, Average Wait, Average Consultation.
Ranked horizontal bar: Department by Total Encounters; combo chart: monthly encounters and completion rate; matrix: Department × Provider with encounters, completion rate, wait, satisfaction. Add conditional formatting to completion and wait.
Drill-through page (or hidden detail page): Department, provider, visit type, status, total, completion, no-show, wait, satisfaction. Enable Keep all filters and add Back button.

### Page 3 — Financial & Payer Analysis
Top cards: Billed Amount, Collected Amount, Operating Cost, Net Contribution, Collection Rate.
Visuals: monthly billed vs collected (line/column), payer comparison (bar: billed, collected), payer type mix (donut), department contribution (bar), and variance table with billed, collected, collection gap, cost, net contribution.
Use claim-date measure with USERELATIONSHIP for claim-date trend; label it clearly as Claim Date, not Encounter Date. Display INR consistently (₹, lakh/crore as appropriate).

### Page 4 — Patient Experience
Top cards: Average Satisfaction, Average Wait, Readmission Rate, Completed Encounters.
Visuals: satisfaction distribution; satisfaction by department and visit type; age-band × visit-type matrix; wait-band distribution; readmission by diagnosis group. Add explanatory text noting satisfaction is only populated for completed encounters.
Slicers: age band, gender, city, visit type, diagnosis group, department.

### Navigation and usability
Add a top navigation strip with buttons/bookmarks for the four pages. Add a Reset Filters bookmark per page (capture cleared slicer state; disable Data on visuals if necessary). Use clear titles, units, meaningful sort order, alt text and accessible contrast. Use report-page tooltips for definitions. Avoid excessive chart clutter.

## 4. Measure definitions and assumptions
All measures are in `Measures.dax`. Core denominators:
- Completion rate = completed / all scheduled encounters.
- No-show and cancellation rates = respective status / all scheduled encounters.
- Average wait and consultation are calculated for completed encounters only, so the KPI reflects delivered service.
- Satisfaction average naturally excludes blank values; satisfaction is available for completed encounters only in this dataset.
- Readmission rate = readmission-flagged encounters / completed encounters. State this definition on the page.
- Collection rate = collected / billed. Financial fields are zero for non-completed statuses in this dataset.
- Net contribution = collected amount minus operating cost. This is a simplified operational contribution measure, not accounting profit.
- Prior period means previous calendar month; prior year uses same period last year.
- Fiscal year follows April–March as supplied by Dim_Date[FiscalYear].
- Average wait across all scheduled encounters can be used as a separate operational metric if explicitly labelled; the supplied primary measure filters to completed only.

## 5. Verified source checks (workbook)
- Fact_Encounters: 18,000 rows; 18,000 unique EncounterID values.
- Dimensions: Patient 5,000; Provider 30; Department 10; Payer 5; Diagnosis 12; Date 1,826.
- All six required fact foreign keys are populated and match their dimension keys.
- DischargeDateKey and ClaimDateKey are blank on 4,003 rows each; retain these blanks.
- Appointment statuses: Completed 13,997; Cancelled 1,638; No-show 1,496; Rescheduled 869.
- Completion rate: 77.76%.
- Total billed: ₹76,946,550; collected: ₹59,828,736.30; operating cost: ₹46,808,703.49.
- Average wait across completed encounters: 32.54 minutes; average consultation: 28.17 minutes; average satisfaction: 4.07/5.
- Highest volume department: General Medicine (2,505 encounters). Lowest completion rate: Oncology (76.7%); highest: Gynecology (79.3%). Department wait averages are tightly grouped around 32–33 minutes; avoid overstating differences.

## 6. Evidence-based insights and recommendations
1. 4,003 of 18,000 scheduled encounters were not completed (cancelled, no-show or rescheduled). Review reminder and rescheduling workflows by department and visit type; distinguish patient no-shows from provider-initiated reschedules before taking action.
2. General Medicine has the highest workload (2,505 encounters), while Oncology has the lowest completion rate (76.7%). Review capacity and appointment slot design in high-volume services, and investigate Oncology's cancellation/no-show/reschedule mix before changing staffing.
3. Collections total ₹59.83M against ₹76.95M billed (77.76% collection rate). Review outstanding balances by payer and claim date, and prioritize payer-specific claim follow-up. This is a descriptive association, not proof of payer-caused delays.

These are descriptive findings from synthetic data; do not present them as causal or as real hospital performance.

## 7. Validation and deployment checklist
- Reconcile fact row count (18,000) before and after relationships.
- Reconcile completed count (13,997), billed (₹76,946,550) and collected (₹59,828,736.30) against source filters.
- Check one-to-many relationships, no bidirectional filters, no accidental many-to-many or ambiguous paths.
- Validate USERELATIONSHIP measures against a table filtered to nonblank ClaimDateKey/DischargeDateKey.
- Test slicers, cross-highlighting, drill-through, navigation and reset bookmarks.
- Capture screenshots of Report, Data and Model views for assignment evidence.
- Save `.pbix` locally. Power BI Service sharing/publishing depends on your account/licence and tenant permissions; if unavailable, include a short deployment plan and screenshots.
