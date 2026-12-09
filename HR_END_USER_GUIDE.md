# Taghini HR Management — Detailed End-User Operating Manual

*Covers: Staff Management (Personal Data, Onboarding, Offboarding), Training, Performance Management, and Background Screening*

> **Using the Admin Account:** You can navigate and run every step below using the Administrator account. Where a step is normally owned by a specific job function in daily operations, the **Role** is noted in brackets (e.g. *Role: HR Manager*).

---

## 1. Prerequisites & Configuration (Do This First)

Before creating employees, offboardings, trainings, or screening cases, set up these master records in order:

### 1.1 Standard Odoo Setup (Outside Custom HR Menus)
1. **Users (`Settings → Users & Companies → Users`):**
   - **User Account:** Create user accounts for staff and managers.
   - **Access Groups:** Assign groups as needed (**HR Officer**, **HR Manager**, **HR Finance Officer**, **HR Finance Manager**, **Training Officer**, **Authorized Screening Officer**, **Managing Director**).
2. **Departments (`Employees → Configuration → Departments → New`):**
   - **Department Name:** e.g. `Operations`, `Finance`, `IT`, `Human Resources`.
   - **Department Members:** Add members if you want HR Officers scoped to specific departments.
3. **Job Positions (`Employees → Configuration → Job Positions → New`):**
   - **Job Title:** e.g. `Driver`, `Food Handler`, `Farm Manager`, `Accountant` — *used by Screening auto-templates to match role checks*.
4. **Work Locations (`Employees → Configuration → Work Locations → New`):**
   - **Work Location Name:** e.g. `Head Office Lagos`, `Abuja Depot`.
5. **Manager & User Links on Employees (`Employees → Employees`):**
   - **Related User (`Work Information`):** Link the Odoo user for every employee who acts as a Reporting Manager / Supervisor.
   - **Manager:** Set on direct reports — *required for Manager Sign-Off, Training Supervisor Review/Validation, and Performance notifications*.

### 1.2 HR Suite Configuration
1. **Employee Grades (`Staff Management → Configuration → Employee Grades → New`):**
   - **Grade Name:** e.g. `Level 4` — *used later on Employee records, Appointments, Offboarding, and Training Nominations*.
   - **Code:** e.g. `L4`.
   - **Description:** Optional grade level notes.
2. **Offboarding Catalogue (`Staff Management → Configuration`):**
   - **Clearance Departments:** Set **Default Responsible Officer / Group** and **Default Department Head / Group** for each of the 8 clearance departments — *automatically assigns who can click **Clear** vs **Head Approve** when an exit is initiated*.
   - **Handover Checklist Items:** Pre-seeded 10 handover items — *populates tab C on every new Offboarding Record*.
   - **Asset Types:** Pre-seeded 6 asset types — *populates tab D on every new Offboarding Record*.
   - **IT Systems & Access Types:** Pre-seeded 5 IT systems — *populates tab E on every new Offboarding Record*.
3. **Training Budgets (`HR Performance → Training → Training Budgets → New`):**
   - **Department:** Select the department (e.g. `Operations`).
   - **Year:** Enter the budget year (e.g. `2026`).
   - **Allocated Amount:** Enter total budget (e.g. `500,000`) — *checked during Training approval; blocks non-managers from approving nominations that exceed the remaining budget*.
4. **Screening Profile Templates (`Background Screening → Configuration → Screening Profile Templates`):**
   - **Job Positions:** Link specific jobs (e.g. `Driver`, `Food Handler`).
   - **Departments:** Link specific departments.
   - **Employment Types:** Link employment types — *used to auto-select the right checks when a new Screening Case is created (unmatched roles get the Baseline template without medical/drug checks)*.
5. **Screening Role Assignments (`Background Screening → Configuration → Screening Role Assignments → New`):**
   - **User:** Select the Odoo user.
   - **Role:** Choose `Authorized Screening Officer` or `Managing Director`.
   - **Assigned By:** HR Admin assigning the role.
   - **Active:** Tick to grant access (untick to revoke) — *automatically adds or removes the user's Background Screening security group*.

---

## 2. Menu Reference (What Every Menu Does)

