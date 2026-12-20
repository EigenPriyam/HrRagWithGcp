# Retriever eval

- **collection**: hr_eval_c500_o60
- **search_type**: hybrid
- **rerank**: yes
- **top_k**: 12
- **final_k**: 3
- **chunk_size**: 500
- **chunk_overlap**: 60
- **embedding_model**: jina-embeddings-v2-base-en
- **judge_model**: none
- **golden_set**: src_eval\goldens\retriever_goldens.json
- **questions**: 3

## Summary

| metric | overall | conceptual |
|---|---|---|
| hit_rate | 1.000 | 1.000 |
| mrr | 0.778 | 0.778 |
| evidence_recall | 1.000 | 1.000 |

## CON-01 (conceptual)

**Question:** If I don't use up all my vacation this year, can I keep any of it?

**Ideal answer:** Up to 10 unused annual leave days can be carried forward to the next year, and they expire if not used by 31 March.

hit_rate: 1.00 · mrr: 0.33 · evidence_recall: 1.00

### ❌ 1. leave_policy.txt (was #3, rerank score 0.1251)

```text
4. Casual Leave
Employees receive 6 days of casual leave per year for urgent personal matters. A maximum of 3 casual leave days can be taken at a stretch. Casual leave cannot be combined with annual leave. Casual leave uses leave code CL.

5. Public Holidays
The company observes 12 public holidays per year. The holiday list is published on the intranet in December for the following year. Employees may also choose 2 floating holidays from a restricted holiday list.
```

### ❌ 2. leave_policy.txt (was #6, rerank score 0.1144)

```text
6. Leave Encashment
Only annual leave can be encashed, and only at the time of separation. Encashment is calculated on basic salary: (basic salary / 30) x number of unused days. A maximum of 30 days can be encashed. The claim is raised on form FRM-LV-10 under clause LV-6.3.
```

### ✅ 3. leave_policy.txt (was #1, rerank score 0.1009)

```text
2. Annual (Earned) Leave
Every full-time employee is entitled to 24 days of paid annual leave per calendar year. Leave accrues at 2 days per completed month of service. Employees who join mid-year receive leave on a pro-rata basis. Annual leave is recorded with leave code AL.
Up to 10 unused annual leave days can be carried forward to the next year. Carried-forward leave that is not used by 31 March expires.
```

## CON-02 (conceptual)

**Question:** When do I need a doctor's note for being off ill?

**Ideal answer:** A medical certificate is mandatory when sick leave is longer than 2 consecutive working days.

hit_rate: 1.00 · mrr: 1.00 · evidence_recall: 1.00

### ✅ 1. leave_policy.txt (was #2, rerank score 0.2309)

```text
3. Sick Leave
Employees receive 12 days of paid sick leave per year. Sick leave cannot be carried forward and cannot be encashed. The leave code for sick leave is SL.
A medical certificate from a registered practitioner is mandatory if sick leave exceeds 2 consecutive working days. Upload it with form FRM-LV-02.
Employees must inform their manager before 10:00 AM on the first day of absence.
```

### ❌ 2. workplace_health_safety.txt (was #1, rerank score 0.1451)

```text
5. Ergonomics
Employees can request an ergonomic assessment using form FRM-HS-08. Recommended chairs or keyboards are supplied within 15 working days.

6. Work Related Injury Leave
An employee hurt while doing company work receives paid injury leave, leave code WIL, for up to 90 days on a doctor's certificate. It does not reduce sick leave.

7. Pandemic and Illness
Anyone with a contagious illness must stay home. Managers cannot insist on office attendance in that case.
```

### ❌ 3. benefits_and_insurance.txt (was #7, rerank score 0.0851)

```text
5. Annual Health Check-up
Employees aged 35 and above are eligible for a free comprehensive health check-up once a year at a partner diagnostic centre. Employees below 35 get a basic check-up every 2 years.

6. Wellness Allowance
A wellness allowance of 6,000 rupees per year can be claimed for gym membership, yoga or mental health counselling. Receipts are needed. Wellness claims use form FRM-BN-11.
```

## CON-03 (conceptual)

**Question:** How much time off does a new mother get for her first baby?

**Ideal answer:** A new mother with at least 80 days of service gets 26 weeks of paid maternity leave for the first two children.

hit_rate: 1.00 · mrr: 1.00 · evidence_recall: 1.00

### ✅ 1. maternity_paternity_leave.txt (was #3, rerank score 0.4496)

```text
1. Maternity Leave
Female employees who have completed at least 80 days of service are eligible for 26 weeks of paid maternity leave for the first two children. For a third child, maternity leave is 12 weeks. This leave has leave code ML.
Leave may begin up to 8 weeks before the expected date of delivery. Employees must submit a medical certificate and notify HR at least 8 weeks before the planned start date. The notification form is FRM-ML-03.
```

### ❌ 2. maternity_paternity_leave.txt (was #1, rerank score 0.2689)

```text
4. Nursing Breaks and Return to Work
After returning, mothers are entitled to two nursing breaks of 20 minutes each per day until the child is 15 months old.
Employees may request a phased return: 3 days a week in office for the first 4 weeks after maternity leave, without loss of pay.

5. Creche Facility
The company reimburses up to 8,000 rupees per month towards creche expenses for children up to 4 years of age. Receipts must be submitted monthly. Creche claims go on form FRM-CR-06.
```

### ❌ 3. maternity_paternity_leave.txt (was #8, rerank score 0.2674)

```text
2. Paternity Leave
Male employees with at least 6 months of service are entitled to 10 working days of paid paternity leave. It must be taken within 3 months of the child's birth and can be split into two blocks. Paternity leave has leave code PL and is applied for on form FRM-PL-04.
```
