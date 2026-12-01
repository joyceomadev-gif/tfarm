# Taghini HR Management — Module Guide & End-User Manual

*Odoo 19.0 — modules: `hr_staff_management`, `hr_training_management`, `hr_background_screening`, `hr_performance_management`*

This document is an **end-user operating manual** for the HR suite. It covers employee personal data and onboarding, offboarding and final settlement, training nomination and post-training evaluation, background screening and due diligence, and performance management. It is written in the same style as the farm module guide: every screen lists the **Navigation**, the fields to **Enter**, what the system must **Expect**, and **Known issues**.

> **Scope note.** This guide covers the four HR modules. `hr_staff_management` is the foundation (employee data, onboarding, offboarding); `hr_training_management` depends on it and on `hr_performance_management`; `hr_background_screening` depends on `hr_staff_management`. Install all four together.

---

## Table of contents

1. [Test environment and conventions](#1-test-environment-and-conventions)
2. [Menu map](#2-menu-map)
3. [Part 1 — Employee personal data and onboarding](#part-1--employee-personal-data-and-onboarding)
4. [Part 2 — Offboarding, exit clearance and final settlement](#part-2--offboarding-exit-clearance-and-final-settlement)
5. [Part 3 — Training nomination and post-training evaluation](#part-3--training-nomination-and-post-training-evaluation)
6. [Part 4 — Background screening and due diligence](#part-4--background-screening-and-due-diligence)
7. [Part 5 — Performance management](#part-5--performance-management)
8. [Part 6 — Roles, permissions and security](#part-6--roles-permissions-and-security)
9. [Part 7 — Known issues and limitations](#part-7--known-issues-and-limitations)
10. [Appendix A — Data model reference](#appendix-a--data-model-reference)

---

## 1. Test environment and conventions

| Item | Requirement |
|---|---|
| Odoo | 19.0, modules `hr`, `hr_performance_management`, `hr_staff_management`, `hr_training_management`, `hr_background_screening` installed |
| Users | HR Officer, HR Manager, Farm/Line Manager, Finance Officer, Finance Manager, Screening Officer, Managing Director, ordinary employee |
| Records | At least 2 employees, 1 department, 1 job position, 1 performance cycle |
| Time | ~30 minutes for a full onboarding, ~45 minutes for a full offboarding |

### 1.1 Conventions

| Convention | Meaning |
|---|---|
| `A > B > C` | Menu path |
| *Button* | A button in the form header |
| `field` | A field label on the form |
| **Bold** | An expected value or hard requirement |
| `⚠` | Known limitation — record it, do not raise it as a new bug |

---

## 2. Menu map

Verified against the views. Use this to find any screen described later.

| Top menu | Sub-menu | Screen / model |
|---|---|---|
| **Employees** | Employees | `hr.employee` (personal data, onboarding) |
| **Staff Management** | Offboarding > Offboarding Records | `hr.offboarding.record` |
| | Offboarding > My Departmental Clearances | `hr.offboarding.dept.clearance` |
| | Configuration > Offboarding Catalogue | `hr.offboarding.catalogue` |
| | Configuration > Employee Grades | `hr.employee.grade` |
| **Performance** | Cycles | `hr.performance.cycle` |
| | Goals | `hr.performance.goal` |
| | Evaluations > Technical / Behavioural | `hr.technical.evaluation`, `hr.behavioural.evaluation` |
| | Coaching Sessions | `hr.coaching.session` |
| | Final Scorecards | `hr.final.scorecard` |
| | PIPs | `hr.performance.improvement.plan` |
| | Appeals | `hr.appeal.record` |
| | Training > Training Nominations | `hr.training.nomination` |
| | Training > Training Records | `hr.training.record` |
| | Training > Training Budgets | `hr.training.budget` |
| **Background Screening** | Screening Cases | `hr.screening.case` |
| | Verification Register | `hr.screening.check` |
| | Configuration > Screening Profile Templates | `hr.screening.template` |
| | Configuration > Screening Role Assignments | `hr.screening.role.assignment` |

---

## Part 1 — Employee personal data and onboarding

### 1.1 Create an employee with split names

**Navigation:** `Employees > Employees > New`

Enter:

| Field | Value |
|---|---|
| `Surname` | `Okafor` |
| `First Name` | `Ada` |
| `Other Names` | `Chinwe` |

**Expect:** `Full Name` / `Display Name` is composed automatically as `Okafor Ada Chinwe`. Editing any part updates the full name.

**Validate:** create an employee with only `Surname` and `First Name` — it must succeed (previously failed with a NOT NULL error).

### 1.2 Section A — Personal information

**Navigation:** open the employee → *Personal Information* tab

Enter the Section A fields: marital status, place of birth, state of origin, LGA, ethnic group, religion, height, number of children, number of dependants, residential address, nearest bus stop, permanent home address, alternate phone, personal email, alternate email. Primary phone uses the native `Phone` / `Work Phone`.

**Expect:** all fields save. `Number of Children` is validated against the dependant rows of type `child` — a mismatch is rejected.

### 1.3 Statutory, bank, education, qualifications, experience

**Navigation:** open the employee → statutory / bank / education / professional qualification / work experience tabs (or the related smart buttons).

- **Statutory:** NIN, BVN, TIN, tax state, RSA PIN, PFA, passport number, driver's licence, other ID. NIN and BVN are validated; invalid values are rejected.
- **Bank:** bank name, account type (savings/current), branch, account name, NUBAN, primary flag. NUBAN is validated.
- **Education / qualifications / experience:** institution, course, grade, from/to dates. Reversed periods are rejected; qualification year must be an integer.
- **Next of kin, dependants, emergency contacts, references, guarantors:** standard forms; references and guarantors require at least two at onboarding approval.

### 1.4 Medical and guarantor signature

**Navigation:** open the employee → *Medical* tab / *Guarantors*

- Medical: blood group, genotype, allergies, chronic conditions, physician name/phone, preferred hospital, fitness-to-work.
- Guarantor: full name, relationship, employer, designation, residential/office address, signature date, signature capture.

### 1.5 Onboarding checklist and approval

**Navigation:** open the employee → *Onboarding* tab (Section O, HR-manager view)

The checklist seeds 10 document types (CV, certificates, ID, medical, guarantor form, references, bank details, NIN/BVN, tax, statutory). Statuses: Not Submitted, Submitted, Verified, Rejected, Waived, N/A.

**Approval flow:**

1. Set `Data Consent = True`.
2. Add at least two references and two guarantors.
3. Submit and verify the required documents.
4. Click *Approve Onboarding*.

**Expect:** approval is blocked if documents are not submitted, or if references/guarantors are fewer than two. On approval, the sign-off chain (HR officer, reporting manager) is recorded with dates.

**Known issues:**
- `⚠` Section O is manager-only in the UI but any HR user can still read the checklist at model level.
- `⚠` Consent is a single boolean — no privacy notice text, timestamp, purpose or retention record.
- `⚠` No separate submission/review stages beyond the approval action.

---

## Part 2 — Offboarding, exit clearance and final settlement

### 2.1 Initiate offboarding

**Navigation:** `Staff Management > Offboarding > Offboarding Records > New`

Enter exit type (10 options: resignation, termination, retirement, redundancy, end of contract, dismissal, death, medical, transfer, other), initiation date, notice period, last working day, effective exit date, initiated by, remarks, letter attachment, employee acknowledgement, HR confirmation.

**Expect:** `Last Working Day` and `Effective Exit Date` are independent; effective before LWD is rejected. The employee is marked as exiting.

### 2.2 Handover, asset recovery and IT access

- **Handover** (`hr.offboarding.handover`): 9 item types, status, date, handed-over-by, received-by, successor officer, remarks, manager confirmation. Catalogue seeds checklist items on initiation.
- **Asset recovery** (`hr.offboarding.asset`): 13 categories, serial, dates, return status, condition, responsible officer, employee confirmation, monetary value.
- **IT access** (`hr.offboarding.it_access`): 12 access types, username, revocation datetime, IT officer, status, remarks. Late revocation requires an exception. IT clearance can start from Handover, skipping Asset Recovery by design.

### 2.3 Departmental clearance

**Navigation:** `Staff Management > Offboarding > My Departmental Clearances`

Eight departments are seeded (HR, IT, Finance, Admin, Procurement, Security, Facilities, Medical). Each line has officer, checklist text, outstanding items, status (pending/cleared/N-A), dates, comments, attachment, department-head approval.

**Expect:** only the assigned officer (or a configured group member) can clear a department; an HR officer cannot clear Finance. Clearing never auto-approves as head — head approval is a separate action.

### 2.4 Exit interview and confidentiality

**Navigation:** on the offboarding record → *Exit Interview* tab

Seven confidentiality flags plus signed declaration attachment, conducted flag, date, interviewer, reason, four feedback areas, suggestions, other-employer reason, re-employment eligibility, HR observations, form attachment.

### 2.5 Final settlement

**Navigation:** on the offboarding record → *Settlement* tab

Entitlement and recovery lines with monetary classification (monetary/non-monetary), category, amount, status, date identified, responsible department/officer, employee acknowledgement, remarks, supporting evidence. The summary computes gross entitlements, recoveries and net amount, with a 30-day due date from notice and an overdue flag.

**Expect:** completion is blocked until Finance approves the settlement summary. Amount changes are tracked. Reports: *Final Settlement Statement* renders.

### 2.6 Exceptions

**Navigation:** on the offboarding record → *Exceptions* tab

Reference, department, description, reason, value, officer, resolution, expected date, waiver, approver, documents, status, resolved date. An open exception blocks completion (after Documentation stage and at completion).

### 2.7 Completion and archival

**Navigation:** on the offboarding record → *Complete Offboarding*

**Expect:** completion requires all departments cleared or N/A, IT complete, no open exceptions, and Finance approval. On completion the employee is deactivated (archived) and a chatter message is posted. Reports: *Certificate of Service* and *Asset Return Form* render.

**Known issues:**
- `⚠` No explicit "Employee Record Status (Active/Exiting/Exited)" field — deactivation uses Odoo's `active` flag.
- `⚠` No digital signatures anywhere — booleans plus dates only.
- `⚠` Exit-document attachment field is not in the view.
- `⚠` Handover and onboarding checklist attachment fields are not in any view.

---

## Part 3 — Training nomination and post-training evaluation

### 3.1 Nomination

**Navigation:** `Performance > Training > Training Nominations > New`

Fields: employee (auto-fills department, designation, supervisor, cycle), training category (8 options), delivery method (3), title, provider, dates, cost, other costs, computed total, justification, brochure. Initiated by supervisor or employee; optional link to a performance evaluation (skills gap).

**Expect:** a skills gap recorded on a technical evaluation auto-creates one draft nomination (idempotent — recording the gap again does not duplicate).

### 3.2 Approval chain

**Navigation:** on the nomination → *Submit* → supervisor review → HR review → *Approve*

- Supervisor review: required flag, gap assessment, current/future relevance, recommendation, provider, period, budget, comments, reviewer, date.
- HR review: budget available, departmental confirmation, HR recommendation, approved provider/period/budget, status, comments, approver, date.
- Budget control: approval is blocked for officers without an authorised budget; over-budget approvals allowed only by management; spent budget is tracked.
- Supervisor identity is enforced (non-supervisor cannot recommend or validate; configured delegates can).

### 3.3 Attendance and evidence

**Navigation:** on the nomination → *Record Attendance*

Actual dates, attended (yes/partially/no), duration, provider, cost, certificate, reflections, four evidence attachments. Evidence submission is refused without the required documents; partial attendance is preserved (not silently upgraded to attended).

### 3.4 Validation and final record

**Navigation:** on the nomination → *Validate* (supervisor)

Seven yes/no validation questions, effectiveness assessment, outstanding needs, comments, supervisor, date, computed score. Validation timing is tracked (due at end of evaluation year; late validation flagged).

On HR close, a final training record is auto-created (`TRNREC/…`) with reference, employee, programme, provider, approved/actual cost, variance, completion, certificate, validation, HR verification, final status.

### 3.5 Calendar and scorecard integration

- A calendar view is available for planned/actual dates.
- Training history is shown on the final scorecard; finalisation is blocked by unvalidated training unless a deferral reason is given.
- Master training record per employee is available across all cycles.

**Known issues:**
- `⚠` No reminder cron or scheduled activity for missing evidence.
- `⚠` No signature fields (reviewer/supervisor identity via user record only).
- `⚠` `employment_grade` is related to job title, not grade.

---

## Part 4 — Background screening and due diligence

### 4.1 Create a screening case

**Navigation:** `Background Screening > Screening Cases > New`

Fields: employee, case officer, date assigned, start, completion, report, reviewer, approver, approval date. Linked to the employee (not directly to the onboarding record).

**Expect:** 18 default check items across 15 categories are seeded. Templates auto-select by role (driver → driver checks; food handler → handling/fitness; unmatched → baseline without medical or drug).

### 4.2 Submit and verify checks

**Navigation:** on the case → open a check line → *Submit* → *Verify*

Statuses: Not Submitted, Submitted, Pending, Verified, Discrepancy, Rejected, N/A, Closed. Consolidated read-only summary tab on the case.

**Expect:** a check left as Submitted does not count as verified; mandatory unverified count is tracked.

### 4.3 Consent gating

Medical, financial, criminal, drug and social-media checks require employee consent. Without consent the check is refused; with consent it proceeds. Non-sensitive checks need no consent.

### 4.4 Role assignment (BGC-10)

**Navigation:** `Background Screening > Configuration > Screening Role Assignments`

Create a role assignment (officer or MD) for a user with assignment date, expiry, active flag, notes. The assignment syncs security groups automatically; expiry or removal revokes access.

### 4.5 Access control

Only screening officers and MDs can read screening cases. HR officers, HR managers, department users and administrators are blocked. Plain users cannot read cases.

### 4.6 Re-screening

Re-screening creates a linked case. A cron creates reminder activities for due re-screening.

**Known issues:**
- `⚠` No consent/notice text beyond the consent flag; no lawful-basis capture.
- `⚠` No periodic re-review workflow beyond the cron.
- `⚠` Cases link to the employee, not the onboarding record.

---

## Part 5 — Performance management

### 5.1 Performance cycle

**Navigation:** `Performance > Cycles > New`

Create a cycle: name, start/end dates, goal submission deadline, mid-year review date, final evaluation date, HR coordinator. Launch the cycle (status Draft → Open).

### 5.2 Evaluator assignment

**Navigation:** on the cycle → *Evaluator Assignments* tab → *Create*

Assign line manager, HOD, peers (up to 3), subordinates (up to 2), internal/external customers per employee. Submit for HR approval.

### 5.3 Goal setting

**Navigation:** `Performance > Goals > New`

SMART goals: code, description, objective, KPI, measurement criteria, weight, start/end dates, expected outcome, required tools/training, resources. Workflow: Manager Draft → Employee Review → Employee Response → Manager Revision → Final Agreement → Approved → Locked → Closed. Employees can log progress updates with evidence.

### 5.4 Evaluations

- **Technical** (manager/HOD): goal achievement 60%, quality 15%, productivity 10%, innovation 15%.
- **Behavioural** (peers/subordinates/customers): 6 competencies on a 1–5 scale, optional anonymity.
- **Coaching sessions:** meeting date, objectives, feedback, action items, follow-up date.

### 5.5 Final scorecard and PIP

The system auto-calculates the final score from goals (30%), technical (40%), behavioural (30%). Rating bands: 90–100 Exceeds, 75–89 Meets, 60–74 Needs Improvement, 0–59 Below. Employee acknowledges (accept or appeal). PIP auto-creates for scores below 60%.

### 5.6 Appeals

Employee appeals with reason and evidence; HR reviews and resolves (sustained/dismissed/partial) with adjusted score if applicable.

See `hr_performance_management/USER_GUIDE.md` for the full performance guide (roles, portal, best practices, FAQ).

---

## Part 6 — Roles, permissions and security

| Role | Access |
|---|---|
| Employee (`base.group_user`) | Own employee record, own goals/scorecards/PIPs/appeals, assigned evaluations via portal |
| Line Manager (`group_hr_line_manager`) | Supervised employees only (read), their performance records |
| HR Officer (`hr.group_hr_user`) | All employees and performance records; cycles read-only |
| HR Manager (`hr.group_hr_manager`) | Full CRUD and approvals, launch/close cycles |
| Finance Officer / Finance Manager | Settlement lines and summary (finance roles) |
| Screening Officer / Managing Director | Screening cases and checks |
| HR Staff User / Manager (`hr_staff_management` groups) | Defined but attached to **zero** ACL rows — effectively unused |

**Security notes:**
- Medical, statutory IDs and bank details are restricted to HR managers.
- Guarantor, reference, next-of-kin, dependant and education data are readable by every HR user in some paths.
- Background screening is blocked for HR officer, HR manager, department users and administrator.
- Settlement lines/summary restricted to Finance roles.
- Clearance segregation enforced by record rules.

---

## Part 7 — Known issues and limitations

1. No browser UI was exercised during the review; visual layout, button visibility, upload widgets and chatter rendering are unverified.
2. No production/pre-existing database was available; historical-data migration (XC-05) remains unverified.
3. `name_get` overrides are obsolete in Odoo 19; checklist and exit-document records may display as `hr.onboarding.document,1`.
4. No digital signatures anywhere — booleans plus dates only.
5. Four attachment fields (handover, onboarding checklist, exit document, asset) are not in any view.
6. No reminder cron for training evidence.
7. Consent is a single flag with no notice text, timestamp, purpose or retention.
8. `employment_grade` related to job title, not grade.
9. No explicit "Employee Record Status (Active/Exiting/Exited)" field.
10. Guarantor/reference/next-of-kin/dependant/education readable by every HR user in some paths.

---

## Appendix A — Data model reference

**New models:** `hr.employee.statutory`, `.bank`, `.education`, `.professional.qual`, `.work.experience`, `.kin`, `.dependant`, `.emergency`, `.reference`, `.medical`, `.guarantor`, `hr.employee.appointment`, `hr.employee.grade`, `hr.onboarding.document`, `hr.offboarding.record`, `.handover`, `.asset`, `.it.access`, `.dept.clearance`, `.exit.interview`, `.settlement`, `.settlement.summary`, `.exception`, `.exit.document`, `hr.offboarding.catalogue`, `hr.training.nomination`, `.attendance`, `.validation`, `.record`, `hr.training.budget`, `hr.screening.case`, `.check`, `.template`, `.template.line`, `hr.screening.role.assignment`.

**Extended models:** `hr.employee` (staff data, offboarding links, screening links, appointment history), `hr.version` (extra marital statuses), `hr.performance.cycle`, `hr.technical.evaluation`, `hr.final.scorecard`.

**Reports (QWeb):** Certificate of Service, Asset Return Form, Final Settlement Statement (under `hr_staff_management/report/hr_exit_reports.xml`).

**Crons:** offboarding escalation, screening re-screening reminder, training (none for evidence reminders).

---

*End of guide.*