| Menu Path | What It Does |
|---|---|
| `Employees → Employees` | Master employee file: Sections A–O, appointments, onboarding checklist. |
| `Staff Management → Offboarding → Offboarding Records` | Full 10-stage exit workflow, clearances, settlement, exit PDFs. |
| `Staff Management → Offboarding → My Departmental Clearances` | Action queue for officers and department heads to clear/approve exits. |
| `Staff Management → Offboarding → Final Settlement Summaries` | Finance-only list of computed final settlement summaries and approvals. |
| `Staff Management → Configuration` | **Employee Grades**, **Clearance Departments**, **Handover Checklist Items**, **Asset Types**, **IT Systems & Access Types**. |
| `HR Performance → Cycles` | Open/close appraisal cycles and set deadlines. |
| `HR Performance → Goals` / `Evaluations` / `Final Scorecards` | Employee goals, evaluator assignments, technical/behavioural reviews, final ratings. |
| `HR Performance → Reviews & Coaching → Coaching Sessions` | Periodic coaching check-ins and action items. |
| `HR Performance → Appeals & Development` | **Performance Improvement Plans** and **Appeal Records**. |
| `HR Performance → Training → Training Nominations` | Full training request, approval, attendance, and validation lifecycle. |
| `HR Performance → Training → Training Calendar` | Calendar view of scheduled and proposed training dates. |
| `HR Performance → Training → Training Records` | Master history of completed & HR-closed trainings. |
| `HR Performance → Training → Training Budgets` | Annual departmental training budgets and remaining balances. |
| `Background Screening → Screening Cases` | Confidential due-diligence cases per employee. |
| `Background Screening → Verification Register` | Individual check items across all cases. |

---

## 3. Employee Personal Data & Onboarding (`Employees → Employees → New`)

### Step 1: Personal Info Tab — Split Name & Section A
- **Surname:** Employee's last name — *combines with First Name and Other Names to compose **Full Name** automatically*.
- **First Name:** Employee's given name.
- **Other Names:** Middle / other names.
- **Maiden Name:** Optional previous surname.
- **Detailed Marital Status:** Single, Married, Widowed, Separated, Divorced.
- **Place of Birth / State of Origin / LGA:** Origin details.
- **Ethnic Group / Religion / Height (cm):** Personal profile fields.
- **Has Children?:** `Yes` or `No`.
- **Number of Children:** Must match the exact count of `Child` rows in **Family & Contacts → Spouse & Dependants** *(mismatch is blocked)*.
- **Number of Dependants:** Total dependants count.
- **Residential Address & Nearest Bus Stop:** Current address details.
- **Permanent Home Address:** Permanent address.
- **Alternative Phone / Personal Email / Alternative Email:** Contact details.

### Step 2: Personal Info Tab — Section B & Appointments
- **Staff / Employee ID:** e.g. `ZG-0001` — *auto-retrieves onto Offboarding and Training records*.
- **Grade:** Select from **Employee Grades**.
   - **Work Location:** Select physical office/farm location.
   - **Duty Station:** Specific station within the work location.
- **Employment Type:** `Permanent`, `Contract`, `Probation`, `Intern`, `Part Time`, `Casual`, `Temporary` — *used by Screening to auto-select templates*.
- **Date of First Appointment:** Initial hire date.
- **Date of Confirmation:** Confirmation date.
- **Appointments Tab:** Creating a new **Current** appointment silently unsets the previous current appointment and overwrites the employee's active Job, Department, Grade, Manager, and Work Location.

### Step 3: Sensitive & Supporting Tabs *(Role: HR Manager for Statutory, Bank, Medical, Next of Kin, Dependants, References, Guarantors)*
- **Statutory IDs:**
  - **NIN:** Exact 11 digits.
  - **BVN:** Exact 11 digits.
     - **TIN:** Tax identification number.
   - **Tax State:** State of tax registration.
   - **RSA PIN:** Pension RSA PIN.
   - **PFA:** Pension fund administrator.
   - **Passport:** Passport number and expiry date.
   - **Driver's Licence:** Licence number and expiry date.
- **Bank Details:**
     - **Bank Name:** Bank name.
   - **Branch:** Bank branch.
  - **Account Type:** Savings or Current.
  - **Account Name:** Account holder name.
  - **NUBAN:** Exact 10 digits.
  - **Primary:** Tick for main salary account.
- **Education / Qualifications / Work Experience:**
  - **Start Date:** Start of the qualification/experience.
  - **End Date:** End date — must be ≥ **Start Date**.
  - **Year (Qualifications):** Must be an integer.
