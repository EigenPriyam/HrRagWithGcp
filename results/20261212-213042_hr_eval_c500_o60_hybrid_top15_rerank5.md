# Retriever eval

- **collection**: hr_eval_c500_o60
- **search_type**: hybrid
- **rerank**: yes
- **top_k**: 15
- **final_k**: 5
- **chunk_size**: 500
- **chunk_overlap**: 60
- **embedding_model**: jina-embeddings-v2-base-en
- **judge_model**: gpt-4o-mini
- **golden_set**: src_eval\goldens\retriever_goldens.json
- **questions**: 45

## Summary

| metric | overall | conceptual | identifier | mixed |
|---|---|---|---|---|
| hit_rate | 0.956 | 0.867 | 1.000 | 1.000 |
| mrr | 0.862 | 0.619 | 1.000 | 0.967 |
| evidence_recall | 0.944 | 0.867 | 1.000 | 0.967 |
| Contextual Recall | 0.978 | 0.933 | 1.000 | 1.000 |
| Contextual Precision | 0.870 | 0.649 | 1.000 | 0.961 |

---

## ❌ CON-01 (conceptual)

**Input:** If I don't use up all my vacation this year, can I keep any of it?

**Expected output:** Up to 10 unused annual leave days can be carried forward to the next year, and they expire if not used by 31 March.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence perfectly matches the information from node 3 in the retrieval context, confirming the accuracy of the expected output. |
| ❌ FAIL | Contextual Precision | 0.33 | 0.70 | The score is 0.33 because while there is one relevant node that directly addresses the question about carrying forward unused vacation days, the majority of the nodes are irrelevant. Specifically, the first node discusses casual leave and public holidays, which are not related to annual leave, and ranks higher than the relevant node. Additionally, the second node pertains to leave encashment, which also does not answer the question, and ranks above the relevant node as well. This results in a lower score due to the presence of multiple irrelevant nodes ranked higher than the relevant one. |
| info | Hit rate | 1.00 | - | Evidence found at rank 3 of 5. |
| info | MRR | 0.33 | - | First chunk with evidence is at rank 3, so 1/3. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ❌ 1. leave_policy.txt (was #3, rerank score 0.1251)

```text
4. Casual Leave
Employees receive 6 days of casual leave per year for urgent personal matters. A maximum of 3 casual leave days can be taken at a stretch. Casual leave cannot be combined with annual leave. Casual leave uses leave code CL.

5. Public Holidays
The company observes 12 public holidays per year. The holiday list is published on the intranet in December for the following year. Employees may also choose 2 floating holidays from a restricted holiday list.
```

#### ❌ 2. leave_policy.txt (was #5, rerank score 0.1144)

```text
6. Leave Encashment
Only annual leave can be encashed, and only at the time of separation. Encashment is calculated on basic salary: (basic salary / 30) x number of unused days. A maximum of 30 days can be encashed. The claim is raised on form FRM-LV-10 under clause LV-6.3.
```

#### ✅ 3. leave_policy.txt (was #1, rerank score 0.1009)

```text
2. Annual (Earned) Leave
Every full-time employee is entitled to 24 days of paid annual leave per calendar year. Leave accrues at 2 days per completed month of service. Employees who join mid-year receive leave on a pro-rata basis. Annual leave is recorded with leave code AL.
Up to 10 unused annual leave days can be carried forward to the next year. Carried-forward leave that is not used by 31 March expires.
```

#### ❌ 4. code_of_conduct.txt (was #4, rerank score 0.055)

```text
5. Confidentiality
Employees must not disclose confidential business information, source code, customer data or financial results to anyone outside the company. This obligation continues for 2 years after leaving the company. Clause CD-5.3 covers this obligation.

6. Use of Company Assets
Company laptops, email and internet are for business use. Limited personal use is allowed if it does not affect work or break any law. Company systems may be monitored for security purposes.
```

#### ❌ 5. exit_and_resignation.txt (was #9, rerank score 0.0511)

```text
3. Leave During Notice Period
Employees cannot take more than 5 days of leave during the notice period. Leave beyond this is treated as unpaid and extends the last working day.

4. Knowledge Transfer
Employees must hand over work, documents and access to the nominated successor during the notice period. A handover document must be signed off by the manager. The handover document is form FRM-SEP-05.
```

---

## ✅ CON-02 (conceptual)

**Input:** When do I need a doctor's note for being off ill?

**Expected output:** A medical certificate is mandatory when sick leave is longer than 2 consecutive working days.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly aligns with the information provided in the first node of the retrieval context, confirming the requirement for a medical certificate when sick leave exceeds 2 consecutive working days. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the relevant node is ranked first and provides a clear answer regarding the need for a doctor's note, stating that 'A medical certificate from a registered practitioner is mandatory if sick leave exceeds 2 consecutive working days.' The irrelevant nodes, which discuss topics such as ergonomic assessments and health check-ups, are ranked lower, ensuring that the relevant information is prioritized. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. leave_policy.txt (was #2, rerank score 0.2282)

```text
3. Sick Leave
Employees receive 12 days of paid sick leave per year. Sick leave cannot be carried forward and cannot be encashed. The leave code for sick leave is SL.
A medical certificate from a registered practitioner is mandatory if sick leave exceeds 2 consecutive working days. Upload it with form FRM-LV-02.
Employees must inform their manager before 10:00 AM on the first day of absence.
```

#### ❌ 2. workplace_health_safety.txt (was #1, rerank score 0.1441)

```text
5. Ergonomics
Employees can request an ergonomic assessment using form FRM-HS-08. Recommended chairs or keyboards are supplied within 15 working days.

6. Work Related Injury Leave
An employee hurt while doing company work receives paid injury leave, leave code WIL, for up to 90 days on a doctor's certificate. It does not reduce sick leave.

7. Pandemic and Illness
Anyone with a contagious illness must stay home. Managers cannot insist on office attendance in that case.
```

#### ❌ 3. benefits_and_insurance.txt (was #4, rerank score 0.0851)

```text
5. Annual Health Check-up
Employees aged 35 and above are eligible for a free comprehensive health check-up once a year at a partner diagnostic centre. Employees below 35 get a basic check-up every 2 years.

6. Wellness Allowance
A wellness allowance of 6,000 rupees per year can be claimed for gym membership, yoga or mental health counselling. Receipts are needed. Wellness claims use form FRM-BN-11.
```

#### ❌ 4. attendance_timekeeping.txt (was #5, rerank score 0.0716)

```text
8. Exceptions
Employees with medical or caregiving needs can request flexible start times between 7:30 AM and 11:00 AM using form FRM-AT-09. Approval is valid for 6 months and then reviewed.
```

#### ❌ 5. benefits_and_insurance.txt (was #14, rerank score 0.0542)

```text
2. Cashless Hospitalisation
Cashless treatment is available at network hospitals. The insurance card is sent to the registered email within 15 days of joining. For non-network hospitals, claims must be filed within 30 days of discharge. Reimbursement claims use form FRM-BN-05.
```

---

## ✅ CON-03 (conceptual)

**Input:** How much time off does a new mother get for her first baby?

**Expected output:** A new mother with at least 80 days of service gets 26 weeks of paid maternity leave for the first two children.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the expected output directly aligns with the information provided in the first node of the retrieval context, confirming the eligibility criteria for maternity leave. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the relevant node (first node) provides a clear and direct answer regarding the time off for a new mother, stating that 'Female employees who have completed at least 80 days of service are eligible for 26 weeks of paid maternity leave for the first two children.' The irrelevant nodes, ranked lower, discuss topics such as nursing breaks, paternity leave, adoption leave, and maternity expenses, which do not address the question about maternity leave duration, ensuring that they are appropriately ranked lower. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. maternity_paternity_leave.txt (was #3, rerank score 0.4501)

```text
1. Maternity Leave
Female employees who have completed at least 80 days of service are eligible for 26 weeks of paid maternity leave for the first two children. For a third child, maternity leave is 12 weeks. This leave has leave code ML.
Leave may begin up to 8 weeks before the expected date of delivery. Employees must submit a medical certificate and notify HR at least 8 weeks before the planned start date. The notification form is FRM-ML-03.
```

#### ❌ 2. maternity_paternity_leave.txt (was #1, rerank score 0.2697)

```text
4. Nursing Breaks and Return to Work
After returning, mothers are entitled to two nursing breaks of 20 minutes each per day until the child is 15 months old.
Employees may request a phased return: 3 days a week in office for the first 4 weeks after maternity leave, without loss of pay.

5. Creche Facility
The company reimburses up to 8,000 rupees per month towards creche expenses for children up to 4 years of age. Receipts must be submitted monthly. Creche claims go on form FRM-CR-06.
```

#### ❌ 3. maternity_paternity_leave.txt (was #7, rerank score 0.2674)

```text
2. Paternity Leave
Male employees with at least 6 months of service are entitled to 10 working days of paid paternity leave. It must be taken within 3 months of the child's birth and can be split into two blocks. Paternity leave has leave code PL and is applied for on form FRM-PL-04.
```

#### ❌ 4. maternity_paternity_leave.txt (was #6, rerank score 0.2134)

```text
3. Adoption Leave
Employees adopting a child below 3 years of age are entitled to 12 weeks of paid adoption leave, regardless of gender, starting from the date the child is handed over. Adoption leave has leave code ADL, form FRM-AD-05.
```

#### ❌ 5. benefits_and_insurance.txt (was #10, rerank score 0.1375)

```text
Pre-existing conditions are covered from day one. Maternity expenses are covered up to 75,000 rupees for normal delivery and 1,00,000 rupees for caesarean delivery.
```

---

## ✅ CON-04 (conceptual)

**Input:** How many days a week am I expected to show up at my desk?

**Expected output:** Employees are expected to work from the office at least 3 days per week, with Tuesday, Wednesday and Thursday as anchor days.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly reflects the information provided in the first node in retrieval context, confirming the expectation for employees to work from the office. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node provides a clear and direct answer to the question, stating that 'Employees are expected to work from the office at least 3 days per week.' This relevance is not diminished by the subsequent nodes, which are ranked lower and discuss unrelated topics such as hybrid work eligibility, nursing breaks, working locations, and ergonomics. Their lack of relevance ensures that the first node stands out as the only pertinent source, justifying the perfect score. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. remote_work_policy.txt (was #1, rerank score 0.2539)

```text
Policy Category: Work Arrangements
Policy Title: Hybrid and Remote Work Policy (HR-WA-003)
Effective Date: 1 March 2026

1. Hybrid Model
Acme Technologies follows a hybrid model. Employees are expected to work from the office at least 3 days per week. Tuesday, Wednesday and Thursday are the anchor days when all team members should be in the office. This is clause WA-1.2.
```

#### ❌ 2. remote_work_policy.txt (was #10, rerank score 0.2108)

```text
2. Eligibility
Employees who have completed their probation period are eligible for hybrid work. Employees on probation must work from the office 5 days a week, unless their manager approves an exception in writing.
Roles that need physical presence, such as facilities, reception and hardware lab staff, are not eligible for remote work.
```

#### ❌ 3. maternity_paternity_leave.txt (was #13, rerank score 0.133)

```text
4. Nursing Breaks and Return to Work
After returning, mothers are entitled to two nursing breaks of 20 minutes each per day until the child is 15 months old.
Employees may request a phased return: 3 days a week in office for the first 4 weeks after maternity leave, without loss of pay.

5. Creche Facility
The company reimburses up to 8,000 rupees per month towards creche expenses for children up to 4 years of age. Receipts must be submitted monthly. Creche claims go on form FRM-CR-06.
```

#### ❌ 4. remote_work_policy.txt (was #11, rerank score 0.0901)

```text
4. Work From Anywhere
Employees may work from a location other than their home city for up to 20 working days per year, with manager approval. Working from another country is not allowed under this policy because of tax and legal compliance. Work from anywhere days are requested on form FRM-RW-05 with attendance code WFA.
```

#### ❌ 5. workplace_health_safety.txt (was #7, rerank score 0.0876)

```text
5. Ergonomics
Employees can request an ergonomic assessment using form FRM-HS-08. Recommended chairs or keyboards are supplied within 15 working days.

6. Work Related Injury Leave
An employee hurt while doing company work receives paid injury leave, leave code WIL, for up to 90 days on a doctor's certificate. It does not reduce sick leave.

7. Pandemic and Illness
Anyone with a contagious illness must stay home. Managers cannot insist on office attendance in that case.
```

---

## ✅ CON-05 (conceptual)

**Input:** A supplier sent me an expensive present. Am I allowed to keep it?

**Expected output:** Gifts worth more than 2,500 rupees from vendors or clients may not be accepted and must be reported to the Compliance team within 7 days.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly aligns with the first node in retrieval context, clearly stating the policy on accepting gifts and the reporting requirement. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node directly addresses the question about keeping an expensive present, stating that 'Employees may not accept gifts worth more than 2,500 rupees from vendors or clients.' This clear relevance ensures it ranks highest. The subsequent nodes, while informative, are irrelevant to the question, discussing topics like approval limits for purchases and invoices, which is why they are ranked lower. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. code_of_conduct.txt (was #2, rerank score 0.4756)

```text
4. Gifts and Hospitality
Employees may not accept gifts worth more than 2,500 rupees from vendors or clients. Any gift above this limit must be reported to the Compliance team within 7 days. Cash or cash equivalents must never be accepted. Gifts are declared on form FRM-GFT-02 under clause CD-4.2.
```

#### ❌ 2. procurement_policy.txt (was #9, rerank score 0.1624)

```text
3. Approval Limits
- Up to 50,000 rupees: department manager.
- 50,001 to 5,00,000 rupees: department head.
- Above 5,00,000 rupees: Chief Financial Officer.

4. Quotations
Purchases above 1,00,000 rupees need at least three quotations. A single source purchase needs a justification on form PR-SS-02.

5. Vendor Onboarding
New vendors submit tax registration, bank proof and a signed code of conduct on form VND-01. Onboarding takes 7 working days.
```

#### ❌ 3. procurement_policy.txt (was #5, rerank score 0.1294)

```text
6. Invoices
Vendors send invoices to ap@acme-example.com quoting the PO number. Payment terms are 45 days from a valid invoice.

7. Receiving Goods
The requester confirms delivery by raising a goods receipt note, code GRN, within 3 working days.

8. Splitting Orders
Splitting one purchase into several to stay under an approval limit is prohibited.

9. Vendor Review
Critical vendors are reviewed every year for performance, security and financial health.
```

#### ❌ 4. expense_reimbursement.txt (was #3, rerank score 0.0967)

```text
8. Claim Submission
Expense claims must be submitted within 30 days of the expense through the Expense portal, with original receipts for any item above 500 rupees. Late claims beyond 60 days will not be reimbursed. The expense claim form is FRM-EXP-12.

9. Reimbursement Timeline
Approved claims are paid within 10 working days, along with the next payroll or as a separate transfer.
```

#### ❌ 5. code_of_conduct.txt (was #1, rerank score 0.0927)

```text
3. Conflict of Interest
Employees must disclose any outside business interest, directorship or financial stake in a supplier, competitor or customer to HR within 15 days. The disclosure form is FRM-COI-01. Working for a competitor, even part-time, is not permitted.
```

---

## ❌ CON-06 (conceptual)

**Input:** Someone at work keeps making unwanted sexual comments to me. How long do I have to report it?

**Expected output:** A written complaint must reach the Internal Committee within 3 months of the incident, and this can be extended by another 3 months for valid reasons.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence clearly aligns with the information in node 5 regarding the timeline for submitting a complaint to the Internal Committee, demonstrating a perfect match. |
| ❌ FAIL | Contextual Precision | 0.45 | 0.70 | The score is 0.45 because while there are relevant nodes that provide specific information about reporting time frames and definitions of sexual harassment, there are also several irrelevant nodes that do not address the user's query. For instance, the first node ranks 1st but states that it does not specify the time frame for reporting, which detracts from its relevance. In contrast, the second node ranks 2nd and clearly states that inquiries must be completed within 90 days, making it more pertinent. Additionally, the fourth node ranks 4th and discusses retaliation without addressing the reporting time frame, further lowering the score. |
| info | Hit rate | 0.00 | - | None of the 5 chunks contains an evidence sentence. |
| info | MRR | 0.00 | - | No chunk with evidence was retrieved. |
| info | Evidence recall | 0.00 | - | 0 of 2 evidence sentence(s) retrieved. Missing: "A written complaint can be sent to ic@acme-example.com or handed to any IC member within 3 months of the incident." / "The IC can extend this by another 3 months if there are valid reasons." |

### Retrieved chunks

#### ❌ 1. grievance_redressal.txt (was #9, rerank score 0.3225)

```text
2. Informal Resolution
Employees are encouraged to first raise the concern directly with the person involved or with their reporting manager. The manager should respond within 5 working days.

3. Formal Grievance - Level 1
If the informal route does not work, the employee files form FRM-GR-01 with the HR Business Partner. The HR Business Partner acknowledges it within 2 working days and resolves it within 10 working days. Clause GR-3.1 requires the filing to happen within 30 days of the event.
```

#### ❌ 2. anti_harassment_policy.txt (was #3, rerank score 0.2465)

```text
5. Inquiry Process
- The IC acknowledges the complaint within 3 working days.
- The respondent gets a copy and 10 working days to reply.
- The inquiry must be completed within 90 days. This limit is clause POSH-5.3.
- The IC submits its report within 10 days of completing the inquiry.
- The employer must act on the recommendations within 60 days.
```

#### ❌ 3. employee_data_privacy.txt (was #10, rerank score 0.2451)

```text
7. Breach Notification
Anyone who suspects personal data has been exposed must report it to privacy@acme-example.com within 4 hours of noticing it. The Data Protection Officer informs affected employees within 72 hours.

8. Monitoring
CCTV footage is stored for 30 days. System logs are stored for 180 days. Personal messaging apps on personal phones are never monitored.
```

#### ❌ 4. grievance_redressal.txt (was #1, rerank score 0.2408)

```text
6. Protection Against Retaliation
Nobody may be treated worse for raising a concern honestly. Clause GR-6.2 treats retaliation as serious misconduct.

7. Anonymous Concerns
Anonymous concerns can be raised on the SpeakUp portal. Each one gets a tracking number beginning with SPK so that the person can follow progress without revealing who they are.

8. Records
Grievance files are kept for 5 years and are visible only to the HR team handling the case.
```

#### ❌ 5. anti_harassment_policy.txt (was #5, rerank score 0.2295)

```text
2. What Counts as Sexual Harassment
It includes unwelcome physical contact, demands or requests for sexual favours, sexually coloured remarks, showing pornography, and any other unwelcome physical, verbal or non-verbal conduct of a sexual nature, including messages and calls.
```

---

## ✅ CON-07 (conceptual)

**Input:** On what day does my pay reach my bank account?

**Expected output:** Salaries are credited on the last working day of each month, or the previous working day if that is a bank holiday.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly matches the information provided in the first node of the retrieval context, confirming its accuracy and relevance. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node directly answers the question about when pay reaches the bank account, stating that 'Salaries are credited on the last working day of each month.' The subsequent nodes, ranked lower, discuss topics unrelated to salary payments, such as full and final settlements, vendor invoices, new employee orientation, and variable pay, which do not contribute to answering the query. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. compensation_and_payroll.txt (was #1, rerank score 0.2628)

```text
2. Pay Cycle
Salaries are credited on the last working day of each month. If the last day is a bank holiday, salary is credited on the previous working day. Payslips are available on the HR portal by the 3rd of the next month. A payslip correction is requested on form FRM-PAY-01.
```

#### ❌ 2. exit_and_resignation.txt (was #10, rerank score 0.2043)

```text
7. Full and Final Settlement
Full and final settlement includes salary until the last working day, leave encashment, and gratuity if eligible, less any recoveries. It is paid within 45 days of the last working day. The settlement statement is form FNF-09.

8. Documents Issued
Relieving letter and experience letter are issued within 7 working days after the clearance is complete. The relieving letter is withheld if the employee has not served the notice period or has unreturned assets.
```

#### ❌ 3. procurement_policy.txt (was #4, rerank score 0.0981)

```text
6. Invoices
Vendors send invoices to ap@acme-example.com quoting the PO number. Payment terms are 45 days from a valid invoice.

7. Receiving Goods
The requester confirms delivery by raising a goods receipt note, code GRN, within 3 working days.

8. Splitting Orders
Splitting one purchase into several to stay under an approval limit is prohibited.

9. Vendor Review
Critical vendors are reviewed every year for performance, security and financial health.
```

#### ❌ 4. onboarding_and_probation.txt (was #11, rerank score 0.0737)

```text
2. First Day
New employees report to HR at 9:30 AM. They receive a laptop, access card and email account on day one. The baseline access bundle is BND-01. A buddy from the team is assigned for the first 90 days.

3. Orientation Programme
The 3-day induction covers company values, security awareness, POSH training and tools. Mandatory compliance e-learning modules must be completed within 30 days. The mandatory modules are LMS-SEC101 and LMS-POSH101.
```

#### ❌ 5. compensation_and_payroll.txt (was #14, rerank score 0.061)

```text
4. Variable Pay and Bonus
Eligible employees receive an annual performance bonus of up to 10 percent of fixed pay, paid in June. The bonus appears on the payslip as pay code APB. The bonus depends on both company and individual performance. Employees on a notice period at the time of payout are not eligible.
```

---

## ❌ CON-08 (conceptual)

**Input:** What happens if my work is judged to be below par?

**Expected output:** Employees rated 2 or below are placed on a 60 day Performance Improvement Plan with bi-weekly check-ins. If goals are not met it may be extended by 30 days or employment may be terminated.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the expected output directly aligns with the information provided in the first node of the retrieval context, clearly outlining the Performance Improvement Plan process for employees rated 2 or below. |
| ❌ FAIL | Contextual Precision | 0.20 | 0.70 | The score is 0.20 because the relevant node, which is ranked 5th, provides a clear answer regarding consequences for below-par work, stating that 'Employees rated 2 or below are placed on a Performance Improvement Plan (PIP) of 60 days.' However, the first four nodes are irrelevant as they discuss topics unrelated to performance ratings or consequences, which lowers the overall score since they are ranked higher than the relevant node. |
| info | Hit rate | 1.00 | - | Evidence found at rank 5 of 5. |
| info | MRR | 0.20 | - | First chunk with evidence is at rank 5, so 1/5. |
| info | Evidence recall | 1.00 | - | 2 of 2 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ❌ 1. performance_review.txt (was #9, rerank score 0.3775)

```text
6. Appeals
An employee who disagrees with the rating can appeal to the HR Business Partner within 10 working days of receiving it. A review panel gives a final decision within 15 working days. Appeals are filed on form FRM-PF-09.

7. Recognition
Quarterly "Star Performer" awards carry a 10,000 rupee voucher. An annual "Impact Award" carries 50,000 rupees.
```

#### ❌ 2. grievance_redressal.txt (was #5, rerank score 0.3504)

```text
4. Escalation - Level 2
An employee who is not satisfied with the Level 1 outcome can escalate using form FRM-GR-02 within 7 working days. The Grievance Committee, chaired by the department head, gives a decision within 15 working days.

5. Final Appeal - Level 3
The final appeal goes to the Chief People Officer using form FRM-GR-03. The decision, given within 21 working days, is binding.
```

#### ❌ 3. performance_review.txt (was #2, rerank score 0.1348)

```text
3. Rating Scale
- 5 - Outstanding
- 4 - Exceeds Expectations
- 3 - Meets Expectations
- 2 - Needs Improvement
- 1 - Unsatisfactory
Ratings are calibrated by a department panel so that no more than 10 percent of employees receive a rating of 5. This cap is clause PF-3.4.
```

#### ❌ 4. anti_harassment_policy.txt (was #7, rerank score 0.1277)

```text
8. Outcomes
If the allegation is proven, actions include a written apology, warning, withholding of promotion or increment, suspension, or termination. A deliberately false complaint can also lead to action. See clause POSH-8.2.

9. Training
All employees must complete the POSH awareness training within 30 days of joining, and a refresher every year.
```

#### ✅ 5. performance_review.txt (was #11, rerank score 0.1097)

```text
5. Performance Improvement Plan
Employees rated 2 or below are placed on a Performance Improvement Plan (PIP) of 60 days with clear goals and bi-weekly check-ins. If the goals are met, the PIP is closed. If not, it may be extended once by 30 days or the employment may be terminated. The plan is documented on form FRM-PF-07.
```

---

## ❌ CON-09 (conceptual)

**Input:** How long after quitting will I get the money the company still owes me?

**Expected output:** Full and final settlement is paid within 45 days of the last working day.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence in the expected output directly aligns with the information provided in node 2 of the retrieval context, confirming the payment timeline. |
| ❌ FAIL | Contextual Precision | 0.50 | 0.70 | The score is 0.50 because while the second node provides a direct answer to the question about final settlement payments, the first node ranks higher despite being irrelevant, as it discusses relocation allowances. This misplacement of the first node lowers the score, as it indicates that irrelevant nodes are not sufficiently ranked lower than the relevant one. |
| info | Hit rate | 1.00 | - | Evidence found at rank 2 of 5. |
| info | MRR | 0.50 | - | First chunk with evidence is at rank 2, so 1/2. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ❌ 1. relocation_transfer.txt (was #1, rerank score 0.2644)

```text
7. Repayment
If the employee resigns within 12 months of a company paid relocation, the settling-in allowance and moving costs are recovered pro-rata from the final settlement.

8. Family Support
The company helps with school admission enquiries and offers a 2 session orientation about the new city.
```

#### ✅ 2. exit_and_resignation.txt (was #6, rerank score 0.1561)

```text
7. Full and Final Settlement
Full and final settlement includes salary until the last working day, leave encashment, and gratuity if eligible, less any recoveries. It is paid within 45 days of the last working day. The settlement statement is form FNF-09.

8. Documents Issued
Relieving letter and experience letter are issued within 7 working days after the clearance is complete. The relieving letter is withheld if the employee has not served the notice period or has unreturned assets.
```

#### ❌ 3. code_of_conduct.txt (was #4, rerank score 0.148)

```text
5. Confidentiality
Employees must not disclose confidential business information, source code, customer data or financial results to anyone outside the company. This obligation continues for 2 years after leaving the company. Clause CD-5.3 covers this obligation.

6. Use of Company Assets
Company laptops, email and internet are for business use. Limited personal use is allowed if it does not affect work or break any law. Company systems may be monitored for security purposes.
```

#### ❌ 4. international_assignment.txt (was #3, rerank score 0.0995)

```text
6. Tax
Tax equalisation under clause MB-6.2 ensures that the employee pays no more tax than they would have paid at home.

7. Return
Repatriation planning starts 6 months before the assignment ends. The company pays the return flight and moving of up to 500 kilograms of personal goods.

8. Service Commitment
Long term assignees agree to stay with the company for 12 months after returning.
```

#### ❌ 5. employee_data_privacy.txt (was #9, rerank score 0.0914)

```text
5. Retention
Payroll records are kept for 8 years after exit. Unsuccessful candidate applications are deleted after 6 months. Medical records are kept for 3 years after exit.

6. Sharing With Third Parties
Data is shared with insurers, the payroll processor and background verification agencies only under a signed data processing agreement.
```

---

## ✅ CON-10 (conceptual)

**Input:** Is there money available for courses and professional books?

**Expected output:** Every employee has an annual learning budget of 40,000 rupees for courses, certifications, books and conferences, and unused money does not carry forward.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly reflects the information provided in the first node of the retrieval context, confirming the details about the annual learning budget and its non-carry forward policy. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node provides a clear and direct answer regarding the availability of money for courses and professional books, stating that 'Every employee has an annual learning budget of 40,000 rupees for courses, certifications, books and conferences related to their role.' This relevant information is ranked highest, while the subsequent nodes, which discuss unrelated topics such as higher education sponsorship, certification support, conferences, and employee benefits, are ranked lower. Their lack of relevance to the specific question about funding for courses and professional books justifies their lower ranking. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. learning_and_development.txt (was #1, rerank score 0.2942)

```text
Policy Category: Learning
Policy Title: Learning and Development Policy (HR-LD-012)
Effective Date: 1 April 2026

1. Learning Budget
Every employee has an annual learning budget of 40,000 rupees for courses, certifications, books and conferences related to their role. Unused budget does not carry forward. Spend from it is claimed on form FRM-LD-01.
```

#### ❌ 2. learning_and_development.txt (was #7, rerank score 0.1128)

```text
5. Higher Education Sponsorship
Confirmed employees with at least 2 years of service and a rating of 4 or above can apply for up to 50 percent sponsorship, to a maximum of 2,00,000 rupees, for part-time degree programmes relevant to the business. A service bond of 24 months applies after completion. Applications use form FRM-LD-06, and the bond is covered by clause LD-5.4.
```

#### ❌ 3. learning_and_development.txt (was #3, rerank score 0.0876)

```text
4. Certification Support
The company pays the exam fee for approved certifications, such as cloud, project management and security certifications. If the employee passes, the fee is paid in full. If the employee fails, the company pays for one re-attempt only. Certification approval uses form FRM-LD-03.
Employees who leave within 12 months of receiving certification sponsorship above 20,000 rupees must repay the amount pro-rata.
```

#### ❌ 4. learning_and_development.txt (was #4, rerank score 0.0827)

```text
6. Conferences and Events
Employees can attend one external conference per year with manager approval. Travel and registration are charged against the learning budget. Employees must share learnings in a team session within 2 weeks of returning.

7. Mentoring Programme
Employees can join the 6-month mentoring programme as mentor or mentee. Matching is done every April and October. Sign up with form FRM-LD-08.
```

#### ❌ 5. benefits_and_insurance.txt (was #9, rerank score 0.0804)

```text
7. Employee Assistance Programme
A free and confidential counselling helpline is available 24x7 for employees and their families, with up to 6 counselling sessions per person per year.

8. Meal Benefits
Subsidised meals are provided in the office cafeteria. Employees pay 40 rupees for lunch, and the company pays the rest. Tea, coffee and fruit are free.
```

---

## ✅ CON-11 (conceptual)

**Input:** I think someone's private information may have leaked. How fast do I have to tell someone?

**Expected output:** A suspected personal data exposure must be reported to privacy@acme-example.com within 4 hours of noticing it.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly aligns with the information in the first node in retrieval context, confirming the requirement to report suspected personal data exposure. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the relevant node ranks first and provides a clear answer to the question about reporting timelines, stating that 'Anyone who suspects personal data has been exposed must report it to privacy@acme-example.com within 4 hours of noticing it.' The irrelevant nodes, which rank lower, do not address the reporting timelines and instead focus on unrelated topics such as severity levels of breaches and confidentiality obligations. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. employee_data_privacy.txt (was #1, rerank score 0.627)

```text
7. Breach Notification
Anyone who suspects personal data has been exposed must report it to privacy@acme-example.com within 4 hours of noticing it. The Data Protection Officer informs affected employees within 72 hours.

8. Monitoring
CCTV footage is stored for 30 days. System logs are stored for 180 days. Personal messaging apps on personal phones are never monitored.
```

#### ❌ 2. security_incident_response.txt (was #5, rerank score 0.2705)

```text
3. Severity Levels
- SEV-1: active breach or customer data exposed. Response starts within 15 minutes and leadership is told within 1 hour.
- SEV-2: confirmed compromise of one system or account. Response starts within 1 hour.
- SEV-3: suspicious activity without confirmed harm. Response within 8 hours.
- SEV-4: policy violation with no security impact. Reviewed within 5 working days.
```

#### ❌ 3. code_of_conduct.txt (was #3, rerank score 0.2282)

```text
5. Confidentiality
Employees must not disclose confidential business information, source code, customer data or financial results to anyone outside the company. This obligation continues for 2 years after leaving the company. Clause CD-5.3 covers this obligation.

6. Use of Company Assets
Company laptops, email and internet are for business use. Limited personal use is allowed if it does not affect work or break any law. Company systems may be monitored for security purposes.
```

#### ❌ 4. code_of_conduct.txt (was #7, rerank score 0.1907)

```text
3. Conflict of Interest
Employees must disclose any outside business interest, directorship or financial stake in a supplier, competitor or customer to HR within 15 days. The disclosure form is FRM-COI-01. Working for a competitor, even part-time, is not permitted.
```

#### ❌ 5. employee_data_privacy.txt (was #9, rerank score 0.179)

```text
3. Who Can See It
Managers see job related information only. Health and bank details are restricted to the HR operations and payroll teams under clause DP-3.1.

4. Your Rights
Employees can see their records, ask for corrections, and ask for a copy of their data. Requests are made on form FRM-DP-01 and are answered within 30 days.
```

---

## ❌ CON-12 (conceptual)

**Input:** What should I do with my computer if I suspect it has been hacked?

**Expected output:** Disconnect the affected machine from the network but do not switch it off, because memory holds evidence.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence perfectly aligns with the 4th node in the retrieval context, confirming its relevance and accuracy. |
| ❌ FAIL | Contextual Precision | 0.25 | 0.70 | The score is 0.25 because while there is one relevant node that provides crucial actions to take when a computer is suspected of being hacked, the other nodes are ranked higher despite being irrelevant. Specifically, the first three nodes discuss breach notification, severity levels, and definitions of incidents, which do not address the user's query. This leads to a lower score as the relevant node is not prioritized over the irrelevant ones. |
| info | Hit rate | 1.00 | - | Evidence found at rank 4 of 5. |
| info | MRR | 0.25 | - | First chunk with evidence is at rank 4, so 1/4. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ❌ 1. employee_data_privacy.txt (was #1, rerank score 0.3648)

```text
7. Breach Notification
Anyone who suspects personal data has been exposed must report it to privacy@acme-example.com within 4 hours of noticing it. The Data Protection Officer informs affected employees within 72 hours.

8. Monitoring
CCTV footage is stored for 30 days. System logs are stored for 180 days. Personal messaging apps on personal phones are never monitored.
```

#### ❌ 2. security_incident_response.txt (was #5, rerank score 0.2227)

```text
3. Severity Levels
- SEV-1: active breach or customer data exposed. Response starts within 15 minutes and leadership is told within 1 hour.
- SEV-2: confirmed compromise of one system or account. Response starts within 1 hour.
- SEV-3: suspicious activity without confirmed harm. Response within 8 hours.
- SEV-4: policy violation with no security impact. Reviewed within 5 working days.
```

#### ❌ 3. security_incident_response.txt (was #4, rerank score 0.2214)

```text
Category: IT Security
Document Title: Information Security Incident Response (SEC-IR-201)

1. What Is an Incident
Phishing clicks, malware alerts, lost devices, leaked passwords and unexpected access to data are all incidents.

2. How to Report
Email soc@acme-example.com or call the security hotline on extension 9111. Use the Report Phish button for suspicious mail.
```

#### ✅ 4. security_incident_response.txt (was #9, rerank score 0.1956)

```text
4. Containment
Disconnect the affected machine from the network but do not switch it off, because memory holds evidence.

5. Roles
The Incident Commander runs the response. The Scribe keeps the timeline. The Communications Lead is the only person who speaks to customers.

6. Review
A blameless post-incident review is written within 5 working days for SEV-1 and SEV-2, using template SEC-TPL-07.
```

#### ❌ 5. security_incident_response.txt (was #2, rerank score 0.1603)

```text
7. Password Rules
Passwords must be at least 14 characters. They are changed only when compromise is suspected, not on a fixed schedule.

8. Training
Security awareness training is repeated every 12 months, and simulated phishing tests run every quarter.
```

---

## ❌ CON-13 (conceptual)

**Input:** Do students doing a summer placement get any paid days off?

**Expected output:** Interns get 1 day of paid leave for each completed month, which lapses at the end of the internship and is never encashed.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ❌ FAIL | Contextual Recall | 0.00 | 0.70 | The score is 0.00 because the sentence about interns getting paid leave is not found in any node in the retrieval context, which only discusses annual leave for full-time employees. |
| ❌ FAIL | Contextual Precision | 0.00 | 0.70 | The score is 0.00 because all nodes in the retrieval contexts are irrelevant to the question about paid days off for summer placements. For instance, the first node discusses overtime and compensatory off, which is unrelated to the query, and ranks first. The subsequent nodes continue this trend, with the second node mentioning stipends and notice periods, the third node focusing on unpaid leave, the fourth node discussing annual leave for full-time employees, and the fifth node addressing employee transfers. None of these nodes provide relevant information, leading to a score of 0.00. |
| info | Hit rate | 0.00 | - | None of the 5 chunks contains an evidence sentence. |
| info | MRR | 0.00 | - | No chunk with evidence was retrieved. |
| info | Evidence recall | 0.00 | - | 0 of 2 evidence sentence(s) retrieved. Missing: "Interns get 1 day of paid leave for each completed month, recorded with leave code IL." / "Unused intern leave lapses at the end of the internship and is never encashed." |

### Retrieved chunks

#### ❌ 1. compensation_and_payroll.txt (was #11, rerank score 0.1268)

```text
5. Overtime and Compensatory Off
Employees in grades L1 to L3 who work on a weekly off or public holiday receive a compensatory off, to be availed within 60 days. Overtime is not paid in cash. Employees at L4 and above are not eligible for compensatory off. Comp off uses leave code CO and form FRM-CO-04.

6. Provident Fund
The company and employee each contribute 12 percent of basic salary to the Provident Fund. Employees can opt for additional voluntary contributions.
```

#### ❌ 2. contractor_intern_policy.txt (was #7, rerank score 0.0815)

```text
5. Stipend
Interns receive a monthly stipend of 25,000 rupees for undergraduate roles and 40,000 rupees for postgraduate roles, paid on the 7th of the following month.

6. Notice
Either side can end an internship with 7 days of notice. Contractor engagements end according to the statement of work, form FRM-CW-11.

7. Benefits
Interns are covered by personal accident insurance only. Contractors receive no company insurance, meal subsidy or learning budget.
```

#### ❌ 3. leave_policy.txt (was #14, rerank score 0.0759)

```text
7. Unpaid Leave
Leave without pay may be granted for up to 90 days in the entire career with the company, for reasons such as higher studies or a family emergency. It requires approval from the department head and HR. Apply using form FRM-LV-07; the payroll code is LWP.

8. How to Apply
All leave requests must be submitted through the HR portal under "My Leave". Approval or rejection is communicated within 2 working days.
```

#### ❌ 4. leave_policy.txt (was #3, rerank score 0.061)

```text
2. Annual (Earned) Leave
Every full-time employee is entitled to 24 days of paid annual leave per calendar year. Leave accrues at 2 days per completed month of service. Employees who join mid-year receive leave on a pro-rata basis. Annual leave is recorded with leave code AL.
Up to 10 unused annual leave days can be carried forward to the next year. Carried-forward leave that is not used by 31 March expires.
```

#### ❌ 5. relocation_transfer.txt (was #13, rerank score 0.0518)

```text
5. Employee Requested Transfer
An employee must have spent 18 months at the current location and hold a rating of at least 3. The request is raised on form FRM-MB-02. No relocation package is paid for a transfer the employee asked for.

6. Relocation Leave
A company initiated transfer comes with 4 working days of paid relocation leave, leave code RL, which does not reduce annual leave.
```

---

## ❌ CON-14 (conceptual)

**Input:** How do we make sure a new version does not break things for everyone at once when it goes live?

**Expected output:** Releases go to 5 percent of users first, and the rollout continues only if the error rate stays below 1 percent for 30 minutes.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence is directly quoted from the 5th node in the retrieval context, ensuring perfect alignment with the expected output. |
| ❌ FAIL | Contextual Precision | 0.50 | 0.70 | The score is 0.50 because while the second node provides a relevant strategy for managing software releases, the other nodes do not address the topic effectively. Specifically, the first node ranks first but states, 'The first document does not mention anything about release strategies or error rates,' making it irrelevant. The second node, however, directly answers the question, which is why it is ranked higher. The remaining nodes also fail to provide relevant information, discussing unrelated topics such as testing, access management, and meeting logistics. |
| info | Hit rate | 1.00 | - | Evidence found at rank 2 of 5. |
| info | MRR | 0.50 | - | First chunk with evidence is at rank 2, so 1/2. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ❌ 1. software_release_process.txt (was #1, rerank score 0.1128)

```text
Category: Engineering
Document Title: Software Release and Change Management (ENG-REL-501)

1. Release Calendar
Regular releases go out every second Tuesday. A code freeze starts 2 days before each release.

2. Change Types
- CHG-STD: standard, pre-approved, low risk change.
- CHG-NRM: normal change, reviewed by the Change Advisory Board on Mondays.
- CHG-EMG: emergency change to fix a live outage, approved by the on-call engineering manager and reviewed afterwards.
```

#### ✅ 2. software_release_process.txt (was #4, rerank score 0.1052)

```text
3. Code Review
Every pull request needs at least two approvals, and the author cannot approve their own work.

4. Testing Gates
Unit test coverage must be at least 80 percent. Integration tests and a security scan must pass before deployment.

5. Deployment
Releases go to 5 percent of users first. If the error rate stays below 1 percent for 30 minutes, the rollout continues.

6. Rollback
Any engineer may roll back without asking for permission. The runbook is ENG-RB-09.
```

#### ❌ 3. software_release_process.txt (was #6, rerank score 0.0737)

```text
7. Freeze Periods
No normal changes are deployed between 20 December and 2 January.

8. Documentation
Release notes are published within 1 working day.

9. Feature Flags
Flags older than 90 days must be removed.
```

#### ❌ 4. access_management.txt (was #8, rerank score 0.0619)

```text
6. Joiners, Movers and Leavers
Joiners receive the baseline bundle BND-01 with mail, chat and the intranet. When someone changes team, old access is removed within 7 days. Leaver accounts are disabled at 6:00 PM on the last working day.

7. Shared Accounts
Shared accounts are not allowed. Service accounts must have a named owner and their secrets are stored in the vault.

8. Remote Access to Production
Production access from outside the office requires the VPN and a hardware security key.
```

#### ❌ 5. meeting_rooms_av.txt (was #14, rerank score 0.0601)

```text
4. Recurring Meetings
Recurring bookings can be made for at most 3 months at a time.

5. Video Equipment
Kaveri and Narmada have a camera bar and ceiling microphones. Press Join on the room touch panel. If the panel shows error AV-12, unplug the panel cable for 10 seconds. If it shows AV-21, the camera firmware is updating and takes about 5 minutes.

6. Whiteboards
Please photograph and wipe the whiteboard before leaving. Writing left behind may contain confidential information.
```

---

## ❌ CON-15 (conceptual)

**Input:** I'm stuck at the office very late in the evening. Will the company get me home?

**Expected output:** Employees who work past 9:00 PM are provided with a company cab home.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence is directly quoted from the 9th node in the retrieval context, confirming a perfect match. |
| ❌ FAIL | Contextual Precision | 0.50 | 0.70 | The score is 0.50 because while there is one relevant node that directly addresses the question about transportation home, the other nodes that are ranked higher do not provide relevant information. Specifically, the first node discusses attendance recording, which is unrelated to transportation, and ranks higher than the relevant node. This leads to a lower score as the relevant information is not prioritized. |
| info | Hit rate | 1.00 | - | Evidence found at rank 2 of 5. |
| info | MRR | 0.50 | - | First chunk with evidence is at rank 2, so 1/2. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ❌ 1. attendance_timekeeping.txt (was #2, rerank score 0.2674)

```text
2. Recording Attendance
Employees swipe their access card when entering and leaving the office. On remote days, they check in through the TimeTrack app. The attendance code WFO marks an office day, WFH marks a home day, and OD marks on-duty work at a client site.

3. Late Arrival
Arriving after 10:30 AM counts as a late mark. Three late marks in one calendar month lead to deduction of half a day of casual leave under clause AT-3.4.
```

#### ✅ 2. workplace_health_safety.txt (was #1, rerank score 0.153)

```text
8. Safety Committee
The committee meets on the first Monday of each quarter and includes employee volunteers from every floor.

9. Late Working
Employees who work past 9:00 PM are provided with a company cab home.
```

#### ❌ 3. remote_work_policy.txt (was #4, rerank score 0.1451)

```text
5. Core Hours and Availability
Core hours are 11:00 AM to 4:00 PM local time. Employees must be reachable on chat and video during core hours. Meetings should be scheduled within core hours.

6. Home Office Allowance
Eligible employees receive a one-time home office setup allowance of 15,000 rupees for a desk, chair or monitor. A monthly internet reimbursement of up to 1,000 rupees is provided on submission of the bill. Claim the setup allowance on form FRM-RW-08.
```

#### ❌ 4. workplace_health_safety.txt (was #3, rerank score 0.1357)

```text
5. Ergonomics
Employees can request an ergonomic assessment using form FRM-HS-08. Recommended chairs or keyboards are supplied within 15 working days.

6. Work Related Injury Leave
An employee hurt while doing company work receives paid injury leave, leave code WIL, for up to 90 days on a doctor's certificate. It does not reduce sick leave.

7. Pandemic and Illness
Anyone with a contagious illness must stay home. Managers cannot insist on office attendance in that case.
```

#### ❌ 5. benefits_and_insurance.txt (was #14, rerank score 0.1082)

```text
7. Employee Assistance Programme
A free and confidential counselling helpline is available 24x7 for employees and their families, with up to 6 counselling sessions per person per year.

8. Meal Benefits
Subsidised meals are provided in the office cafeteria. Employees pay 40 rupees for lunch, and the company pays the rest. Tea, coffee and fruit are free.
```

---

## ✅ ID-01 (identifier)

**Input:** What is FRM-LV-10 used for?

**Expected output:** FRM-LV-10 is used to claim leave encashment.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly references 'FRM-LV-10', which is clearly mentioned in the first node of the retrieval context, establishing a perfect match. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the relevant node is ranked first, providing a clear and direct answer about the use of FRM-LV-10 for claiming leave encashment. The subsequent nodes, while irrelevant, are ranked lower, ensuring that they do not detract from the precision of the relevant information. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. leave_policy.txt (was #2, rerank score 0.2583)

```text
6. Leave Encashment
Only annual leave can be encashed, and only at the time of separation. Encashment is calculated on basic salary: (basic salary / 30) x number of unused days. A maximum of 30 days can be encashed. The claim is raised on form FRM-LV-10 under clause LV-6.3.
```

#### ❌ 2. leave_policy.txt (was #1, rerank score 0.1813)

```text
Annual leave of more than 5 consecutive working days must be applied for at least 14 days in advance and approved by the reporting manager. Use form FRM-LV-01 for such long leave.
```

#### ❌ 3. international_assignment.txt (was #11, rerank score 0.1744)

```text
4. Dependants
Dependants are supported only on long term assignments, using form FRM-VS-04. The company pays their visa fees and one economy return flight per year.

5. Allowances
Short term assignees receive a daily living allowance instead of a salary change. Long term assignees receive a host country salary plus a housing allowance fixed by destination band: DB1, DB2 or DB3.
```

#### ❌ 4. leave_policy.txt (was #7, rerank score 0.1667)

```text
7. Unpaid Leave
Leave without pay may be granted for up to 90 days in the entire career with the company, for reasons such as higher studies or a family emergency. It requires approval from the department head and HR. Apply using form FRM-LV-07; the payroll code is LWP.

8. How to Apply
All leave requests must be submitted through the HR portal under "My Leave". Approval or rejection is communicated within 2 working days.
```

#### ❌ 5. grievance_redressal.txt (was #8, rerank score 0.149)

```text
4. Escalation - Level 2
An employee who is not satisfied with the Level 1 outcome can escalate using form FRM-GR-02 within 7 working days. The Grievance Committee, chaired by the department head, gives a decision within 15 working days.

5. Final Appeal - Level 3
The final appeal goes to the Chief People Officer using form FRM-GR-03. The decision, given within 21 working days, is binding.
```

---

## ✅ ID-02 (identifier)

**Input:** What is FRM-LV-01?

**Expected output:** FRM-LV-01 is the form for annual leave of more than 5 consecutive working days.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the first node in retrieval context directly supports the statement in the expected output, confirming the use of form FRM-LV-01 for annual leave exceeding 5 consecutive working days. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node directly addresses the question about FRM-LV-01, stating that 'Use form FRM-LV-01 for such long leave,' making it highly relevant. The subsequent nodes, ranked lower, discuss unrelated topics such as leave policies, conflict of interest, grievance procedures, and remote work arrangements, which do not mention FRM-LV-01 or its purpose, ensuring that they are appropriately ranked lower. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. leave_policy.txt (was #1, rerank score 0.346)

```text
Annual leave of more than 5 consecutive working days must be applied for at least 14 days in advance and approved by the reporting manager. Use form FRM-LV-01 for such long leave.
```

#### ❌ 2. leave_policy.txt (was #6, rerank score 0.2958)

```text
Policy Category: Leave
Policy Title: Annual, Sick and Casual Leave Policy (HR-LV-001)
Effective Date: 1 January 2026

1. Purpose
This policy explains the types of paid leave available to full-time employees of Acme Technologies and how to apply for them.
```

#### ❌ 3. code_of_conduct.txt (was #13, rerank score 0.2759)

```text
3. Conflict of Interest
Employees must disclose any outside business interest, directorship or financial stake in a supplier, competitor or customer to HR within 15 days. The disclosure form is FRM-COI-01. Working for a competitor, even part-time, is not permitted.
```

#### ❌ 4. grievance_redressal.txt (was #15, rerank score 0.2644)

```text
4. Escalation - Level 2
An employee who is not satisfied with the Level 1 outcome can escalate using form FRM-GR-02 within 7 working days. The Grievance Committee, chaired by the department head, gives a decision within 15 working days.

5. Final Appeal - Level 3
The final appeal goes to the Chief People Officer using form FRM-GR-03. The decision, given within 21 working days, is binding.
```

#### ❌ 5. remote_work_policy.txt (was #8, rerank score 0.2365)

```text
3. Fully Remote Work
Fully remote arrangements are approved only for specific roles, and require approval from the VP of the department and the HR Business Partner. They are reviewed every 6 months. The request form is FRM-RW-02.
```

---

## ✅ ID-03 (identifier)

**Input:** Explain FRM-EXP-12.

**Expected output:** FRM-EXP-12 is the expense claim form.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly matches the information provided in the first node of the retrieval context, confirming its accuracy. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node directly addresses the input by stating that 'The expense claim form is FRM-EXP-12,' providing a clear and relevant answer. The subsequent nodes, ranked lower, discuss topics unrelated to FRM-EXP-12, such as reimbursement for local conveyance, corporate cards, accommodation limits, and escalation processes, which do not contribute to the understanding of FRM-EXP-12. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. expense_reimbursement.txt (was #2, rerank score 0.4249)

```text
8. Claim Submission
Expense claims must be submitted within 30 days of the expense through the Expense portal, with original receipts for any item above 500 rupees. Late claims beyond 60 days will not be reimbursed. The expense claim form is FRM-EXP-12.

9. Reimbursement Timeline
Approved claims are paid within 10 working days, along with the next payroll or as a separate transfer.
```

#### ❌ 2. expense_reimbursement.txt (was #3, rerank score 0.2173)

```text
6. Local Conveyance
Taxis and ride-hailing are reimbursable for business use. For personal vehicle use, the company pays 12 rupees per km for cars and 5 rupees per km for two-wheelers. Mileage is claimed on form FRM-EXP-06.

7. Client Entertainment
Client meals require prior approval, with a limit of 2,000 rupees per person. The attendee names and business purpose must be recorded.
```

#### ❌ 3. expense_reimbursement.txt (was #6, rerank score 0.1824)

```text
10. Corporate Cards and Advances
Travel advances of up to 75 percent of the estimated trip cost can be taken and must be settled within 7 days of returning. Advances are requested on form FRM-EXP-21.
```

#### ❌ 4. expense_reimbursement.txt (was #11, rerank score 0.1645)

```text
4. Accommodation Limits
Hotel limits per night, including taxes:
- Metro cities: 6,500 rupees
- Other cities: 4,500 rupees
- International: 150 US dollars
Stays above these limits need prior written approval from the manager. The hotel exception form is FRM-EXP-04.

5. Daily Meal Allowance
When travelling, employees can claim 1,200 rupees per day for domestic trips and 50 US dollars per day for international trips. Alcohol is not reimbursable.
```

#### ❌ 5. grievance_redressal.txt (was #1, rerank score 0.1571)

```text
4. Escalation - Level 2
An employee who is not satisfied with the Level 1 outcome can escalate using form FRM-GR-02 within 7 working days. The Grievance Committee, chaired by the department head, gives a decision within 15 working days.

5. Final Appeal - Level 3
The final appeal goes to the Chief People Officer using form FRM-GR-03. The decision, given within 21 working days, is binding.
```

---

## ✅ ID-04 (identifier)

**Input:** What is FRM-EXP-21?

**Expected output:** FRM-EXP-21 is used to request travel advances.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly aligns with the information from the first node in retrieval context, confirming the purpose of FRM-EXP-21. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the relevant node is ranked first, providing a clear and direct answer about FRM-EXP-21. The subsequent nodes, while informative, discuss unrelated topics such as expense claims and reimbursement timelines, which are ranked lower due to their lack of relevance to the specific inquiry about FRM-EXP-21. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. expense_reimbursement.txt (was #2, rerank score 0.3693)

```text
10. Corporate Cards and Advances
Travel advances of up to 75 percent of the estimated trip cost can be taken and must be settled within 7 days of returning. Advances are requested on form FRM-EXP-21.
```

#### ❌ 2. expense_reimbursement.txt (was #6, rerank score 0.2365)

```text
8. Claim Submission
Expense claims must be submitted within 30 days of the expense through the Expense portal, with original receipts for any item above 500 rupees. Late claims beyond 60 days will not be reimbursed. The expense claim form is FRM-EXP-12.

9. Reimbursement Timeline
Approved claims are paid within 10 working days, along with the next payroll or as a separate transfer.
```

#### ❌ 3. expense_reimbursement.txt (was #7, rerank score 0.2351)

```text
Policy Category: Finance
Policy Title: Travel and Expense Reimbursement Policy (HR-FN-008)
Effective Date: 1 April 2026

1. Scope
This policy covers business travel, accommodation, meals and other work-related expenses incurred by employees.

2. Pre-Approval
All business travel must be approved by the reporting manager before booking. International travel needs additional approval from the department head and Finance. Travel is requested on form FRM-EXP-01.
```

#### ❌ 4. expense_reimbursement.txt (was #9, rerank score 0.1981)

```text
6. Local Conveyance
Taxis and ride-hailing are reimbursable for business use. For personal vehicle use, the company pays 12 rupees per km for cars and 5 rupees per km for two-wheelers. Mileage is claimed on form FRM-EXP-06.

7. Client Entertainment
Client meals require prior approval, with a limit of 2,000 rupees per person. The attendee names and business purpose must be recorded.
```

#### ❌ 5. grievance_redressal.txt (was #1, rerank score 0.1813)

```text
4. Escalation - Level 2
An employee who is not satisfied with the Level 1 outcome can escalate using form FRM-GR-02 within 7 working days. The Grievance Committee, chaired by the department head, gives a decision within 15 working days.

5. Final Appeal - Level 3
The final appeal goes to the Chief People Officer using form FRM-GR-03. The decision, given within 21 working days, is binding.
```

---

## ✅ ID-05 (identifier)

**Input:** What does clause CD-4.2 cover?

**Expected output:** Clause CD-4.2 covers declaring gifts, using form FRM-GFT-02.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly references 'form FRM-GFT-02', which is clearly mentioned in the first node of the retrieval context, establishing a perfect match. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node directly addresses the query about clause CD-4.2, stating that 'Gifts are declared on form FRM-GFT-02 under clause CD-4.2,' providing a clear and relevant answer. The subsequent nodes, ranked lower, discuss unrelated topics such as confidentiality, notice periods, higher education sponsorship, and rating scales, which do not pertain to the question, ensuring they are appropriately ranked lower. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. code_of_conduct.txt (was #2, rerank score 0.4083)

```text
4. Gifts and Hospitality
Employees may not accept gifts worth more than 2,500 rupees from vendors or clients. Any gift above this limit must be reported to the Compliance team within 7 days. Cash or cash equivalents must never be accepted. Gifts are declared on form FRM-GFT-02 under clause CD-4.2.
```

#### ❌ 2. code_of_conduct.txt (was #1, rerank score 0.2644)

```text
5. Confidentiality
Employees must not disclose confidential business information, source code, customer data or financial results to anyone outside the company. This obligation continues for 2 years after leaving the company. Clause CD-5.3 covers this obligation.

6. Use of Company Assets
Company laptops, email and internet are for business use. Limited personal use is allowed if it does not affect work or break any law. Company systems may be monitored for security purposes.
```

#### ❌ 3. exit_and_resignation.txt (was #15, rerank score 0.1956)

```text
2. Notice Period
- Confirmed employees: 60 days
- Employees on probation: 15 days
- Senior managers (grade L7 and above): 90 days
The notice period can be bought out by paying the basic salary for the unserved days, with approval from the department head. A buyout is requested on form FRM-SEP-03 under clause SP-2.4.
Employees may request early release. It is approved only if the knowledge transfer is complete and the manager agrees.
```

#### ❌ 4. learning_and_development.txt (was #5, rerank score 0.1259)

```text
5. Higher Education Sponsorship
Confirmed employees with at least 2 years of service and a rating of 4 or above can apply for up to 50 percent sponsorship, to a maximum of 2,00,000 rupees, for part-time degree programmes relevant to the business. A service bond of 24 months applies after completion. Applications use form FRM-LD-06, and the bond is covered by clause LD-5.4.
```

#### ❌ 5. performance_review.txt (was #7, rerank score 0.1192)

```text
3. Rating Scale
- 5 - Outstanding
- 4 - Exceeds Expectations
- 3 - Meets Expectations
- 2 - Needs Improvement
- 1 - Unsatisfactory
Ratings are calibrated by a department panel so that no more than 10 percent of employees receive a rating of 5. This cap is clause PF-3.4.
```

---

## ✅ ID-06 (identifier)

**Input:** What is clause POSH-5.3?

**Expected output:** Clause POSH-5.3 is the limit requiring the inquiry to be completed within 90 days.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly references 'clause POSH-5.3', which is explicitly mentioned in the 1st node of the retrieval context, establishing a clear connection. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node directly addresses the inquiry about clause POSH-5.3, stating that 'the inquiry must be completed within 90 days. This limit is clause POSH-5.3.' The subsequent nodes, ranked lower, discuss unrelated topics such as confidentiality obligations, sexual harassment commitments, outcomes related to allegations, and a rating scale, which do not provide any relevant information about clause POSH-5.3. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. anti_harassment_policy.txt (was #2, rerank score 0.4726)

```text
5. Inquiry Process
- The IC acknowledges the complaint within 3 working days.
- The respondent gets a copy and 10 working days to reply.
- The inquiry must be completed within 90 days. This limit is clause POSH-5.3.
- The IC submits its report within 10 days of completing the inquiry.
- The employer must act on the recommendations within 60 days.
```

#### ❌ 2. code_of_conduct.txt (was #7, rerank score 0.2991)

```text
5. Confidentiality
Employees must not disclose confidential business information, source code, customer data or financial results to anyone outside the company. This obligation continues for 2 years after leaving the company. Clause CD-5.3 covers this obligation.

6. Use of Company Assets
Company laptops, email and internet are for business use. Limited personal use is allowed if it does not affect work or break any law. Company systems may be monitored for security purposes.
```

#### ❌ 3. anti_harassment_policy.txt (was #3, rerank score 0.2539)

```text
Policy Category: Conduct
Policy Title: Prevention of Sexual Harassment (POSH) Policy (HR-CD-005)
Effective Date: 1 January 2026

1. Commitment
Acme Technologies has zero tolerance for sexual harassment. This policy applies to all employees, interns, contractors and visitors, in the office, at client sites, at offsite events and in online communication.
```

#### ❌ 4. anti_harassment_policy.txt (was #1, rerank score 0.2494)

```text
8. Outcomes
If the allegation is proven, actions include a written apology, warning, withholding of promotion or increment, suspension, or termination. A deliberately false complaint can also lead to action. See clause POSH-8.2.

9. Training
All employees must complete the POSH awareness training within 30 days of joining, and a refresher every year.
```

#### ❌ 5. performance_review.txt (was #4, rerank score 0.1956)

```text
3. Rating Scale
- 5 - Outstanding
- 4 - Exceeds Expectations
- 3 - Meets Expectations
- 2 - Needs Improvement
- 1 - Unsatisfactory
Ratings are calibrated by a department panel so that no more than 10 percent of employees receive a rating of 5. This cap is clause PF-3.4.
```

---

## ✅ ID-07 (identifier)

**Input:** What is GTL-3320?

**Expected output:** GTL-3320 is the policy number of the group term life insurance.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly references 'GTL-3320', which is clearly stated in the first node of the retrieval context, confirming a perfect match. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node directly addresses the query about GTL-3320, stating that 'The life cover policy number is GTL-3320,' making it highly relevant. The subsequent nodes, ranked lower, do not mention GTL-3320 or related topics, such as group term life insurance, grievance redressal policies, software licenses, or transport services, which clearly indicates their irrelevance. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. benefits_and_insurance.txt (was #1, rerank score 0.5165)

```text
3. Group Term Life Insurance
Every employee is covered for 3 times annual fixed pay, paid to the nominee in the event of death while in service. The life cover policy number is GTL-3320, and the nominee is declared on form FRM-BN-07.

4. Personal Accident Cover
Accidental death or permanent total disability is covered up to 10 lakh rupees. The accident policy number is GPA-5146.
```

#### ❌ 2. facilities_services.txt (was #4, rerank score 0.0619)

```text
Category: Facilities
Document Title: Office Facilities Services Guide (FAC-GD-301)

1. Office Hours
The building is open from 7:00 AM to 10:00 PM on weekdays. Weekend entry needs a pass requested on form FAC-WKD-01 by Friday noon.

2. Raising a Facilities Ticket
Use the FixIt portal. Category codes are HVAC for temperature, ELEC for power, PLMB for plumbing and FURN for furniture.
```

#### ❌ 3. grievance_redressal.txt (was #6, rerank score 0.0567)

```text
Policy Category: Employee Relations
Policy Title: Grievance Redressal Policy (HR-GR-013)
Effective Date: 1 January 2026

1. Scope
This policy covers workplace concerns such as unfair treatment, workload disputes, role changes and conflicts with a manager. Complaints of sexual harassment are not handled here; they go to the Internal Committee under HR-CD-005.
```

#### ❌ 4. it_error_codes.txt (was #2, rerank score 0.0526)

```text
LIC-404: A software licence is missing. Raise a REQ-SW ticket with the product name and cost centre.

If none of these fixes work, call the service desk on extension 4357 and quote the error code. Priority 1 issues, where a person cannot work at all, are picked up within 30 minutes. Priority 3 issues are answered within 2 working days.
```

#### ❌ 5. transport_cafeteria.txt (was #12, rerank score 0.0518)

```text
Category: Transport
Document Title: Shuttle and Cafeteria Guide (ADM-TR-304)

1. Shuttle Routes
Route R1 runs from the Central Metro station, Route R2 from the East Bus Terminal, and Route R3 from Lakeview junction.

2. Timings
Morning shuttles leave at 8:15 AM and 9:15 AM. Evening shuttles leave the office at 6:15 PM and 7:30 PM.

3. Pass
A monthly shuttle pass costs 800 rupees, deducted through payroll. Register on form ADM-SP-01 before the 20th for the following month.
```

---

## ✅ ID-08 (identifier)

**Input:** What does error VPN-4031 mean?

**Expected output:** VPN-4031 means the VPN certificate has expired. It is fixed by renewing the certificate in the Company Portal app and restarting the laptop.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the expected output directly corresponds to the information provided in the node(s) in retrieval context, clearly explaining the meaning of VPN-4031 and the steps to resolve it. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node directly addresses the meaning of error VPN-4031, stating that 'VPN-4031: The VPN certificate has expired. Open the Company Portal app, choose Renew Certificate, then restart the laptop.' This clear and relevant information is ranked highest, while the subsequent nodes, which discuss unrelated topics such as software licenses, equipment policies, procurement, and employee transitions, are ranked lower due to their lack of relevance to VPN errors. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. it_error_codes.txt (was #1, rerank score 0.6645)

```text
Category: IT Support
Document Title: Common IT Error Codes and Fixes (IT-KB-101)

This article lists error codes employees see most often and what to do about them.

VPN-4031: The VPN certificate has expired. Open the Company Portal app, choose Renew Certificate, then restart the laptop.

VPN-4013: The VPN rejects the login because the device clock is wrong. Turn on automatic time and date and try again.
```

#### ❌ 2. it_error_codes.txt (was #3, rerank score 0.094)

```text
LIC-404: A software licence is missing. Raise a REQ-SW ticket with the product name and cost centre.

If none of these fixes work, call the service desk on extension 4357 and quote the error code. Priority 1 issues, where a person cannot work at all, are picked up within 30 minutes. Priority 3 issues are answered within 2 working days.
```

#### ❌ 3. remote_work_policy.txt (was #2, rerank score 0.0716)

```text
7. Equipment and Security
Company laptops must be used for all work. Employees must connect through the company VPN when accessing internal systems from outside the office, and must not use public Wi-Fi without VPN. This is mandatory under clause WA-7.4.

8. Termination of Arrangement
Management may withdraw remote work privileges with 30 days of notice if performance, security or collaboration needs are not met.
```

#### ❌ 4. procurement_policy.txt (was #14, rerank score 0.0647)

```text
Category: Procurement
Document Title: Purchasing and Vendor Management Policy (FIN-PR-401)

1. When This Applies
Use this process for any purchase of goods or services made on behalf of the company. Travel bookings follow the travel policy instead.

2. Purchase Request
Every purchase starts with form PR-REQ-01. A purchase order number beginning with PO must be issued before the vendor starts work.
```

#### ❌ 5. access_management.txt (was #4, rerank score 0.0518)

```text
6. Joiners, Movers and Leavers
Joiners receive the baseline bundle BND-01 with mail, chat and the intranet. When someone changes team, old access is removed within 7 days. Leaver accounts are disabled at 6:00 PM on the last working day.

7. Shared Accounts
Shared accounts are not allowed. Service accounts must have a named owner and their secrets are stored in the vault.

8. Remote Access to Production
Production access from outside the office requires the VPN and a hardware security key.
```

---

## ✅ ID-09 (identifier)

**Input:** VPN-4013

**Expected output:** VPN-4013 means the VPN rejects the login because the device clock is wrong. Turn on automatic time and date and try again.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because every part of the expected output directly corresponds to the information provided in the node(s) in retrieval context, clearly explaining the VPN error and the solution. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node provides a direct and relevant answer to the input question regarding VPN-4013, stating that 'the VPN rejects the login because the device clock is wrong.' This clear relevance ensures it ranks highest. The subsequent nodes, while informative, discuss topics unrelated to VPN-4013, such as equipment policies and authentication issues, which justifies their lower ranking. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. it_error_codes.txt (was #1, rerank score 0.6025)

```text
Category: IT Support
Document Title: Common IT Error Codes and Fixes (IT-KB-101)

This article lists error codes employees see most often and what to do about them.

VPN-4031: The VPN certificate has expired. Open the Company Portal app, choose Renew Certificate, then restart the laptop.

VPN-4013: The VPN rejects the login because the device clock is wrong. Turn on automatic time and date and try again.
```

#### ❌ 2. remote_work_policy.txt (was #2, rerank score 0.1217)

```text
7. Equipment and Security
Company laptops must be used for all work. Employees must connect through the company VPN when accessing internal systems from outside the office, and must not use public Wi-Fi without VPN. This is mandatory under clause WA-7.4.

8. Termination of Arrangement
Management may withdraw remote work privileges with 30 days of notice if performance, security or collaboration needs are not met.
```

#### ❌ 3. it_error_codes.txt (was #6, rerank score 0.0953)

```text
PRN-118: The print job is held in the queue. Tap your access card on any printer to release it. Held jobs are removed after 12 hours.

DSK-009: Disk encryption is paused. Keep the laptop plugged in and connected to the office network until the status shows Protected.

WIFI-33: The device is on the guest network. Forget that network and join AcmeSecure.

SYNC-771: Cloud drive sync has stopped because a file path is longer than 260 characters. Shorten the folder names.
```

#### ❌ 4. it_error_codes.txt (was #4, rerank score 0.094)

```text
AUTH-2201: The account is locked after 5 failed password attempts. It unlocks by itself after 30 minutes, or the service desk can unlock it at once.

AUTH-2210: The multi-factor authentication device is not recognised. Register the new phone using ticket type REQ-MFA.

MAIL-507: The mailbox is full. The limit is 50 GB. Archive older messages or empty the deleted items folder.
```

#### ❌ 5. access_management.txt (was #3, rerank score 0.0927)

```text
6. Joiners, Movers and Leavers
Joiners receive the baseline bundle BND-01 with mail, chat and the intranet. When someone changes team, old access is removed within 7 days. Leaver accounts are disabled at 6:00 PM on the last working day.

7. Shared Accounts
Shared accounts are not allowed. Service accounts must have a named owner and their secrets are stored in the vault.

8. Remote Access to Production
Production access from outside the office requires the VPN and a hardware security key.
```

---

## ✅ ID-10 (identifier)

**Input:** What is AUTH-2210?

**Expected output:** AUTH-2210 means the multi-factor authentication device is not recognised, and the new phone is registered with ticket type REQ-MFA.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence perfectly aligns with the information in node 2, directly referencing both 'AUTH-2210' and 'ticket type REQ-MFA', confirming a complete match. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node provides a direct answer regarding AUTH-2210, making it highly relevant. The subsequent nodes, ranked lower, discuss unrelated topics such as access requests, incident response, access management, and first aid, which do not pertain to AUTH-2210. This clear distinction in relevance ensures that the relevant node is prioritized, leading to a perfect score. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. it_error_codes.txt (was #1, rerank score 0.6514)

```text
AUTH-2201: The account is locked after 5 failed password attempts. It unlocks by itself after 30 minutes, or the service desk can unlock it at once.

AUTH-2210: The multi-factor authentication device is not recognised. Register the new phone using ticket type REQ-MFA.

MAIL-507: The mailbox is full. The limit is 50 GB. Archive older messages or empty the deleted items folder.
```

#### ❌ 2. access_management.txt (was #2, rerank score 0.055)

```text
Category: IT Security
Document Title: System Access Request Procedure (SEC-AC-202)

1. Principle
People get the least access needed to do their job.

2. Requesting Access
Raise a ticket of type REQ-ACC in the service portal, naming the system, the role and the business reason. The line manager approves first and the system owner second.
```

#### ❌ 3. security_incident_response.txt (was #6, rerank score 0.0503)

```text
Category: IT Security
Document Title: Information Security Incident Response (SEC-IR-201)

1. What Is an Incident
Phishing clicks, malware alerts, lost devices, leaked passwords and unexpected access to data are all incidents.

2. How to Report
Email soc@acme-example.com or call the security hotline on extension 9111. Use the Report Phish button for suspicious mail.
```

#### ❌ 4. access_management.txt (was #4, rerank score 0.0489)

```text
6. Joiners, Movers and Leavers
Joiners receive the baseline bundle BND-01 with mail, chat and the intranet. When someone changes team, old access is removed within 7 days. Leaver accounts are disabled at 6:00 PM on the last working day.

7. Shared Accounts
Shared accounts are not allowed. Service accounts must have a named owner and their secrets are stored in the vault.

8. Remote Access to Production
Production access from outside the office requires the VPN and a hardware security key.
```

#### ❌ 5. workplace_health_safety.txt (was #13, rerank score 0.0474)

```text
3. First Aid
Each floor has two trained first aiders, identified by green lanyards. The first aid room is on the ground floor next to reception. The emergency extension is 5555.

4. Reporting Incidents
Every injury or near miss is logged on form FRM-HS-01 within 24 hours. Serious incidents are investigated within 5 working days under clause HS-4.3.
```

---

## ✅ ID-11 (identifier)

**Input:** What is shift code S3?

**Expected output:** S3 is the night shift from 9:00 PM to 6:00 AM, with an allowance of 700 rupees per shift.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence perfectly matches the information provided in node 2, confirming the details about S3's night shift and allowance. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node provides a clear and relevant definition of S3, while all subsequent nodes rank lower as they discuss unrelated topics. Specifically, the second node focuses on on-call duty, the third on employee transfer policies, the fourth on attendance recording, and the fifth on health support for night shift workers, none of which address the question about shift code S3. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. shift_oncall_allowance.txt (was #1, rerank score 0.6077)

```text
Policy Category: Compensation
Policy Title: Shift Work and On-Call Allowance Policy (HR-SH-020)
Effective Date: 1 April 2026

1. Scope
This policy applies to support, operations and engineering staff who work rotating shifts or carry an on-call pager.

2. Shift Codes
- S1: morning shift, 6:00 AM to 3:00 PM, no allowance.
- S2: evening shift, 1:00 PM to 10:00 PM, allowance of 350 rupees per shift.
- S3: night shift, 9:00 PM to 6:00 AM, allowance of 700 rupees per shift.
```

#### ❌ 2. shift_oncall_allowance.txt (was #3, rerank score 0.1277)

```text
3. On-Call Duty
Primary on-call (duty code OC-P) pays 1,500 rupees per weekday and 3,000 rupees per weekend day. Secondary on-call (duty code OC-S) pays half of these amounts.

4. Response Expectations
The primary person acknowledges an alert within 15 minutes. If there is no acknowledgement, the alert moves to the secondary person.

5. Rest Rules
Clause SH-5.1 requires at least 11 hours of rest between two shifts. Nobody may be scheduled for more than 6 consecutive night shifts.
```

#### ❌ 3. shift_oncall_allowance.txt (was #2, rerank score 0.1234)

```text
6. Claims
Allowances are claimed on form FRM-SH-03 by the 3rd of the following month and paid with that month's salary.

7. Swaps
Shift swaps need the approval of the shift lead at least 24 hours in advance.

8. Health Support
Night shift workers receive a free health check-up every year, whatever their age, and cab pickup and drop for every night shift.
```

#### ❌ 4. relocation_transfer.txt (was #7, rerank score 0.0647)

```text
5. Employee Requested Transfer
An employee must have spent 18 months at the current location and hold a rating of at least 3. The request is raised on form FRM-MB-02. No relocation package is paid for a transfer the employee asked for.

6. Relocation Leave
A company initiated transfer comes with 4 working days of paid relocation leave, leave code RL, which does not reduce annual leave.
```

#### ❌ 5. attendance_timekeeping.txt (was #9, rerank score 0.0637)

```text
2. Recording Attendance
Employees swipe their access card when entering and leaving the office. On remote days, they check in through the TimeTrack app. The attendance code WFO marks an office day, WFH marks a home day, and OD marks on-duty work at a client site.

3. Late Arrival
Arriving after 10:30 AM counts as a late mark. Three late marks in one calendar month lead to deduction of half a day of casual leave under clause AT-3.4.
```

---

## ✅ ID-12 (identifier)

**Input:** Define tier T1.

**Expected output:** Tier T1 covers internal business systems such as payroll, with a recovery time of 8 hours and maximum data loss of 1 hour.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence perfectly aligns with the information in node 2 regarding Tier T1, confirming its relevance and accuracy. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node provides a clear and explicit definition of Tier T1, covering essential aspects such as 'internal business systems' and specific recovery metrics. The subsequent nodes, ranked lower, discuss unrelated topics like backup schedules, severity levels, grievance procedures, and travel policies, which do not contribute to defining Tier T1. This strong relevance of the first node ensures a perfect score. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. backup_disaster_recovery.txt (was #1, rerank score 0.4116)

```text
Category: Engineering
Document Title: Backup and Disaster Recovery Plan (ENG-DR-502)

1. Objectives
Each system belongs to a recovery tier that sets how fast it must come back and how much data may be lost.

2. Tiers
- Tier T0: customer facing services. Recovery time 1 hour, maximum data loss 5 minutes.
- Tier T1: internal business systems such as payroll. Recovery time 8 hours, maximum data loss 1 hour.
- Tier T2: everything else. Recovery time 72 hours, maximum data loss 24 hours.
```

#### ❌ 2. backup_disaster_recovery.txt (was #4, rerank score 0.0851)

```text
3. Backup Schedule
Databases are backed up in full every night and incrementally every 15 minutes. Daily backups are kept for 35 days and monthly backups for 1 year.

4. Location
A second copy of every backup is stored in a different cloud region and cannot be changed or deleted for 30 days.

5. Restore Testing
T0 restores are tested every month, T1 every quarter and T2 once a year.
```

#### ❌ 3. security_incident_response.txt (was #3, rerank score 0.0675)

```text
3. Severity Levels
- SEV-1: active breach or customer data exposed. Response starts within 15 minutes and leadership is told within 1 hour.
- SEV-2: confirmed compromise of one system or account. Response starts within 1 hour.
- SEV-3: suspicious activity without confirmed harm. Response within 8 hours.
- SEV-4: policy violation with no security impact. Reviewed within 5 working days.
```

#### ❌ 4. grievance_redressal.txt (was #8, rerank score 0.0666)

```text
4. Escalation - Level 2
An employee who is not satisfied with the Level 1 outcome can escalate using form FRM-GR-02 within 7 working days. The Grievance Committee, chaired by the department head, gives a decision within 15 working days.

5. Final Appeal - Level 3
The final appeal goes to the Chief People Officer using form FRM-GR-03. The decision, given within 21 working days, is binding.
```

#### ❌ 5. expense_reimbursement.txt (was #2, rerank score 0.0592)

```text
3. Air and Rail Travel
- Domestic flights: economy class. Book at least 7 days in advance.
- International flights: economy class for flights below 6 hours; premium economy for flights above 6 hours, for grade L5 and above.
- Rail: AC 2-tier or equivalent.
All travel must be booked through the company travel desk. Cabin upgrades for grade L5 and above follow clause FN-3.2.
```

---

## ✅ ID-13 (identifier)

**Input:** What is CHG-EMG?

**Expected output:** CHG-EMG is an emergency change to fix a live outage, approved by the on-call engineering manager and reviewed afterwards.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence perfectly aligns with the information from node 2 in the retrieval context, providing a clear and accurate description of CHG-EMG. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node provides a clear and relevant definition of CHG-EMG, while the subsequent nodes are ranked lower as they contain information unrelated to CHG-EMG. Specifically, the first node states that CHG-EMG is 'emergency change to fix a live outage, approved by the on-call engineering manager and reviewed afterwards,' making it highly relevant. In contrast, the second node discusses unrelated change management processes, the third node focuses on ergonomics, the fourth on grievance procedures, and the fifth on on-call duties, all of which do not pertain to CHG-EMG. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. software_release_process.txt (was #1, rerank score 0.5283)

```text
Category: Engineering
Document Title: Software Release and Change Management (ENG-REL-501)

1. Release Calendar
Regular releases go out every second Tuesday. A code freeze starts 2 days before each release.

2. Change Types
- CHG-STD: standard, pre-approved, low risk change.
- CHG-NRM: normal change, reviewed by the Change Advisory Board on Mondays.
- CHG-EMG: emergency change to fix a live outage, approved by the on-call engineering manager and reviewed afterwards.
```

#### ❌ 2. backup_disaster_recovery.txt (was #9, rerank score 0.0542)

```text
6. Declaring a Disaster
Only the Chief Technology Officer or a named deputy can declare a disaster and invoke runbook ENG-RB-20.

7. Communication
The status page is updated every 30 minutes during a recovery.

8. Exercises
A full failover exercise is run twice a year.
```

#### ❌ 3. workplace_health_safety.txt (was #11, rerank score 0.0503)

```text
5. Ergonomics
Employees can request an ergonomic assessment using form FRM-HS-08. Recommended chairs or keyboards are supplied within 15 working days.

6. Work Related Injury Leave
An employee hurt while doing company work receives paid injury leave, leave code WIL, for up to 90 days on a doctor's certificate. It does not reduce sick leave.

7. Pandemic and Illness
Anyone with a contagious illness must stay home. Managers cannot insist on office attendance in that case.
```

#### ❌ 4. grievance_redressal.txt (was #14, rerank score 0.0474)

```text
4. Escalation - Level 2
An employee who is not satisfied with the Level 1 outcome can escalate using form FRM-GR-02 within 7 working days. The Grievance Committee, chaired by the department head, gives a decision within 15 working days.

5. Final Appeal - Level 3
The final appeal goes to the Chief People Officer using form FRM-GR-03. The decision, given within 21 working days, is binding.
```

#### ❌ 5. shift_oncall_allowance.txt (was #6, rerank score 0.0402)

```text
3. On-Call Duty
Primary on-call (duty code OC-P) pays 1,500 rupees per weekday and 3,000 rupees per weekend day. Secondary on-call (duty code OC-S) pays half of these amounts.

4. Response Expectations
The primary person acknowledges an alert within 15 minutes. If there is no acknowledgement, the alert moves to the secondary person.

5. Rest Rules
Clause SH-5.1 requires at least 11 hours of rest between two shifts. Nobody may be scheduled for more than 6 consecutive night shifts.
```

---

## ✅ ID-14 (identifier)

**Input:** What is form PR-SS-02?

**Expected output:** PR-SS-02 is the form for justifying a single source purchase.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly references 'form PR-SS-02', which is clearly mentioned in the 4th node of the retrieval context, confirming a perfect match. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the relevant node is ranked first, providing a direct answer to the question about form PR-SS-02. The subsequent nodes, while informative, are irrelevant as they discuss unrelated topics such as purchasing processes, grievance escalation forms, employee feedback forms, and employee transfer requests, which are all ranked lower. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. procurement_policy.txt (was #2, rerank score 0.4943)

```text
3. Approval Limits
- Up to 50,000 rupees: department manager.
- 50,001 to 5,00,000 rupees: department head.
- Above 5,00,000 rupees: Chief Financial Officer.

4. Quotations
Purchases above 1,00,000 rupees need at least three quotations. A single source purchase needs a justification on form PR-SS-02.

5. Vendor Onboarding
New vendors submit tax registration, bank proof and a signed code of conduct on form VND-01. Onboarding takes 7 working days.
```

#### ❌ 2. procurement_policy.txt (was #1, rerank score 0.2323)

```text
Category: Procurement
Document Title: Purchasing and Vendor Management Policy (FIN-PR-401)

1. When This Applies
Use this process for any purchase of goods or services made on behalf of the company. Travel bookings follow the travel policy instead.

2. Purchase Request
Every purchase starts with form PR-REQ-01. A purchase order number beginning with PO must be issued before the vendor starts work.
```

#### ❌ 3. grievance_redressal.txt (was #7, rerank score 0.1321)

```text
4. Escalation - Level 2
An employee who is not satisfied with the Level 1 outcome can escalate using form FRM-GR-02 within 7 working days. The Grievance Committee, chaired by the department head, gives a decision within 15 working days.

5. Final Appeal - Level 3
The final appeal goes to the Chief People Officer using form FRM-GR-03. The decision, given within 21 working days, is binding.
```

#### ❌ 4. performance_review.txt (was #6, rerank score 0.1192)

```text
2. Review Components
The final rating combines three inputs: manager assessment (60 percent), peer feedback (20 percent) and self-assessment (20 percent). Each employee must nominate at least 4 peers for feedback. Peers are nominated on form FRM-PF-02.
```

#### ❌ 5. relocation_transfer.txt (was #15, rerank score 0.1067)

```text
5. Employee Requested Transfer
An employee must have spent 18 months at the current location and hold a rating of at least 3. The request is raised on form FRM-MB-02. No relocation package is paid for a transfer the employee asked for.

6. Relocation Leave
A company initiated transfer comes with 4 working days of paid relocation leave, leave code RL, which does not reduce annual leave.
```

---

## ✅ ID-15 (identifier)

**Input:** What does the panel error AV-21 indicate?

**Expected output:** AV-21 means the camera firmware is updating, which takes about 5 minutes.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly corresponds to the information in node 5, confirming that AV-21 indicates a firmware update lasting approximately 5 minutes. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node directly addresses the question about the AV-21 panel error, stating that 'If it shows AV-21, the camera firmware is updating and takes about 5 minutes.' This clear and relevant information is ranked highest, while the subsequent nodes discuss unrelated topics such as VPN errors, security incidents, software licenses, and employee performance ratings, which are all irrelevant to the AV-21 error. Their lower rankings reflect their lack of relevance, ensuring that the score remains perfect. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. meeting_rooms_av.txt (was #2, rerank score 0.5542)

```text
4. Recurring Meetings
Recurring bookings can be made for at most 3 months at a time.

5. Video Equipment
Kaveri and Narmada have a camera bar and ceiling microphones. Press Join on the room touch panel. If the panel shows error AV-12, unplug the panel cable for 10 seconds. If it shows AV-21, the camera firmware is updating and takes about 5 minutes.

6. Whiteboards
Please photograph and wipe the whiteboard before leaving. Writing left behind may contain confidential information.
```

#### ❌ 2. it_error_codes.txt (was #1, rerank score 0.0526)

```text
Category: IT Support
Document Title: Common IT Error Codes and Fixes (IT-KB-101)

This article lists error codes employees see most often and what to do about them.

VPN-4031: The VPN certificate has expired. Open the Company Portal app, choose Renew Certificate, then restart the laptop.

VPN-4013: The VPN rejects the login because the device clock is wrong. Turn on automatic time and date and try again.
```

#### ❌ 3. security_incident_response.txt (was #14, rerank score 0.0526)

```text
3. Severity Levels
- SEV-1: active breach or customer data exposed. Response starts within 15 minutes and leadership is told within 1 hour.
- SEV-2: confirmed compromise of one system or account. Response starts within 1 hour.
- SEV-3: suspicious activity without confirmed harm. Response within 8 hours.
- SEV-4: policy violation with no security impact. Reviewed within 5 working days.
```

#### ❌ 4. it_error_codes.txt (was #4, rerank score 0.0454)

```text
LIC-404: A software licence is missing. Raise a REQ-SW ticket with the product name and cost centre.

If none of these fixes work, call the service desk on extension 4357 and quote the error code. Priority 1 issues, where a person cannot work at all, are picked up within 30 minutes. Priority 3 issues are answered within 2 working days.
```

#### ❌ 5. performance_review.txt (was #5, rerank score 0.044)

```text
3. Rating Scale
- 5 - Outstanding
- 4 - Exceeds Expectations
- 3 - Meets Expectations
- 2 - Needs Improvement
- 1 - Unsatisfactory
Ratings are calibrated by a department panel so that no more than 10 percent of employees receive a rating of 5. This cap is clause PF-3.4.
```

---

## ✅ MIX-01 (mixed)

**Input:** I'm leaving the company. Which clause goes with FRM-LV-10, and how is my unused leave paid out?

**Expected output:** The clause is LV-6.3. Encashment is calculated as basic salary divided by 30, times the number of unused days, up to a maximum of 30 days.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because every aspect of the expected output is perfectly aligned with the information provided in node 1 of the retrieval context, confirming a complete and accurate match. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the relevant node provides a clear and direct answer regarding the encashment of unused leave, stating that 'Encashment is calculated on basic salary: (basic salary / 30) x number of unused days. A maximum of 30 days can be encashed.' This node is ranked first, ensuring it is prioritized over the irrelevant nodes, which discuss topics such as unpaid leave, maternity leave, sick leave policies, and annual leave without encashment details. These irrelevant nodes are ranked lower as they do not address the specific inquiry about leave encashment. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 2 of 2 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. leave_policy.txt (was #1, rerank score 0.6654)

```text
6. Leave Encashment
Only annual leave can be encashed, and only at the time of separation. Encashment is calculated on basic salary: (basic salary / 30) x number of unused days. A maximum of 30 days can be encashed. The claim is raised on form FRM-LV-10 under clause LV-6.3.
```

#### ❌ 2. leave_policy.txt (was #2, rerank score 0.3174)

```text
7. Unpaid Leave
Leave without pay may be granted for up to 90 days in the entire career with the company, for reasons such as higher studies or a family emergency. It requires approval from the department head and HR. Apply using form FRM-LV-07; the payroll code is LWP.

8. How to Apply
All leave requests must be submitted through the HR portal under "My Leave". Approval or rejection is communicated within 2 working days.
```

#### ❌ 3. maternity_paternity_leave.txt (was #8, rerank score 0.2379)

```text
6. Job Protection
An employee on maternity, paternity or adoption leave cannot be terminated, demoted or have their pay reduced because of the leave. They return to the same or an equivalent role. This protection is set out in clause LV2-6.1.
```

#### ❌ 4. leave_policy.txt (was #4, rerank score 0.2309)

```text
3. Sick Leave
Employees receive 12 days of paid sick leave per year. Sick leave cannot be carried forward and cannot be encashed. The leave code for sick leave is SL.
A medical certificate from a registered practitioner is mandatory if sick leave exceeds 2 consecutive working days. Upload it with form FRM-LV-02.
Employees must inform their manager before 10:00 AM on the first day of absence.
```

#### ❌ 5. leave_policy.txt (was #9, rerank score 0.2254)

```text
2. Annual (Earned) Leave
Every full-time employee is entitled to 24 days of paid annual leave per calendar year. Leave accrues at 2 days per completed month of service. Employees who join mid-year receive leave on a pro-rata basis. Annual leave is recorded with leave code AL.
Up to 10 unused annual leave days can be carried forward to the next year. Carried-forward leave that is not used by 31 March expires.
```

---

## ✅ MIX-02 (mixed)

**Input:** My account shows AUTH-2201 after I mistyped my password a few times. How long until I can get in again?

**Expected output:** The account is locked after 5 failed attempts and unlocks by itself after 30 minutes, or the service desk can unlock it at once.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly reflects the information provided in the first node of the retrieval context, confirming the accuracy and relevance of the content. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the relevant node (first node) provides a clear and direct answer regarding the account lockout duration, stating that it unlocks after 30 minutes or can be unlocked by the service desk. The subsequent nodes, ranked lower, discuss unrelated topics such as security incident severity, password rules, access management, and breach notifications, which do not address the user's question about account lockout. This clear distinction in relevance justifies the perfect score. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. it_error_codes.txt (was #1, rerank score 0.6049)

```text
AUTH-2201: The account is locked after 5 failed password attempts. It unlocks by itself after 30 minutes, or the service desk can unlock it at once.

AUTH-2210: The multi-factor authentication device is not recognised. Register the new phone using ticket type REQ-MFA.

MAIL-507: The mailbox is full. The limit is 50 GB. Archive older messages or empty the deleted items folder.
```

#### ❌ 2. security_incident_response.txt (was #7, rerank score 0.1471)

```text
3. Severity Levels
- SEV-1: active breach or customer data exposed. Response starts within 15 minutes and leadership is told within 1 hour.
- SEV-2: confirmed compromise of one system or account. Response starts within 1 hour.
- SEV-3: suspicious activity without confirmed harm. Response within 8 hours.
- SEV-4: policy violation with no security impact. Reviewed within 5 working days.
```

#### ❌ 3. security_incident_response.txt (was #3, rerank score 0.0953)

```text
7. Password Rules
Passwords must be at least 14 characters. They are changed only when compromise is suspected, not on a fixed schedule.

8. Training
Security awareness training is repeated every 12 months, and simulated phishing tests run every quarter.
```

#### ❌ 4. access_management.txt (was #5, rerank score 0.0863)

```text
6. Joiners, Movers and Leavers
Joiners receive the baseline bundle BND-01 with mail, chat and the intranet. When someone changes team, old access is removed within 7 days. Leaver accounts are disabled at 6:00 PM on the last working day.

7. Shared Accounts
Shared accounts are not allowed. Service accounts must have a named owner and their secrets are stored in the vault.

8. Remote Access to Production
Production access from outside the office requires the VPN and a hardware security key.
```

#### ❌ 5. employee_data_privacy.txt (was #8, rerank score 0.0839)

```text
7. Breach Notification
Anyone who suspects personal data has been exposed must report it to privacy@acme-example.com within 4 hours of noticing it. The Data Protection Officer informs affected employees within 72 hours.

8. Monitoring
CCTV footage is stored for 30 days. System logs are stored for 180 days. Personal messaging apps on personal phones are never monitored.
```

---

## ✅ MIX-03 (mixed)

**Input:** I want to file FRM-GR-01 about unfair treatment. How soon after the event must I do it?

**Expected output:** Under clause GR-3.1 the grievance must be filed within 30 days of the event.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the first sentence directly aligns with the information provided in node 1 of the retrieval context, confirming the requirement for filing a grievance within 30 days. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node directly addresses the filing timeline for grievances, stating that 'Clause GR-3.1 requires the filing to happen within 30 days of the event,' making it highly relevant. The subsequent nodes, ranked lower, discuss unrelated topics such as escalation procedures, written complaints, cashless hospitalization claims, and expense claims, which do not provide any information relevant to the filing timeline for grievances, thus justifying their lower ranking. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 2 of 2 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. grievance_redressal.txt (was #1, rerank score 0.5453)

```text
2. Informal Resolution
Employees are encouraged to first raise the concern directly with the person involved or with their reporting manager. The manager should respond within 5 working days.

3. Formal Grievance - Level 1
If the informal route does not work, the employee files form FRM-GR-01 with the HR Business Partner. The HR Business Partner acknowledges it within 2 working days and resolves it within 10 working days. Clause GR-3.1 requires the filing to happen within 30 days of the event.
```

#### ❌ 2. grievance_redressal.txt (was #3, rerank score 0.5224)

```text
4. Escalation - Level 2
An employee who is not satisfied with the Level 1 outcome can escalate using form FRM-GR-02 within 7 working days. The Grievance Committee, chaired by the department head, gives a decision within 15 working days.

5. Final Appeal - Level 3
The final appeal goes to the Chief People Officer using form FRM-GR-03. The decision, given within 21 working days, is binding.
```

#### ❌ 3. anti_harassment_policy.txt (was #5, rerank score 0.3259)

```text
4. How to File a Complaint
A written complaint can be sent to ic@acme-example.com or handed to any IC member within 3 months of the incident. The written complaint uses form FRM-IC-01. The IC can extend this by another 3 months if there are valid reasons. If the complainant cannot write, the IC helps record it.
```

#### ❌ 4. benefits_and_insurance.txt (was #4, rerank score 0.1824)

```text
2. Cashless Hospitalisation
Cashless treatment is available at network hospitals. The insurance card is sent to the registered email within 15 days of joining. For non-network hospitals, claims must be filed within 30 days of discharge. Reimbursement claims use form FRM-BN-05.
```

#### ❌ 5. expense_reimbursement.txt (was #12, rerank score 0.153)

```text
8. Claim Submission
Expense claims must be submitted within 30 days of the expense through the Expense portal, with original receipts for any item above 500 rupees. Late claims beyond 60 days will not be reimbursed. The expense claim form is FRM-EXP-12.

9. Reimbursement Timeline
Approved claims are paid within 10 working days, along with the next payroll or as a separate transfer.
```

---

## ✅ MIX-04 (mixed)

**Input:** I forgot to swipe yesterday. How long do I have to raise FRM-AT-05, and how often can I do this?

**Expected output:** FRM-AT-05 must be raised within 3 working days, and at most 4 regularisation requests are allowed per month.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the expected output directly aligns with the information provided in the node(s) in retrieval context, clearly stating the time frame for raising FRM-AT-05 and the limit on regularisation requests. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the relevant node (first node) provides a clear and direct answer to the question about raising FRM-AT-05, stating that 'the employee raises form FRM-AT-05 within 3 working days' and 'at most 4 regularisation requests are allowed per month.' The irrelevant nodes, ranked lower, discuss topics such as intern conversion, adoption leave, flexible start times, and leave during the notice period, which do not pertain to the question, ensuring they are appropriately ranked lower. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. attendance_timekeeping.txt (was #1, rerank score 0.7549)

```text
4. Missed Punch and Regularisation
If a swipe is missed, the employee raises form FRM-AT-05 within 3 working days. At most 4 regularisation requests are allowed per month.

5. Half Day
Working at least 4 hours but less than 6 hours is recorded as a half day, with attendance code HD.
```

#### ❌ 2. contractor_intern_policy.txt (was #10, rerank score 0.3099)

```text
8. Conversion to Full Time
An intern with a rating of at least 4 may receive a pre-placement offer, raised on form FRM-CW-03, at least 30 days before the internship ends.

9. Access
Contractor access badges are valid for 90 days at a time and must be renewed by the sponsoring manager.
```

#### ❌ 3. maternity_paternity_leave.txt (was #9, rerank score 0.152)

```text
3. Adoption Leave
Employees adopting a child below 3 years of age are entitled to 12 weeks of paid adoption leave, regardless of gender, starting from the date the child is handed over. Adoption leave has leave code ADL, form FRM-AD-05.
```

#### ❌ 4. attendance_timekeeping.txt (was #5, rerank score 0.1471)

```text
8. Exceptions
Employees with medical or caregiving needs can request flexible start times between 7:30 AM and 11:00 AM using form FRM-AT-09. Approval is valid for 6 months and then reviewed.
```

#### ❌ 5. exit_and_resignation.txt (was #8, rerank score 0.1413)

```text
3. Leave During Notice Period
Employees cannot take more than 5 days of leave during the notice period. Leave beyond this is treated as unpaid and extends the last working day.

4. Knowledge Transfer
Employees must hand over work, documents and access to the nominated successor during the notice period. A handover document must be signed off by the manager. The handover document is form FRM-SEP-05.
```

---

## ✅ MIX-05 (mixed)

**Input:** What does the company spend on moving my household goods, and which form do I use, FRM-MB-07 or FRM-MB-02?

**Expected output:** Moving household goods is covered at actual cost up to 75,000 rupees, and relocation costs are claimed on FRM-MB-07.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because every part of the expected output directly corresponds to the relevant nodes in the retrieval context, specifically the first node regarding the cost coverage and the fourth node about the claims process. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because all relevant nodes are ranked higher than the irrelevant nodes. The first node provides clear information about the spending on moving household goods, stating that 'Packing and moving of household goods: actual cost up to 75,000 rupees,' while the second node directly addresses the form to use, mentioning 'Relocation costs are claimed on form FRM-MB-07.' The irrelevant nodes, ranked third to fifth, discuss topics unrelated to the question, such as employee transfer conditions, tax equalization, and dependants, which do not contribute to answering the user's inquiry. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 2 of 2 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. relocation_transfer.txt (was #1, rerank score 0.5908)

```text
3. Relocation Package
- Packing and moving of household goods: actual cost up to 75,000 rupees.
- Vehicle transport: up to 15,000 rupees.
- Temporary accommodation: up to 14 nights at the destination.
- Settling-in allowance: one month of basic salary, paid with the first salary at the new location.

4. Claims
Relocation costs are claimed on form FRM-MB-07 within 60 days of joining the new location. Original invoices are needed for all amounts.
```

#### ❌ 2. relocation_transfer.txt (was #2, rerank score 0.4201)

```text
5. Employee Requested Transfer
An employee must have spent 18 months at the current location and hold a rating of at least 3. The request is raised on form FRM-MB-02. No relocation package is paid for a transfer the employee asked for.

6. Relocation Leave
A company initiated transfer comes with 4 working days of paid relocation leave, leave code RL, which does not reduce annual leave.
```

#### ❌ 3. international_assignment.txt (was #4, rerank score 0.1981)

```text
6. Tax
Tax equalisation under clause MB-6.2 ensures that the employee pays no more tax than they would have paid at home.

7. Return
Repatriation planning starts 6 months before the assignment ends. The company pays the return flight and moving of up to 500 kilograms of personal goods.

8. Service Commitment
Long term assignees agree to stay with the company for 12 months after returning.
```

#### ❌ 4. international_assignment.txt (was #5, rerank score 0.15)

```text
4. Dependants
Dependants are supported only on long term assignments, using form FRM-VS-04. The company pays their visa fees and one economy return flight per year.

5. Allowances
Short term assignees receive a daily living allowance instead of a salary change. Long term assignees receive a host country salary plus a housing allowance fixed by destination band: DB1, DB2 or DB3.
```

#### ❌ 5. exit_and_resignation.txt (was #9, rerank score 0.149)

```text
5. Exit Interview
HR conducts an exit interview in the last week. Feedback is confidential and used to improve the workplace.

6. Clearance
Before the last day, employees must return the laptop, access card and any other company assets and obtain no-dues clearance from IT, Finance, Admin and the manager. The no-dues clearance form is FRM-SEP-07.
```

---

## ❌ MIX-06 (mixed)

**Input:** I'm on an LTA and want my family with me. Which form do I need and what is paid for them?

**Expected output:** Use form FRM-VS-04. The company pays the dependants' visa fees and one economy return flight per year.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence directly references 'form FRM-VS-04', which is clearly mentioned in node 4 of the retrieval context, establishing a perfect match. |
| ❌ FAIL | Contextual Precision | 0.50 | 0.70 | The score is 0.50 because while the relevant node (rank 2) provides a clear answer regarding the form needed and the costs covered for dependants, there are multiple irrelevant nodes (ranks 1, 3, 4, and 5) that discuss unrelated topics such as health insurance and leave policies. These irrelevant nodes dilute the overall precision, preventing a higher score. |
| info | Hit rate | 1.00 | - | Evidence found at rank 2 of 5. |
| info | MRR | 0.50 | - | First chunk with evidence is at rank 2, so 1/2. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ❌ 1. benefits_and_insurance.txt (was #4, rerank score 0.1859)

```text
1. Group Health Insurance
All employees are covered under the group medical insurance from the date of joining. The sum insured is 5 lakh rupees per family per year. The group health policy number is GHI-7781. Cover includes the employee, spouse and up to 2 dependent children. Parents can be added by paying an additional premium through payroll. Parents are added with form FRM-BN-02.
```

#### ✅ 2. international_assignment.txt (was #1, rerank score 0.17)

```text
4. Dependants
Dependants are supported only on long term assignments, using form FRM-VS-04. The company pays their visa fees and one economy return flight per year.

5. Allowances
Short term assignees receive a daily living allowance instead of a salary change. Long term assignees receive a host country salary plus a housing allowance fixed by destination band: DB1, DB2 or DB3.
```

#### ❌ 3. leave_policy.txt (was #8, rerank score 0.1441)

```text
7. Unpaid Leave
Leave without pay may be granted for up to 90 days in the entire career with the company, for reasons such as higher studies or a family emergency. It requires approval from the department head and HR. Apply using form FRM-LV-07; the payroll code is LWP.

8. How to Apply
All leave requests must be submitted through the HR portal under "My Leave". Approval or rejection is communicated within 2 working days.
```

#### ❌ 4. relocation_transfer.txt (was #14, rerank score 0.1225)

```text
3. Relocation Package
- Packing and moving of household goods: actual cost up to 75,000 rupees.
- Vehicle transport: up to 15,000 rupees.
- Temporary accommodation: up to 14 nights at the destination.
- Settling-in allowance: one month of basic salary, paid with the first salary at the new location.

4. Claims
Relocation costs are claimed on form FRM-MB-07 within 60 days of joining the new location. Original invoices are needed for all amounts.
```

#### ❌ 5. relocation_transfer.txt (was #10, rerank score 0.12)

```text
5. Employee Requested Transfer
An employee must have spent 18 months at the current location and hold a rating of at least 3. The request is raised on form FRM-MB-02. No relocation package is paid for a transfer the employee asked for.

6. Relocation Leave
A company initiated transfer comes with 4 working days of paid relocation leave, leave code RL, which does not reduce annual leave.
```

---

## ✅ MIX-07 (mixed)

**Input:** Under FAC-SEC-302, what kind of badge will my vendor get and can they move around freely?

**Expected output:** Vendors get yellow badges and work in a fixed area.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence about vendors getting yellow badges directly aligns with the information in node 2, which states that 'Yellow badges are for vendors working in a fixed area...'. This clear connection supports the accuracy of the output. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node provides a clear and direct answer regarding the type of badge a vendor will receive, stating that 'Yellow badges are for vendors working in a fixed area.' The subsequent nodes, ranked lower, do not contribute relevant information about vendor badges or their movement, as they focus on unrelated topics such as intern access and IT security. This clear distinction in relevance supports the high score. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. visitor_security.txt (was #1, rerank score 0.5955)

```text
Category: Facilities
Document Title: Visitor and Physical Security Procedure (FAC-SEC-302)

1. Pre-Registration
Hosts register visitors in the GuestPass system at least 24 hours before the visit.

2. Badge Colours
Red badges are for visitors who must be escorted at all times. Yellow badges are for vendors working in a fixed area. Blue badges are for auditors.
```

#### ❌ 2. visitor_security.txt (was #2, rerank score 0.1667)

```text
6. Tailgating
Never hold the door for someone without a badge. Ask them politely to go to reception.

7. Children and Pets
Children may visit only on announced family days. Pets are not allowed, apart from service animals.

8. Equipment Leaving the Building
Any equipment other than your own laptop needs a gate pass, form FAC-GP-09, signed by the asset owner.

9. Visitor Records
Visitor logs are retained for 90 days.
```

#### ❌ 3. contractor_intern_policy.txt (was #10, rerank score 0.0967)

```text
8. Conversion to Full Time
An intern with a rating of at least 4 may receive a pre-placement offer, raised on form FRM-CW-03, at least 30 days before the internship ends.

9. Access
Contractor access badges are valid for 90 days at a time and must be renewed by the sponsoring manager.
```

#### ❌ 4. access_management.txt (was #4, rerank score 0.0888)

```text
Category: IT Security
Document Title: System Access Request Procedure (SEC-AC-202)

1. Principle
People get the least access needed to do their job.

2. Requesting Access
Raise a ticket of type REQ-ACC in the service portal, naming the system, the role and the business reason. The line manager approves first and the system owner second.
```

#### ❌ 5. visitor_security.txt (was #3, rerank score 0.0839)

```text
3. Arrival
Visitors show a government photo ID at reception, sign the confidentiality acknowledgement FAC-NDA-01, and wait for their host.

4. Restricted Zones
The server room and the finance records room are restricted zones. Entry is logged and limited to people on the approved list, form FAC-ZN-04.

5. Lost Access Card
Tell the security desk immediately. The card is blocked, and a replacement costs 300 rupees.
```

---

## ✅ MIX-08 (mixed)

**Input:** I need BRK access to fix something urgently. How long does it last and is it checked afterwards?

**Expected output:** BRK break glass access is limited to 60 minutes and is reviewed the next day.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the sentence perfectly matches the information provided in node 1 of the retrieval context, confirming its accuracy and relevance. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node provides a clear and direct answer regarding the duration and review process of BRK access, while all subsequent nodes are irrelevant to the inquiry about BRK access. Specifically, the first node states that 'BRK: break glass emergency access, limited to 60 minutes and reviewed the next day,' making it highly relevant. In contrast, the second node discusses loss or theft, the third node covers software installation, the fourth node mentions software licenses, and the fifth node relates to engineering change management, none of which address the user's urgent question. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 1 of 1 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. access_management.txt (was #1, rerank score 0.4783)

```text
3. Role Codes
- RO: read only.
- RW: read and write.
- ADM: administrator, which also needs security team approval.
- BRK: break glass emergency access, limited to 60 minutes and reviewed the next day.

4. Turnaround
Standard requests are completed within 2 working days. Production database access takes up to 5 working days.

5. Review
System owners review all access every quarter. Accounts unused for 45 days are disabled.
```

#### ❌ 2. it_device_policy.txt (was #4, rerank score 0.1422)

```text
4. Loss or Theft
Report a lost or stolen device to the service desk within 2 hours. The device is wiped remotely. A police report is needed for stolen equipment.

5. Damage
Accidental damage is repaired at no cost the first time in a 2 year period. Repeated damage may be charged at up to 10,000 rupees.

6. Personal Phones
Personal phones can access mail and chat only after enrolling in device management. The company can wipe the work profile but cannot see personal photos or messages.
```

#### ❌ 3. it_device_policy.txt (was #6, rerank score 0.1009)

```text
7. Software Installation
Employees do not have administrator rights. Temporary admin access is requested with ticket type REQ-ADM and lasts 4 hours.

8. USB Storage
USB storage devices are blocked by default. An exception is valid for 14 days.

9. Return
Devices are returned to the IT stores counter, which issues receipt ITF-RET-01.
```

#### ❌ 4. it_error_codes.txt (was #7, rerank score 0.0888)

```text
LIC-404: A software licence is missing. Raise a REQ-SW ticket with the product name and cost centre.

If none of these fixes work, call the service desk on extension 4357 and quote the error code. Priority 1 issues, where a person cannot work at all, are picked up within 30 minutes. Priority 3 issues are answered within 2 working days.
```

#### ❌ 5. software_release_process.txt (was #3, rerank score 0.077)

```text
Category: Engineering
Document Title: Software Release and Change Management (ENG-REL-501)

1. Release Calendar
Regular releases go out every second Tuesday. A code freeze starts 2 days before each release.

2. Change Types
- CHG-STD: standard, pre-approved, low risk change.
- CHG-NRM: normal change, reviewed by the Change Advisory Board on Mondays.
- CHG-EMG: emergency change to fix a live outage, approved by the on-call engineering manager and reviewed afterwards.
```

---

## ✅ MIX-09 (mixed)

**Input:** We are buying equipment worth 3 lakh rupees. Who approves it on PR-REQ-01 and how many quotes are needed?

**Expected output:** The department head approves purchases from 50,001 to 5,00,000 rupees, and purchases above 1,00,000 rupees need at least three quotations.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because all key details in the expected output are directly supported by the relevant nodes in the retrieval context, confirming a perfect alignment. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because all relevant nodes are ranked higher than the irrelevant nodes. The first node provides crucial information stating that '50,001 to 5,00,000 rupees: department head' directly answers who approves the purchase, while the second node mentions that 'Purchases above 1,00,000 rupees need at least three quotations,' addressing the number of quotes needed. The irrelevant nodes, starting from the third node, do not contribute to the procurement process, with the third node stating that 'System Access Request Procedure' is irrelevant, the fourth node mentioning 'Loss or Theft' policies, and the fifth node discussing a software license issue, all of which do not pertain to the approval or quotation requirements. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 2 of 2 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. procurement_policy.txt (was #1, rerank score 0.54)

```text
3. Approval Limits
- Up to 50,000 rupees: department manager.
- 50,001 to 5,00,000 rupees: department head.
- Above 5,00,000 rupees: Chief Financial Officer.

4. Quotations
Purchases above 1,00,000 rupees need at least three quotations. A single source purchase needs a justification on form PR-SS-02.

5. Vendor Onboarding
New vendors submit tax registration, bank proof and a signed code of conduct on form VND-01. Onboarding takes 7 working days.
```

#### ❌ 2. procurement_policy.txt (was #2, rerank score 0.1144)

```text
Category: Procurement
Document Title: Purchasing and Vendor Management Policy (FIN-PR-401)

1. When This Applies
Use this process for any purchase of goods or services made on behalf of the company. Travel bookings follow the travel policy instead.

2. Purchase Request
Every purchase starts with form PR-REQ-01. A purchase order number beginning with PO must be issued before the vendor starts work.
```

#### ❌ 3. access_management.txt (was #13, rerank score 0.0748)

```text
Category: IT Security
Document Title: System Access Request Procedure (SEC-AC-202)

1. Principle
People get the least access needed to do their job.

2. Requesting Access
Raise a ticket of type REQ-ACC in the service portal, naming the system, the role and the business reason. The line manager approves first and the system owner second.
```

#### ❌ 4. it_device_policy.txt (was #10, rerank score 0.0716)

```text
4. Loss or Theft
Report a lost or stolen device to the service desk within 2 hours. The device is wiped remotely. A police report is needed for stolen equipment.

5. Damage
Accidental damage is repaired at no cost the first time in a 2 year period. Repeated damage may be charged at up to 10,000 rupees.

6. Personal Phones
Personal phones can access mail and chat only after enrolling in device management. The company can wipe the work profile but cannot see personal photos or messages.
```

#### ❌ 5. it_error_codes.txt (was #3, rerank score 0.0716)

```text
LIC-404: A software licence is missing. Raise a REQ-SW ticket with the product name and cost centre.

If none of these fixes work, call the service desk on extension 4357 and quote the error code. Priority 1 issues, where a person cannot work at all, are picked up within 30 minutes. Priority 3 issues are answered within 2 working days.
```

---

## ✅ MIX-10 (mixed)

**Input:** I was hurt while working. What leave does WIL give me, and which form logs the accident?

**Expected output:** WIL is paid injury leave for up to 90 days on a doctor's certificate and does not reduce sick leave. The injury is logged on form FRM-HS-01 within 24 hours.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the information about WIL and the logging of the injury is directly supported by the 6th node in the retrieval context, confirming the accuracy and relevance of the expected output. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the first node provides a clear and direct answer regarding the leave associated with injury, stating that 'An employee hurt while doing company work receives paid injury leave, leave code WIL, for up to 90 days on a doctor's certificate.' This relevance is not diminished by the subsequent nodes, which are ranked lower as they discuss unrelated topics such as sick leave, unpaid leave, interim relief, and life insurance, none of which address the inquiry about injury leave or accident logging. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 0.50 | - | 1 of 2 evidence sentence(s) retrieved. Missing: "Every injury or near miss is logged on form FRM-HS-01 within 24 hours." |

### Retrieved chunks

#### ✅ 1. workplace_health_safety.txt (was #1, rerank score 0.5974)

```text
5. Ergonomics
Employees can request an ergonomic assessment using form FRM-HS-08. Recommended chairs or keyboards are supplied within 15 working days.

6. Work Related Injury Leave
An employee hurt while doing company work receives paid injury leave, leave code WIL, for up to 90 days on a doctor's certificate. It does not reduce sick leave.

7. Pandemic and Illness
Anyone with a contagious illness must stay home. Managers cannot insist on office attendance in that case.
```

#### ❌ 2. leave_policy.txt (was #4, rerank score 0.17)

```text
3. Sick Leave
Employees receive 12 days of paid sick leave per year. Sick leave cannot be carried forward and cannot be encashed. The leave code for sick leave is SL.
A medical certificate from a registered practitioner is mandatory if sick leave exceeds 2 consecutive working days. Upload it with form FRM-LV-02.
Employees must inform their manager before 10:00 AM on the first day of absence.
```

#### ❌ 3. leave_policy.txt (was #8, rerank score 0.1403)

```text
7. Unpaid Leave
Leave without pay may be granted for up to 90 days in the entire career with the company, for reasons such as higher studies or a family emergency. It requires approval from the department head and HR. Apply using form FRM-LV-07; the payroll code is LWP.

8. How to Apply
All leave requests must be submitted through the HR portal under "My Leave". Approval or rejection is communicated within 2 working days.
```

#### ❌ 4. anti_harassment_policy.txt (was #14, rerank score 0.1348)

```text
6. Interim Relief
During the inquiry, the complainant can request a transfer, up to 3 months of leave, or a change in the reporting line. Interim relief is requested on form FRM-IC-03. This leave is in addition to the leave the employee already has.

7. Confidentiality
The identities of the complainant, respondent and witnesses, and details of the inquiry, are strictly confidential. Disclosure is a punishable offence.
```

#### ❌ 5. benefits_and_insurance.txt (was #12, rerank score 0.116)

```text
3. Group Term Life Insurance
Every employee is covered for 3 times annual fixed pay, paid to the nominee in the event of death while in service. The life cover policy number is GTL-3320, and the nominee is declared on form FRM-BN-07.

4. Personal Accident Cover
Accidental death or permanent total disability is covered up to 10 lakh rupees. The accident policy number is GPA-5146.
```

---

## ✅ MIX-11 (mixed)

**Input:** I have OC-P this weekend. What do I earn per day and how quickly must I respond to an alert?

**Expected output:** Primary on-call pays 3,000 rupees per weekend day, and an alert must be acknowledged within 15 minutes.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because every detail in the expected output is perfectly matched with the information from the nodes in retrieval context, specifically the first node about payment and the fourth node regarding alert acknowledgment. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because all relevant nodes are ranked higher than the irrelevant nodes. The first node provides clear information about earnings, stating that 'Primary on-call (duty code OC-P) pays 1,500 rupees per weekday and 3,000 rupees per weekend day,' directly answering the question about earnings. The second node confirms the response time, mentioning that 'the primary person acknowledges an alert within 15 minutes.' The irrelevant nodes, ranked lower, discuss topics unrelated to the on-call duty or alert response, such as grievance procedures and IT security incidents, ensuring that the relevant information is prioritized. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 2 of 2 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. shift_oncall_allowance.txt (was #1, rerank score 0.7098)

```text
3. On-Call Duty
Primary on-call (duty code OC-P) pays 1,500 rupees per weekday and 3,000 rupees per weekend day. Secondary on-call (duty code OC-S) pays half of these amounts.

4. Response Expectations
The primary person acknowledges an alert within 15 minutes. If there is no acknowledgement, the alert moves to the secondary person.

5. Rest Rules
Clause SH-5.1 requires at least 11 hours of rest between two shifts. Nobody may be scheduled for more than 6 consecutive night shifts.
```

#### ❌ 2. compensation_and_payroll.txt (was #8, rerank score 0.046)

```text
5. Overtime and Compensatory Off
Employees in grades L1 to L3 who work on a weekly off or public holiday receive a compensatory off, to be availed within 60 days. Overtime is not paid in cash. Employees at L4 and above are not eligible for compensatory off. Comp off uses leave code CO and form FRM-CO-04.

6. Provident Fund
The company and employee each contribute 12 percent of basic salary to the Provident Fund. Employees can opt for additional voluntary contributions.
```

#### ❌ 3. grievance_redressal.txt (was #7, rerank score 0.0434)

```text
2. Informal Resolution
Employees are encouraged to first raise the concern directly with the person involved or with their reporting manager. The manager should respond within 5 working days.

3. Formal Grievance - Level 1
If the informal route does not work, the employee files form FRM-GR-01 with the HR Business Partner. The HR Business Partner acknowledges it within 2 working days and resolves it within 10 working days. Clause GR-3.1 requires the filing to happen within 30 days of the event.
```

#### ❌ 4. security_incident_response.txt (was #10, rerank score 0.0373)

```text
Category: IT Security
Document Title: Information Security Incident Response (SEC-IR-201)

1. What Is an Incident
Phishing clicks, malware alerts, lost devices, leaked passwords and unexpected access to data are all incidents.

2. How to Report
Email soc@acme-example.com or call the security hotline on extension 9111. Use the Report Phish button for suspicious mail.
```

#### ❌ 5. anti_harassment_policy.txt (was #5, rerank score 0.0351)

```text
5. Inquiry Process
- The IC acknowledges the complaint within 3 working days.
- The respondent gets a copy and 10 working days to reply.
- The inquiry must be completed within 90 days. This limit is clause POSH-5.3.
- The IC submits its report within 10 days of completing the inquiry.
- The employer must act on the recommendations within 60 days.
```

---

## ✅ MIX-12 (mixed)

**Input:** I'm on probation and want to resign. What notice applies, and which form is used, FRM-SEP-01?

**Expected output:** Employees on probation give 15 days of notice, and the resignation form is FRM-SEP-01.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because all elements of the expected output are perfectly matched with the information provided in the nodes of the retrieval context. |
| ✅ PASS | Contextual Precision | 0.92 | 0.70 | The score is 0.92 because the relevant nodes are well-ranked, with the first two nodes providing direct answers about the resignation form and notice period. However, the presence of two irrelevant nodes ranked third and fifth indicates that not all irrelevant nodes are ranked lower than the relevant ones, slightly lowering the score. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1, 2 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 2 of 2 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. exit_and_resignation.txt (was #1, rerank score 0.6316)

```text
Policy Category: Separation
Policy Title: Resignation, Notice Period and Exit Policy (HR-SP-011)
Effective Date: 1 January 2026

1. Resignation
Employees must submit their resignation in writing to their manager, with a copy to HR through the HR portal. The resignation is accepted within 5 working days. The resignation form is FRM-SEP-01.
```

#### ✅ 2. exit_and_resignation.txt (was #2, rerank score 0.4832)

```text
2. Notice Period
- Confirmed employees: 60 days
- Employees on probation: 15 days
- Senior managers (grade L7 and above): 90 days
The notice period can be bought out by paying the basic salary for the unserved days, with approval from the department head. A buyout is requested on form FRM-SEP-03 under clause SP-2.4.
Employees may request early release. It is approved only if the knowledge transfer is complete and the manager agrees.
```

#### ❌ 3. onboarding_and_probation.txt (was #8, rerank score 0.3065)

```text
5. Probation Reviews
Managers conduct review meetings at 30, 90 and 150 days. Based on the final review, probation is either confirmed, extended by up to 3 months, or the employment is terminated. The review is recorded on form FRM-ON-03 under clause ON-5.2.
```

#### ❌ 4. onboarding_and_probation.txt (was #4, rerank score 0.2674)

```text
4. Probation Period
All new employees serve a probation period of 6 months from the date of joining. During probation:
- Either side can end employment with 15 days of written notice.
- Employees get 1 day of paid leave per month, and cannot take more than 3 days of leave at a time.
- Hybrid work is not available.
```

#### ❌ 5. exit_and_resignation.txt (was #3, rerank score 0.2553)

```text
3. Leave During Notice Period
Employees cannot take more than 5 days of leave during the notice period. Leave beyond this is treated as unpaid and extends the last working day.

4. Knowledge Transfer
Employees must hand over work, documents and access to the nominated successor during the notice period. A handover document must be signed off by the manager. The handover document is form FRM-SEP-05.
```

---

## ✅ MIX-13 (mixed)

**Input:** My laptop was stolen. How fast must I tell the service desk, and is it a SEC-IR-201 security incident?

**Expected output:** A lost or stolen device must be reported to the service desk within 2 hours, and lost devices count as security incidents.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because every sentence in the expected output is directly supported by the information in the first node of the retrieval context, confirming the clarity and accuracy of the guidance provided. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because all relevant nodes are ranked higher than the irrelevant nodes. The first node provides a clear guideline, stating, 'Report a lost or stolen device to the service desk within 2 hours,' directly addressing the urgency of reporting. The second node confirms that the stolen laptop qualifies as a SEC-IR-201 security incident by stating, 'lost devices count as security incidents.' The irrelevant nodes, ranked third to fifth, do not contribute to the user's query, discussing unrelated topics such as severity levels, containment roles, and breach notifications. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1, 2 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 2 of 2 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. it_device_policy.txt (was #2, rerank score 0.5931)

```text
4. Loss or Theft
Report a lost or stolen device to the service desk within 2 hours. The device is wiped remotely. A police report is needed for stolen equipment.

5. Damage
Accidental damage is repaired at no cost the first time in a 2 year period. Repeated damage may be charged at up to 10,000 rupees.

6. Personal Phones
Personal phones can access mail and chat only after enrolling in device management. The company can wipe the work profile but cannot see personal photos or messages.
```

#### ✅ 2. security_incident_response.txt (was #1, rerank score 0.3251)

```text
Category: IT Security
Document Title: Information Security Incident Response (SEC-IR-201)

1. What Is an Incident
Phishing clicks, malware alerts, lost devices, leaked passwords and unexpected access to data are all incidents.

2. How to Report
Email soc@acme-example.com or call the security hotline on extension 9111. Use the Report Phish button for suspicious mail.
```

#### ❌ 3. security_incident_response.txt (was #8, rerank score 0.2878)

```text
3. Severity Levels
- SEV-1: active breach or customer data exposed. Response starts within 15 minutes and leadership is told within 1 hour.
- SEV-2: confirmed compromise of one system or account. Response starts within 1 hour.
- SEV-3: suspicious activity without confirmed harm. Response within 8 hours.
- SEV-4: policy violation with no security impact. Reviewed within 5 working days.
```

#### ❌ 4. security_incident_response.txt (was #3, rerank score 0.1656)

```text
4. Containment
Disconnect the affected machine from the network but do not switch it off, because memory holds evidence.

5. Roles
The Incident Commander runs the response. The Scribe keeps the timeline. The Communications Lead is the only person who speaks to customers.

6. Review
A blameless post-incident review is written within 5 working days for SEV-1 and SEV-2, using template SEC-TPL-07.
```

#### ❌ 5. employee_data_privacy.txt (was #11, rerank score 0.1624)

```text
7. Breach Notification
Anyone who suspects personal data has been exposed must report it to privacy@acme-example.com within 4 hours of noticing it. The Data Protection Officer informs affected employees within 72 hours.

8. Monitoring
CCTV footage is stored for 30 days. System logs are stored for 180 days. Personal messaging apps on personal phones are never monitored.
```

---

## ✅ MIX-14 (mixed)

**Input:** How do leave codes SL and IL differ in how much paid time each gives?

**Expected output:** SL is sick leave, with 12 paid days per year for employees. IL is intern leave, with 1 paid day for each completed month.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because both sentences in the expected output are directly supported by the corresponding nodes in the retrieval context, confirming the information about sick leave and intern leave. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because all relevant nodes are ranked higher than the irrelevant nodes. The first node provides clear information about sick leave (SL), stating 'Employees receive 12 days of paid sick leave per year', while the second node explains intern leave (IL), stating 'Interns get 1 day of paid leave for each completed month'. The subsequent nodes discuss unrelated topics such as annual leave, employee transfers, and overtime, which are ranked lower, ensuring that the relevant information is prioritized. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1, 2 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 3 of 3 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. leave_policy.txt (was #1, rerank score 0.2822)

```text
3. Sick Leave
Employees receive 12 days of paid sick leave per year. Sick leave cannot be carried forward and cannot be encashed. The leave code for sick leave is SL.
A medical certificate from a registered practitioner is mandatory if sick leave exceeds 2 consecutive working days. Upload it with form FRM-LV-02.
Employees must inform their manager before 10:00 AM on the first day of absence.
```

#### ✅ 2. contractor_intern_policy.txt (was #2, rerank score 0.2323)

```text
Policy Category: Contract Staff
Policy Title: Contractor and Intern Engagement Policy (HR-CW-017)
Effective Date: 1 January 2026

1. Scope
This policy covers interns and third party contract workers. It does not apply to full-time employees, whose leave is governed by HR-LV-001.

2. Intern Leave
Interns get 1 day of paid leave for each completed month, recorded with leave code IL. Unused intern leave lapses at the end of the internship and is never encashed.
```

#### ❌ 3. leave_policy.txt (was #3, rerank score 0.1801)

```text
2. Annual (Earned) Leave
Every full-time employee is entitled to 24 days of paid annual leave per calendar year. Leave accrues at 2 days per completed month of service. Employees who join mid-year receive leave on a pro-rata basis. Annual leave is recorded with leave code AL.
Up to 10 unused annual leave days can be carried forward to the next year. Carried-forward leave that is not used by 31 March expires.
```

#### ❌ 4. relocation_transfer.txt (was #5, rerank score 0.153)

```text
5. Employee Requested Transfer
An employee must have spent 18 months at the current location and hold a rating of at least 3. The request is raised on form FRM-MB-02. No relocation package is paid for a transfer the employee asked for.

6. Relocation Leave
A company initiated transfer comes with 4 working days of paid relocation leave, leave code RL, which does not reduce annual leave.
```

#### ❌ 5. compensation_and_payroll.txt (was #4, rerank score 0.1413)

```text
5. Overtime and Compensatory Off
Employees in grades L1 to L3 who work on a weekly off or public holiday receive a compensatory off, to be availed within 60 days. Overtime is not paid in cash. Employees at L4 and above are not eligible for compensatory off. Comp off uses leave code CO and form FRM-CO-04.

6. Provident Fund
The company and employee each contribute 12 percent of basic salary to the Provident Fund. Employees can opt for additional voluntary contributions.
```

---

## ✅ MIX-15 (mixed)

**Input:** I want to do a part-time degree. How much will FRM-LD-06 get me and what do I owe the company afterwards?

**Expected output:** Sponsorship is up to 50 percent, to a maximum of 2,00,000 rupees, with a service bond of 24 months after completion.

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Contextual Recall | 1.00 | 0.70 | The score is 1.00 because the expected output perfectly aligns with the information provided in the first node of the retrieval context, confirming the details about sponsorship and the service bond. |
| ✅ PASS | Contextual Precision | 1.00 | 0.70 | The score is 1.00 because the relevant node provides a clear answer regarding sponsorship for part-time degrees, stating that 'Confirmed employees with at least 2 years of service and a rating of 4 or above can apply for up to 50 percent sponsorship, to a maximum of 2,00,000 rupees, for part-time degree programmes relevant to the business.' This node is ranked first, while the subsequent nodes, which discuss unrelated topics such as certification support, conferences, salary advances, and nursing breaks, are ranked lower, ensuring that the relevant information is prioritized. |
| info | Hit rate | 1.00 | - | Evidence found at rank 1 of 5. |
| info | MRR | 1.00 | - | First chunk with evidence is at rank 1, so 1/1. |
| info | Evidence recall | 1.00 | - | 2 of 2 evidence sentence(s) retrieved. |

### Retrieved chunks

#### ✅ 1. learning_and_development.txt (was #1, rerank score 0.6514)

```text
5. Higher Education Sponsorship
Confirmed employees with at least 2 years of service and a rating of 4 or above can apply for up to 50 percent sponsorship, to a maximum of 2,00,000 rupees, for part-time degree programmes relevant to the business. A service bond of 24 months applies after completion. Applications use form FRM-LD-06, and the bond is covered by clause LD-5.4.
```

#### ❌ 2. learning_and_development.txt (was #4, rerank score 0.2689)

```text
4. Certification Support
The company pays the exam fee for approved certifications, such as cloud, project management and security certifications. If the employee passes, the fee is paid in full. If the employee fails, the company pays for one re-attempt only. Certification approval uses form FRM-LD-03.
Employees who leave within 12 months of receiving certification sponsorship above 20,000 rupees must repay the amount pro-rata.
```

#### ❌ 3. learning_and_development.txt (was #7, rerank score 0.1859)

```text
6. Conferences and Events
Employees can attend one external conference per year with manager approval. Travel and registration are charged against the learning budget. Employees must share learnings in a team session within 2 weeks of returning.

7. Mentoring Programme
Employees can join the 6-month mentoring programme as mentor or mentee. Matching is done every April and October. Sign up with form FRM-LD-08.
```

#### ❌ 4. compensation_and_payroll.txt (was #11, rerank score 0.1722)

```text
8. Salary Advance
Confirmed employees can request a salary advance of up to 1 month of net salary, recovered in up to 3 equal monthly instalments. Only one advance per year is allowed. Apply on form FRM-ADV-08.

9. Referral Bonus
Employees who refer a candidate who is hired receive 30,000 rupees, paid after the referred employee completes 6 months with the company. Referrals are registered on form FRM-REF-09.
```

#### ❌ 5. maternity_paternity_leave.txt (was #12, rerank score 0.152)

```text
4. Nursing Breaks and Return to Work
After returning, mothers are entitled to two nursing breaks of 20 minutes each per day until the child is 15 months old.
Employees may request a phased return: 3 days a week in office for the first 4 weeks after maternity leave, without loss of pay.

5. Creche Facility
The company reimburses up to 8,000 rupees per month towards creche expenses for children up to 4 years of age. Receipts must be submitted monthly. Creche claims go on form FRM-CR-06.
```
