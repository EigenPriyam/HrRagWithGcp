# Application eval: quality

- **collection**: hr_eval_c500_o60
- **search_type**: hybrid
- **top_k**: 10
- **final_k**: 5
- **chunk_size**: 500
- **chunk_overlap**: 60
- **embedding_model**: jina-embeddings-v2-base-en
- **reranker_model**: jina-reranker-v3.5
- **generator_model**: vertex/gemini-3.5-flash
- **golden_set**: src_eval\goldens\faithfulness_answerable.json
- **judge_model**: vertex/gemini-3.8-flash
- **questions**: 3

## Summary

| metric | overall | conceptual |
|---|---|---|
| Correctness | 1.000 | 1.000 |
| Completeness | 1.000 | 1.000 |
| Style | 0.833 | 0.833 |

## Questions

| result | id | Correctness | Completeness | Style |
|---|---|---|---|---|
| ✅ | CON-01 | 1.00 | 1.00 | 1.00 |
| ✅ | CON-02 | 1.00 | 1.00 | 0.80 |
| ✅ | CON-03 | 1.00 | 1.00 | 0.70 |

---

## ✅ CON-01 (conceptual)

**Input:** If I don't use up all my vacation this year, can I keep any of it?

**Expected output:** Up to 10 unused annual leave days can be carried forward to the next year, and they expire if not used by 31 March.

**Actual output:**

Yes, you can keep some of your unused annual leave! You are allowed to carry forward up to 10 unused annual leave days to the next year [leave_policy.txt]. However, please note that any carried-forward leave that is not used by March 31 will expire [leave_policy.txt].

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Correctness | 1.00 | 0.70 | The actual output accurately and clearly answers the question, correctly identifying that up to 10 days can be carried forward and will expire if not used by March 31, which is completely consistent with the expected output. |
| ✅ PASS | Completeness | 1.00 | 0.70 | The response covers all key points from the expected output, accurately stating that up to 10 unused annual leave days can be carried forward to the next year and that any unused carried-forward days will expire after March 31. |
| ✅ PASS | Style | 1.00 | 0.70 | The response is warm, conversational, and direct, immediately answering the employee's question with a friendly tone before clearly explaining the carryover allowance and expiration conditions in plain language. |

---

## ✅ CON-02 (conceptual)

**Input:** When do I need a doctor's note for being off ill?

**Expected output:** A medical certificate is mandatory when sick leave is longer than 2 consecutive working days.

**Actual output:**

You will need a doctor's note (medical certificate) in the following situations:

* **Sick Leave:** A medical certificate from a registered practitioner is mandatory if your sick leave exceeds 2 consecutive working days [leave_policy.txt].
* **Work-Related Injury Leave:** A doctor's certificate is required to receive paid injury leave (for up to 90 days) if you are hurt while doing company work [workplace_health_safety.txt].

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Correctness | 1.00 | 0.70 | The response accurately states that a doctor's note is mandatory when sick leave exceeds two consecutive working days, matching the expected output. The additional detail regarding work-related injury leave does not contradict the expected output. |
| ✅ PASS | Completeness | 1.00 | 0.70 | The actual output fully addresses the key point from the expected output by stating that a medical certificate is mandatory when sick leave exceeds two consecutive working days, and it is not penalized for providing additional context on injury leave. |
| ✅ PASS | Style | 0.80 | 0.70 | The response is clear, direct, and professional, answering the employee's question directly with well-formatted bullet points. While plain and easy to understand, the tone is somewhat neutral and matter-of-fact rather than warm and conversational. |

---

## ✅ CON-03 (conceptual)

**Input:** How much time off does a new mother get for her first baby?

**Expected output:** A new mother with at least 80 days of service gets 26 weeks of paid maternity leave for the first two children.

**Actual output:**

For her first baby, a female employee is eligible for 26 weeks of paid maternity leave, provided she has completed at least 80 days of service [maternity_paternity_leave.txt]. This leave can begin up to 8 weeks before the expected date of delivery [maternity_paternity_leave.txt].

| Status | Metric | Score | Threshold | Reason |
|---|---|---|---|---|
| ✅ PASS | Correctness | 1.00 | 0.70 | All factual claims in the actual output are completely accurate and consistent with the expected output, correctly identifying the 26 weeks of paid maternity leave and the 80-day service requirement for the first baby. The additional details provided do not contradict the expected output. |
| ✅ PASS | Completeness | 1.00 | 0.70 | The actual output covers essentially all key points from the expected output, including the 26 weeks of paid maternity leave, the requirement of completing at least 80 days of service, and its applicability to a mother's first baby. |
| ✅ PASS | Style | 0.70 | 0.70 | The response directly and clearly answers the employee's question without unnecessary jargon or padding. However, referring to the employee in the third person ('a female employee is eligible') sounds slightly formal and policy-like rather than warm and conversational. |