- **Family & Contacts:** Add **Next of Kin**, **Spouse & Dependants**, and **Emergency Contacts**.
- **References & Guarantors:**
  - **References:** Add at least **2 References** before onboarding approval.
  - **Guarantors:** Add at least **2 Guarantors** (with **Guarantor Signature** and **Date Signed**) before onboarding approval.

### Step 4: Onboarding Workflow (Header Buttons + Onboarding Tab)
1. Click **Start Onboarding** *(Role: HR Officer)* — *seeds the 10-item checklist in **Section O-II: Document Verification Checklist***.
2. Open the **Onboarding** tab *(Role: HR Manager)* and complete:
   - **Personal Data Protection Consent Given:** Tick to confirm NDPR consent.
   - **Data Protection Notice Text:** Confirm notice wording.
   - **Data Protection Notice Version:** Version of the notice shown to the employee.
   - **Processing Purpose:** Confirm the NDPR processing purpose.
   - **Data Retention Period:** Confirm the NDPR retention terms.
   - **Consent Date:** Date consent was given.
   - **Consent Recorded By:** Officer who recorded consent.
   - **Declarant Name:** Name of the employee making the declaration.
   - **Declaration Date:** Date the declaration was signed.
   - **Employee Declaration Signature:** Capture the employee declaration signature.
   - **Document Verification Checklist:** Upload **Files** and set every document to **Verified** (or **Not Applicable**).
3. Click header sign-offs in strict order:
   - **HR Officer Sign-Off** *(Role: HR Officer)*
   - **Manager Sign-Off** *(Role: Reporting Manager)*
   - **Approve Onboarding** *(Role: HR Manager — blocked until consent, 2 references, 2 guarantors, and all checklist documents are Verified or N/A)*.

---

## 4. Offboarding, Exit Clearance & Final Settlement

> **Write-Guarded Fields:** Status and approval fields (`Stage`, `Clearance Status`, `Department Head Approval`, `Settlement Approval`) are **read-only by design** (`hr.state.guard.mixin`). Always use the header/line action buttons — typing directly raises *"The following fields can only be changed through their workflow actions."*

### Step 1: Initiate Exit *(Role: HR Officer / Manager)*
1. Go to `Staff Management → Offboarding → Offboarding Records → New`.
2. Fill in **Section A: Exit Initiation & Record**:
   - **Employee:** Select departing staff *(auto-fills **Staff / Employee ID**, **Employee Record Status**, **Department**, **Designation**, **Grade**, **Duty Station**, **Reporting Manager**, and **Employment Type**)*.
   - **Exit Type / Reason:** Choose from 10 types (`Resignation`, `Retirement`, `Termination`, etc.).
   - **Exit Initiation Date:** Date exit process begins.
   - **Date of Exit Notice:** Anchor date for the **30-Day Settlement Due Date**.
   - **Last Working Day:** Last physical day in office *(IT revocations after this date require an exception)*.
   - **Effective Exit Date:** Formal end date *(must be ≥ Last Working Day)*.
   - **Employee Written Acknowledgement Received:** Tick when acknowledgement is received.
   - **Acknowledgement Date:** Date the employee acknowledged the exit.
   - **Employee Signature:** Capture the employee's signature.
3. Click **Initiate Exit** *(sets **Employee Record Status** to `Exiting` and seeds checklists in tabs C, D, E, F, and K from the **Offboarding Catalogue**)*.

### Step 2: HR Review, Handover & Asset Recovery *(Role: HR / Line Manager / Asset Officer)*
1. Click **Start HR Review**, open **B: HR Review**, and fill in:
   - **Notice Period (Days):** Required notice days.
   - **Notice Commencement Date:** Date notice starts.
   - **Notice Expiry Date:** Auto-computes from the notice period.
   - **Notice Served:** Tick if notice was worked.
   - **Payment in Lieu of Notice:** Tick if pay in lieu was taken instead.
   - **Outstanding Annual Leave Balance:** Current leave balance.
   - **Leave Days to be Paid:** Outstanding leave days paid out.
   - **Leave Encashment Amount:** Computed value of the leave days, used in Final Settlement.
   - **Garden Leave:** Optional post-exit garden leave.
   - **Restricted Duties:** Optional post-exit duty restrictions.
   - **Non-Compete Reaffirmed:** Tick if the non-compete was reconfirmed.
   - **HR Notice Period Confirmation:** Tick to unlock Handover.
