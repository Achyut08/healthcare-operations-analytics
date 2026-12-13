# Data Model (Mermaid)

```mermaid
flowchart TB
    P[Dim_Patient] --> F[Fact_Encounters]
    PR[Dim_Provider] --> F
    D[Dim_Department] --> F
    PY[Dim_Payer] --> F
    DG[Dim_Diagnosis] --> F
    DT[Dim_Date<br/>Active: EncounterDateKey<br/>Inactive: DischargeDateKey, ClaimDateKey] --> F
    SU[Security_User_Department<br/>Disconnected] 
```

All dimension-to-fact relationships are one-to-many and single direction. The Encounter Date relationship is active; Discharge Date and Claim Date are inactive and invoked using `USERELATIONSHIP`.
