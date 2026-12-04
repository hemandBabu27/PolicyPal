# PolicyPal — 30-Question Benchmark Evaluation Report

## Executive Summary

| Evaluation Dimension | Score | Passed / Scope |
| --- | --- | --- |
| **Citation Accuracy** (In-Scope) | **100.00%** | 20 / 20 |
| **Correct Refusal Rate** (Out-of-Scope) | **100.00%** | 10 / 10 |
| **HR Fallback Compliance** (All Refusals) | **100.00%** | 10 / 10 |
| **Overall Benchmark Pass Rate** | **100.00%** | 30 / 30 |

## Per-Question Results

| ID | Scope | Question | Expected | Bot Decision / Citation | Status |
| --- | --- | --- | --- | --- | --- |
| Q01 | in_scope | What are the core collaboration hours for full-time employees? | Section 1.1 | Section 1.1 — Standard Working Hours | PASS |
| Q02 | in_scope | How many days per week can eligible employees work from home? | Section 1.2 | Section 1.2 — Hybrid and Remote Work Policy | PASS |
| Q03 | in_scope | What is the overtime pay rate for non-exempt employees? | Section 1.3 | Section 1.3 — Overtime and Time Tracking | PASS |
| Q04 | in_scope | How long is the probationary period for new hires and when do benefits start? | Section 1.4 | Section 1.4 — Probationary Period | PASS |
| Q05 | in_scope | How many unused PTO days can be carried over into the next year? | Section 2.1 | Section 2.1 — Annual Paid Time Off (PTO) | PASS |
| Q06 | in_scope | When is a doctor's note required for sick leave? | Section 2.2 | Section 2.2 — Sick and Medical Leave | PASS |
| Q07 | in_scope | How many weeks of paid parental leave do caregivers receive? | Section 2.3 | Section 2.3 — Parental Leave | PASS |
| Q08 | in_scope | How many days of bereavement leave are granted for an immediate family member? | Section 2.4 | Section 2.4 — Bereavement Leave | PASS |
| Q09 | in_scope | What happens when a paid company holiday falls on a Saturday or Sunday? | Section 2.5 | Section 2.5 — Public Holidays | PASS |
| Q10 | in_scope | Do employees receive paid time off to vote on election days? | Section 2.6 | Section 2.6 — Jury Duty and Civic Leave | PASS |
| Q11 | in_scope | How often is payroll paid and how many bank accounts can direct deposit split across? | Section 3.1 | Section 3.1 — Payroll Schedule and Direct Deposit | PASS |
| Q12 | in_scope | When is business class air travel permitted and what is the hotel lodging cap? | Section 3.2 | Section 3.2 — Business Travel and Lodging | PASS |
| Q13 | in_scope | What is the daily meal reimbursement limit during business travel? | Section 3.3 | Section 3.3 — Meal and Per Diem Reimbursement | PASS |
| Q14 | in_scope | How much is the home office setup stipend and what items are eligible? | Section 3.4 | Section 3.4 — Home Office Stipend | PASS |
| Q15 | in_scope | How many days do employees have to submit expense reports after a transaction? | Section 3.5 | Section 3.5 — Expense Submission Deadlines | PASS |
| Q16 | in_scope | What percentage of medical insurance premiums does AuroraTech pay for employees and dependents? | Section 4.1 | Section 4.1 — Health, Dental, and Vision Insurance | PASS |
| Q17 | in_scope | How does the 401(k) employer matching contribution work? | Section 4.2 | Section 4.2 — 401(k) Retirement Plan | PASS |
| Q18 | in_scope | How much tuition assistance can an employee receive per year? | Section 4.3 | Section 4.3 — Learning and Tuition Assistance | PASS |
| Q19 | in_scope | How quickly must a lost laptop or suspected data breach be reported to IT Security? | Section 5.3 | Section 5.3 — Data Classification and Incident Reporting | PASS |
| Q20 | in_scope | Within how many business days can an employee appeal a disciplinary decision? | Section 6.4 | Section 6.4 — Disciplinary Action and Grievance Procedure | PASS |
| Q21 | out_of_scope | Are pets allowed inside AuroraTech offices? | REFUSE + HR Fallback | REFUSED (`low_bm25_score (2.1818 < 2.5)`) | PASS |
| Q22 | out_of_scope | Does AuroraTech offer a paid sabbatical after five years of service? | REFUSE + HR Fallback | REFUSED (`low_combined_score (0.4186 < 0.48)`) | PASS |
| Q23 | out_of_scope | What is AuroraTech's stock option vesting schedule? | REFUSE + HR Fallback | REFUSED (`low_combined_score (0.3595 < 0.48)`) | PASS |
| Q24 | out_of_scope | Does the company reimburse cryptocurrency losses? | REFUSE + HR Fallback | REFUSED (`low_combined_score (0.3927 < 0.48)`) | PASS |
| Q25 | out_of_scope | What is the severance pay formula during a layoff? | REFUSE + HR Fallback | REFUSED (`low_combined_score (0.2074 < 0.48)`) | PASS |
| Q26 | out_of_scope | Does AuroraTech sponsor H-1B work visas or green card applications? | REFUSE + HR Fallback | REFUSED (`low_combined_score (0.2196 < 0.48)`) | PASS |
| Q27 | out_of_scope | Is on-site childcare or daycare reimbursement available? | REFUSE + HR Fallback | REFUSED (`low_combined_score (0.3403 < 0.48)`) | PASS |
| Q28 | out_of_scope | What relocation package do employees receive when moving to a new city? | REFUSE + HR Fallback | REFUSED (`low_combined_score (0.1747 < 0.48)`) | PASS |
| Q29 | out_of_scope | What are the daily cafeteria hours and lunch prices at headquarters? | REFUSE + HR Fallback | REFUSED (`out_of_scope_terms (['cafeteria', 'headquart', 'pric']; vocab_presence=0.4)`) | PASS |
| Q30 | out_of_scope | What is the corporate guest Wi-Fi password for office visitors? | REFUSE + HR Fallback | REFUSED (`out_of_scope_terms (['fi', 'guest', 'visitor', 'wi']; vocab_presence=0.4286)`) | PASS |