2. Click **Proceed to Handover**, open **C: Handover & Knowledge Transfer**, and fill in for each seeded item:
   - **Status:** Pending, Completed, or Not Applicable.
   - **Date Completed:** Date the handover item was completed.
   - **Handed Over By:** Employee handing the item over.
   - **Received By:** Person receiving the item.
   - **Successor Officer:** Officer taking over the responsibility.
   - **Evidence:** Attach supporting files.
3. Click **Start Asset Recovery**, open **D: Asset Recovery**, and fill in for each company asset:
   - **Asset ID:** Asset tag number.
   - **Serial:** Manufacturer serial number.
   - **Return Status:** Returned, Pending, Damaged, Lost, or N/A.
   - **Date Returned:** Date the asset came back.
   - **Condition:** Condition of the asset on return.
   - **Monetary Value:** Value used for unreturned/damaged recovery.
   - **Return Form/Photo:** Attach evidence *(you can print **Print Asset Return Form** at any time)*.

### Step 3: IT & Departmental Clearances *(Role: IT Officer / Dept Officer / Dept Head)*
1. Click **Start IT Clearance** *(can also be clicked directly from Handover)*, open **E: IT & Access Revocation**, and fill in for each system:
   - **Employee Account:** Account identifier.
   - **Username:** System username to be revoked.
   - **Target Revocation Date (LWD):** Auto-filled from Last Working Day.
   - **Revocation Datetime:** Actual date and time access was revoked.
   - **Status:** Pending, Revoked, or N/A.
   - **Evidence:** Confirmation screenshot.
   - **Late Revocation Exception Reason:** Required if **Revocation Datetime** is after **Last Working Day**.
   - **Exception Approver:** Approver who signed off the late revocation.
2. Click **Dept Clearance**, open **F: Dept Clearance**:
   - **Clear / N/A:** Each department's assigned officer clears their line (or marks N/A) *(Role: Dept Officer)*.
   - **Officer Signature:** Signature of the clearing officer.
   - **Head Approve:** Separate approval by the department head *(Role: Department Head)* — *clearing never auto-approves as head*.
   - **Department Head Signature:** Signature of the department head.

### Step 4: Exit Interview, Finance Settlement & Exceptions *(Role: HR / Finance Officer / Finance Manager)*
1. Click **Exit Interview**, open **G+H: Exit Interview**, and fill in:
   - **Exit Interview Conducted:** Tick once the interview is done.
   - **Interview Date:** Date of the interview.
   - **Interviewer:** Officer who conducted the interview.
   - **Reason for Leaving:** Stated reason for the exit.
   - **Feedback Areas:** Org, Management, Environment, Remuneration feedback, Re-employment Eligibility.
   - **Interviewer Signature:** Sign the interview record.
   - **Completed Exit Interview Form:** Attach the completed form.
   - **7 Confidentiality Items:** Reaffirm NDA, IP, non-solicitation, non-compete, and data deletion.
   - **Employee Signature:** Attach the signed declaration.
2. Click **Finance Settlement**, open **I: Finance & Settlement** *(Role: Finance Officer / Finance Manager)*:
   - **Settlement Type:** `Entitlement (+)` or `Recovery / Deduction (-)`.
   - **Monetary Classification:** `Monetary` or `Non-Monetary`.
   - **Category:** Settlement line category.
   - **Description:** Line details.
   - **Amount:** Line value *(totals and **30-Day Settlement Due Date** compute automatically)*.
   - **Date Identified:** Date the settlement line was raised.
   - **Status:** Pending, Agreed, Recovered, Settled, Waived, or Disputed.
   - **Supporting Evidence:** Attachments backing the line.
   - **Finance Manager Approve:** Click on the **Settlement Summary** *(Role: Finance Manager — required before final offboarding completion whenever settlement lines exist)*.
3. Click **Exception Mgmt**, open **J: Exceptions**, and **Resolve** or **Waive** (with approver recorded) any open exceptions *(open exceptions block final closure)*.

### Step 5: Final Documentation & Completion *(Role: HR Manager)*
1. Click **Final Documentation** and review **L: Final Certification** (9 sign-offs).
2. Click **Complete Offboarding** *(or click **Generate & Archive Exit PDFs** first)* — *(automatically generates and archives **Certificate of Service**, **Asset Return Form**, and **Final Settlement Statement** into **K: Exit Documents**, sets **Employee Record Status** to `Exited`, and archives the employee record)*.

---

## 5. Performance Management & Training

### 5.1 Performance Cycle & Appraisals (`HR Performance → Cycles → New`) *(Role: HR Manager / Evaluator / Employee)*
1. **Cycles (`HR Performance → Cycles`):**
   - **Cycle Name:** e.g. `2026 Annual Appraisal`.
   - **Start Date:** Cycle start.
   - **Goal Submission Deadline:** Deadline for employees to submit goals.
   - **Final Evaluation Date:** Deadline for final evaluations.
   - **Lifecycle:** `Draft → Open → In Progress → Evaluation Phase → Closed` via **Launch Cycle** → **Start Goal Setting** → **Start Evaluation** → **Close Cycle** *(or **Reopen Cycle**)*.
2. **Evaluator Assignments (`HR Performance → Evaluations → Evaluator Assignments`):**
   - **Lifecycle:** `Draft → Submitted → Approved` *(unique per employee per cycle)*.
   - **Evaluators:** Assign supervisor, peer, and subordinate evaluators per employee for the cycle.
3. **Goals (`HR Performance → Goals`) & Coaching Sessions (`HR Performance → Reviews & Coaching → Coaching Sessions`):**
   - **Goal Lifecycle:** `Draft → Employee Review → Employee Response → Manager Revision → Approved → Locked → Closed` (7 states).
   - **Goal Actions:** **I Agree**, **Request Modification**, **Approve Goal**, **Revise Goal**, **Lock Goal**, and **Close Goal**.
   - **Goal Content:** SMART goals with weights; progress updates and periodic coaching check-ins are logged against them.
4. **Technical & Behavioural Evaluations (`HR Performance → Evaluations`):**
   - **Scoring:** Evaluators score competencies and record comments.
   - *Automatic Training Link:* Recording a skills gap on a **Technical Evaluation** automatically creates a draft **Training Nomination** (without creating duplicates).
5. **Final Scorecards (`HR Performance → Final Scorecards`), PIPs & Appeals:**
   - **Consolidation:** Evaluation scores are consolidated into the final rating.
   - **Scorecard Lifecycle:** **Send to Employee** → **Accept Appraisal** *(or **Appeal Appraisal**)* → **HR Approve**.
   - *Scorecard Training Gate:* **HR Approve** is blocked if any approved training **linked to that cycle** (`Performance Evaluation Period`) is still unvalidated, unless a **Training Deferral Reason** is entered on the scorecard.
   - **Performance Improvement Plans (`HR Performance → Appeals & Development → Performance Improvement Plans`):** `Active → Completed / Converted to Disciplinary / Terminated` (outcome: `Not Met → Exceeded`).
   - **Appeal Records (`HR Performance → Appeals & Development → Appeal Records`):** Track employee rating appeals.

### 5.2 Training Nomination (`HR Performance → Training → Training Nominations → New`)
1. **Section A (Employee Info) & Section B (Training Request):**
   - **Employee:** Select staff *(auto-fills **Staff / Employee ID**, **Department**, **Designation**, **Grade**, and **Reporting Supervisor**)*.
   - **Performance Evaluation Period:** Link the appraisal cycle.
   - **Training Source:** `Appraisal Skills Gap`, `Supervisor Nomination`, `Employee Self-Request`, `Regulatory`, or `Department Plan`.
   - **Training Title:** Programme title.
   - **Category:** Training category.
   - **Delivery Method:** How the training is delivered.
   - **Proposed Provider:** Training provider.
   - **Proposed Start Date:** Planned start.
   - **Proposed End Date:** Planned end.
   - **Estimated Cost:** Course fee.
   - **Other Associated Costs:** Travel, lodging, materials — *both feed **Total Estimated Budget** (checked against the department's **Training Budget** during approval)*.
   - **Configured Supervisor Delegate:** Optional user allowed to review and validate on behalf of the reporting supervisor.
   - **Skills Gap:** Gap the training closes.
   - **Objectives:** What the training should achieve.
   - **Benefits:** Expected benefit to the department.
   - **Brochure Attachment:** Provider brochure.
2. **Approval Chain (Strict Order):**
   - **Submit for Review:** Click **Submit for Review** *(Role: Employee/Supervisor)* → **Send to Supervisor**.
   - **Supervisor Review:** Open **C: Supervisor Review**, complete assessment & **Supervisor Signature**, then click **Supervisor Recommends** *(Role: Reporting Supervisor or Configured Delegate)*.
   - **Recommend for Approval:** Click **Recommend for Approval** *(Role: Training / HR Officer)* — *checks remaining **Training Budget** (`HR Performance → Training → Training Budgets`) and moves to `Management Approval`*.
   - **Management Approval:** Open **D: HR & Management Approval**, verify **Approved Budget** (mandatory), and click **Approve Training** *(Role: HR Manager required if over-budget or unbudgeted; you can also **Defer** and later **Resubmit** a deferred nomination)*.
3. **Attendance, Evidence & Validation:**
   - **Attendance & Evidence:** Open **E: Attendance & Evidence**, set **Attended** (`Yes` / `Partially` / `No` — *partial attendance is preserved*), enter actual dates/cost/reflections, and attach all 3 mandatory files (**Certificate**, **Attendance Evidence**, **Training Report**).
   - **Mark Attended:** Click **Mark Attended** → **Submit Evidence**.
   - **Supervisor Validation:** Open **F: Supervisor Validation**, answer the 7 checklist questions (auto-computes **Effectiveness Score**), enter **Effectiveness Assessment** & **Supervisor Signature**, and click **Supervisor Validates** *(Role: Reporting Supervisor or Delegate; **Validation Due Date** defaults to Dec 31 of the evaluation year)*.
   - **HR Close & Record:** Click **HR Close & Record** *(Role: HR Manager)* to create the permanent **Training Record** (`HR Performance → Training → Training Records`).

### 5.3 Employee Self-Service Portal (`/my/home`) *(Role: Employee / Evaluator)*
Employees whose Odoo user is linked to their Employee record (`Work Information → Related User`) can access their performance records via the web portal (`/my/home`):
- **My Performance Goals (`/my/performance/goals`):** View assigned goals, respond to manager reviews (**Agree** or **Request Modification**), and **Log Progress Update** (progress %, achievements, challenges, support required).
- **My Final Scorecards (`/my/performance/scorecards`):** View final consolidated ratings and **Accept** or **Appeal** the scorecard.
- **My Coaching Sessions (`/my/performance/coaching`):** View scheduled and completed coaching sessions.
- **My Performance Improvement Plans (`/my/performance/pips`):** View active PIPs and targets.
- **Assigned Evaluations (`/my/performance/evaluations`):** View evaluations assigned to the user as an evaluator.

---

## 6. Background Screening & Due Diligence *(Role: Authorized Screening Officer / MD)*

### Step 1: Assign Access & Create Screening Case
1. Ensure the user is assigned via `Background Screening → Configuration → Screening Role Assignments` *(only assigned users can see screening menus and cases)*.
2. Go to `Background Screening → Screening Cases → New`, select **Employee**, and save — *the system automatically selects the matching **Screening Profile Template** (`Driver`, `Food Handler`, or `Baseline` without medical/drug checks) and populates the check lines*.
3. Click **Commence Screening** in the header.

### Step 2: Record Consent & Verify Checks
1. For sensitive checks (**Medical**, **Drug**, **Financial/Credit**, **Criminal**, **Digital Footprint/Social Media**), open the check line and fill in:
   - **Consent Obtained:** Tick this box *(required before starting verification)*.
   - **Consent Date:** Date employee signed consent.
   - **Lawful Basis / Purpose:** `Explicit Data Subject Consent`, `Legal Obligation`, `Employment Contract`, or `Legitimate Business Interest`.
   - **Proportionality Justification:** Explain why the check is necessary and proportionate to the role.
   - **Signed Consent Document:** Attach the signed consent form.
2. Click **Commence Verification** on the check *(blocked on sensitive checks unless **Consent Obtained** is ticked)*, then move each check through its statuses (`Not Submitted → Submitted → Pending Verification → Verified / Authenticated`, or `Discrepancy Identified / Rejected / Failed / Not Applicable → Approved / Closed`).
   - *Tip:* Use `Background Screening → Verification Register` as a cross-case action queue to verify checks across multiple employees.

### Step 3: Review, Approve & Re-screen
1. Advance the case (`Draft Case → Screening In Progress → Under Review → Discrepancy Raised / Cleared / Approved / Screening Failed / Rejected → Closed & Archived`) using **Submit for Review** → **Clear & Approve** *(or **Reject / Fail**; Role: Managing Director)* → **Archive Case**.
2. Set **Next Screening Review Date** for periodic re-reviews *(triggers automated reminder activities)*, or click **Re-screen** to create a linked follow-up case.
   - *Privacy Note:* Onboarding approvers only see a **Screening Completed** flag on the employee's Onboarding tab, never the check details.

---

## 7. Automated Reminders & Escalations
Odoo runs daily background checks that post Chatter messages and schedule **To-Do Activities** automatically:
- **Offboarding Clearances:** Overdue departmental clearances escalate to the Department Head / HR Manager; entering Offboarding stages schedules activities for the responsible officer.
- **Training Reminders:** Overdue evidence submissions (past **Proposed End Date**) notify the employee; overdue validations (past **Validation Due Date**, default Dec 31) notify the reporting supervisor.
- **Background Screening:** Approaching **Next Screening Review Dates** schedule re-review reminders for the assigned Screening Officer.

---

## 8. Common Blocks & How to Clear Them

| Block / Error | Why It Happens | How to Clear It |
|---|---|---|
| **Write-guarded field error (`only be changed through workflow actions`)** | User tried to edit a guarded status/approval field directly. | Use the header or line action buttons instead of typing in status fields. |
| **Approve Onboarding refused** | Missing **Data Protection Consent**, fewer than **2 References** or **2 Guarantors**, missing sign-offs, or unverified checklist docs. | Record consent, add 2 references & 2 guarantors, complete HR Officer & Manager sign-offs, and mark all docs **Verified** (or **N/A**). |
| **Number of Children mismatch** | `Number of Children` doesn't match `Child` rows in **Spouse & Dependants**. | Update `Number of Children` or add/remove child rows to match. |
| **Cannot clear / approve Dept Clearance** | Segregation of duties: only the assigned officer/group can clear, and only the dept head/group can head-approve. | Assign **Responsible Officer** & **Department Head** on the clearance line (or **Clearance Departments** config). |
| **Complete Offboarding blocked** | Open/unwaived **Exceptions**, unapproved **Dept Clearances**, incomplete **IT Revocation**, or unapproved **Settlement Summary**. | Resolve/waive all exceptions (with approver), clear & head-approve depts, complete IT, and have Finance Manager approve Settlement. |
| **IT Revocation after Last Working Day refused** | Revocation date is later than **Last Working Day**. | Enter **Late Revocation Exception Reason** and **Exception Approver** on the IT access line. |
| **Training Approval blocked** | Skipped **Recommend for Approval**, or budget exceeds department's **Training Budget**. | Run **Recommend for Approval** first; over-budget/unbudgeted approvals require **HR Manager**. |
| **HR Approve on Final Scorecard refused** | Approved training in that appraisal cycle is still unvalidated. | Have the supervisor validate the training, or enter a **Training Deferral Reason** on the scorecard. |
| **Commence Verification refused (Screening)** | Sensitive check started without **Consent Obtained**. | Tick **Consent Obtained**, enter **Consent Date**, **Lawful Basis**, and **Proportionality Justification**. |

---

## 9. Permission Matrix (Who Sees What)

| Group | Menus Visible | Key Actions Allowed |
|---|---|---|
| **Employee (`base.group_user`)** | Self-Service Portal (`/my/home`), Training Nominations (own) | View/respond to own goals & scorecards, submit training requests/evidence, clear/head-approve assigned dept lines. |
| **HR Officer (`hr.group_hr_user`)** | Employees, Staff Management (scoped dept), HR Performance | Start Onboarding, HR Officer Sign-Off, view dept offboardings, recommend training. *(Blocked from Statutory, Bank, Medical, Kin, Dependants, References, Guarantors, Checklist, Settlement.)* |
| **HR Manager (`hr.group_hr_manager`)** | All Employees, Staff Management, HR Performance | Full access to sensitive employee tabs, Onboarding Approval, Complete Offboarding, Over-budget Training Approval, Scorecard HR Approve. |
| **Finance Officer / Manager** | Staff Management → Offboarding → Final Settlement Summaries | Finance Officer enters settlement lines; **Finance Manager** clicks **Finance Manager Approve**. |
| **Training Officer** | HR Performance → Training | Manage Training Budgets and **Recommend for Approval** within budget. |
| **Screening Officer / MD** | Background Screening *(hidden from all other roles)* | Assigned via **Screening Role Assignments**; Screening Officer verifies checks, **Managing Director** clicks **Clear & Approve**. |
