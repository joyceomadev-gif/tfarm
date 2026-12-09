# Taghini Farm & Abattoir — End-User Navigation & Operations Guide (Detailed)

> **Using the Admin Account:** You can navigate and run every step below using the Administrator account. Where a step is normally restricted to a specific job function in daily operations, the **Role** is noted in brackets (e.g. *Role: Farm Manager*) so you know who owns it in production.

---

## 1. Prerequisites & Configuration (Do This First)

Before recording any birds, eggs, or abattoir batches, set up the following master records in order:

### 1.1 Standard Odoo Master Data (Outside the Farm Menu)
1. **Company (`Settings → Companies`):** Confirm your active company and currency (e.g. NGN).
2. **Users (`Settings → Users & Companies → Users`):** Create user accounts for your Farm Managers and Farm Users, and assign them to the **Farm Manager** or **Farm User** group.
3. **Warehouses & Locations (`Inventory → Configuration → Warehouses`):**
   - **Farm Warehouse:** At least one warehouse for live birds, feed, and eggs.
   - **Abattoir / Freezer Warehouse:** At least one warehouse for dressed chicken and frozen cartons.
4. **Products (`Inventory → Products → Products → New`):**
   - **Day-Old Chicks / Live Birds (Broiler / Breeder):** Product Type = `Goods` (Storable), Track Inventory = `True`. Tick **Bird Variant**, set **Bird Workflow** (`Commercial Broiler` or `Breeder Stock`), and set **Sex Applicability** (`Male`, `Female`, or `Both Sexes`).
   - **Feed & Medication:** Product Type = `Goods` (Storable), with Unit of Measure matching your daily log entries (e.g. `kg` or `Units`). Leave **Bird Variant** unticked.
   - **Commercial / Hatching Eggs:** Product Type = `Goods` (Storable).
   - **Dressed Chicken / Frozen Cartons / By-products:** Product Type = `Goods` (Storable), set **Abattoir Category** (`Whole Series`, `Chicken Cuts`, `Chicken parts`, `Residuals`, or `Other`) and optionally **Grading Series Spec** for abattoir production and bagging.
5. **Customers (`Sales → Orders → Customers`):** Create customers if you sell live birds directly from the farm.

### 1.2 Farm & Abattoir Configuration (`Taghini Farm → Configuration`)

1. **Farms (`Taghini Farm → Configuration → Farms → New`):**
   - **Farm Code / ID:** Short code for the farm.
   - **Farm Name:** e.g. `ILE-IGBON Farm`.
   - **Farm Type:** `Broiler` or `Breeder`.
   - **Warehouse:** The warehouse that *is* this farm — all feed and medication stock moves draw from here.
   - **Receiving Location:** Location where incoming day-old chicks / stock arrive before being allocated to pens.
   - **Egg Room Location:** *(Breeder only)* Location where collected eggs move for grading.
   - **Hatchery Location:** *(Breeder only)* Location where hatching eggs move for incubation and hatch tracking.
   - **Daily Mortality Approval Threshold (%):** Percentage above which daily mortality logs automatically require Farm Manager approval.
   - **Default Abattoir:** Pre-fills the destination abattoir when harvesting birds from this farm.
   - **Manager:** Farm Manager who approves mortality logs, variances, and processing losses.
   - **Vet:** Veterinarian who receives health-log and vet-attention notifications.
   - **MD:** Managing Director who receives unrecorded-bird alerts.
   - **Assigned Users:** Add every Farm User permitted to operate on this farm — controls which farms they can see.

2. **Pens / Houses (`Taghini Farm → Configuration → Pens / Houses → New`):**
   - **Pen Name:** e.g. `Pen 01`.
   - **Farm:** Link to the Farm above.
   - **Stock Location:** Individual pen stock location — tracks live birds, feed, and mortality per pen.
   - **Manager:** Pen-level Manager *(approves pen-level issues)*.
   - **Vet:** Pen-level Vet *(receives escalated health issues)*.
   - **Housing System:** Type of housing system.
   - **Floor Area (m²):** Total floor area — used to calculate stocking density.
   - **Capacity:** Maximum bird capacity — checked later when allocating birds/chicks to pens from a batch.
   - **Stocking Density:** Target birds per m² — used for capacity and welfare checks.
   - **Female Feeder Space (cm):** Feeder space available to females — used for pen readiness and breeder management.
   - **Male Feeder Count:** Number of male feeders in the pen.
   - **Drinker Count:** Number of drinkers in the pen.
   - **Nest Holes:** Number of nest holes in the pen.

3. **Abattoirs (`Taghini Farm → Configuration → Abattoirs → New`):**
   - **Abattoir Code / ID:** Short code for the abattoir.
   - **Abattoir Name:** e.g. `Central Abattoir`.
   - **Warehouse:** Select the Abattoir Warehouse.
   - **Abattoir Location:** Main receiving/slaughter location.
   - **WIP Location:** Work-in-progress processing location.
   - **Storage Location:** General dressed-bird storage location.
   - **By-product Location:** Location for by-products (gizzard, liver, feet, residuals).
   - **Cold Room Location:** Chilled holding location.
   - **Freezer Location:** Frozen finished-goods location.
   - **Processing Loss Threshold %:** Acceptable processing loss percentage.
   - **Manager:** Abattoir Manager.
   - **Assigned Users:** Users permitted to operate on this abattoir.
4. **Grading Checklists (`Taghini Farm → Configuration → Grading Checklists`):**
   - **Series / Grade Name:** Name of the dressed/frozen grade.
   - **Weight Range:** Minimum and maximum weight that qualifies for the grade.
   - *Where used:* Linked to finished products via **Grading Series Spec** and used during **Bagging & Freezer** to classify packed cartons.
5. **Breed & Performance Standards (`Taghini Farm → Configuration → Breed & Performance Standards`):**
   - **Breed:** Breed or strain the standard applies to.
   - **Age:** Age (days or weeks) the benchmark applies to.
   - **Target Weight:** Expected average bird weight at that age.
   - **Target FCR:** Expected feed conversion ratio.
   - **Target Mortality %:** Expected cumulative mortality at that age.
   - *Where used:* Compared against actual flock biometrics and daily logs in **Reporting** and **Farm Analytics**.
6. **Symptoms & Remarks (`Taghini Farm → Configuration → Symptoms & Remarks`):**
   - **Remark:** Name of the observation/condition.
   - **Code:** Short code for the remark.
   - **Category:** `Health & Disease`, `Abnormal Mortality`, `Bird Behavior / Activity`, `Feed & Water Issue`, `Environment / Ventilation / Heat`, or `General Observation`.
   - **Remark Scope:** `Broiler`, `Breeder`, or `Both`.
   - **Needs Vet Attention / Escalation:** Tick this if the condition requires immediate veterinarian attention.
   - **Guidance / Instructions:** Optional notes for farm staff.
   - *Where used:* Selected in **Daily Logs**; any remark with **Needs Vet Attention / Escalation** ticked flags the log and automatically triggers a notification to the assigned **Vet**.

---

## 2. Menu Reference (What Every Menu Does)

| Menu Path | What It Does |
|---|---|
| `Taghini Farm → Dashboard → Overview Dashboard` | High-level KPIs for active flocks, mortality, feed, and production. |
| `Taghini Farm → Dashboard → Farm Monitor` | Live monitoring view *(Farm Manager only)*. |
| `Taghini Farm → Batches → Broiler Batches` | Master intake record for a group of broiler day-old chicks received. |
| `Taghini Farm → Batches → Breeder Batches` | Master intake record for breeder birds. |
| `Taghini Farm → Flocks → Broiler Flocks` | Active pen-level broiler flocks where daily logs and harvests happen. |
| `Taghini Farm → Flocks → Breeder Flocks` | Active breeder flocks. |
| `Taghini Farm → Flocks → Breeder Pen Daily Logs` | Daily egg collection, mortality, and feed logs for breeder pens. |
| `Taghini Farm → Egg Room & Hatchery → Egg Room Operations` | Grading of collected eggs (Hatching, Commercial, Cracked/Reject). |
| `Taghini Farm → Egg Room & Hatchery → Hatchery Dispatch & Incubation` | Transferring hatching eggs to incubators and recording hatch counts. |
| `Taghini Farm → Abattoir → Abattoir Harvest` | Dispatching live birds from a farm flock to an abattoir. |
| `Taghini Farm → Abattoir → Daily Production` | Recording slaughtering, dressed weight, carcass yield, and by-products. |
| `Taghini Farm → Abattoir → Bagging & Freezer` | Packing dressed birds into cartons/bags and moving to freezer stock. |
| `Taghini Farm → Reporting → Direct Farm Live Sales` | Sales orders for live birds sold directly from the farm. |
| `Taghini Farm → Reporting → ...` | Lifecycle reports, live bird stock, farm-to-abattoir reconciliation, egg room stock, and 111-col breeder Excel export. |

---

## 3. Broiler Operations (Intake → Daily Logs → Harvest)

### Step 1: Receive a Broiler Batch *(Role: Farm Manager)*
You can create a batch **automatically via Inventory Receipt (GRN)** or **manually**:
- **Option A — Automatic via Purchase Order / GRN Receipt:** Confirm a **Purchase Order** (`Purchase → Orders → Purchase Orders`) to auto-generate the Receipt (or create a Receipt directly under `Inventory → Operations → Receipts → New`), set **Destination Location** to the Farm's **Receiving Location** (or Warehouse), add a product marked **Bird Variant = True** (**Bird Workflow** = `Commercial Broiler`), and click **Validate**. This automatically creates the Broiler Batch and links it back via the **Source Receipt / Transfer** field on the Batch.
- **Option B — Manual:** Go to `Taghini Farm → Batches → Broiler Batches → New` and fill in:
   - **Batch Reference:** Auto-generated on save.
   - **Farm:** Select the Broiler Farm *(determines the Receiving Location and default Warehouse)*.
   - **Product (Breed):** Select the Day-Old Chick product (**Bird Variant** = `True`, **Bird Workflow** = `Commercial Broiler`).
   - **Arrival Date:** Date chicks arrived.
   - **Initial Bird Count:** Total number of chicks received (e.g. `5,000`) — *sets the starting unallocated pool to distribute across pens*.
   - **Supplier / Source:** Optional vendor or hatchery reference.
3. Click **Confirm**.

### Step 2: Open a Broiler Flock *(Role: Farm Manager)*
1. On the Broiler Batch, click **Allocate to Pens** in the top header *(opens the multi-pen **Allocation Wizard** with live **Available / Planned** counters; or go to `Taghini Farm → Flocks → Broiler Flocks → New`)*.
2. Fill in:
   - **Batch:** Select the confirmed Broiler Batch *(total allocated birds cannot exceed remaining unallocated batch stock)*.
   - **Pen / House:** Select the Pen *(checked against **Pen Capacity**; **only one active flock is allowed per pen** — close or harvest any existing active flock before placing a new one)*.
   - **Placement Date:** Date birds entered the pen *(used as Day 0 for age/standard comparisons)*.
   - **Initial Quantity:** Number of birds placed in this pen *(deducted from the Batch's unallocated count)*.
3. Click **Activate Flock** to open the flock for daily logging *(**Stock Move:** creates an internal transfer moving the birds from the Farm's **Receiving Location** to the Pen's **Stock Location**)*.
   - **Escalate Issue:** Header button on an active flock *(requires **Vet** and **Manager** configured on the Pen)* that posts an urgent Chatter alert and schedules a To-Do for the **Vet**.

### Step 3: Record Daily Logs *(Role: Farm User)*
1. Open the active Flock (`Taghini Farm → Flocks → Broiler Flocks`) and click **Add Daily Log** *(Note: `Taghini Farm → Reporting → Daily Logs` is for viewing recorded logs only; use **Import / Export Logs** for bulk upload)*.
2. Fill in **Identity & Mortality**:
   - **Date:** Log date *(auto-computes **Age (Days)** and compares against **Standard**)*.
   - **Mortality:** Dead birds *(auto-computes **Daily Mortality %** and **Cumulative Mortality %**)*.
   - **Culling Qty:** Birds culled *(posted as a separate scrap on **Post to Stock**)*.
   - **Culling Reason:** Reason for the cull.
   - *High-Mortality Approval:* If **Daily Mortality %** exceeds the Farm's **Daily Mortality Approval Threshold (%)**, **Post to Stock** parks the log in **`Pending Approval`** and **defers all stock moves** until a **Farm Manager** clicks **Approve & Post**.
   - **Remarks:** Select standard remarks *(any remark with **Needs Vet Attention / Escalation** ticked automatically notifies the assigned **Vet**)*.
3. Fill in **Feed & Water** and **Weight & Light** / **Medications**:
   - **Feed Product:** Feed product issued to the pen.
   - **Feed Consumed (Bags):** Broiler feed in **Bags** *(breeder logs use **kg**; auto-computes **Feed per Bird (g)** vs **Expected Feed (g)** and **Variance**)*.
   - **Water Consumed:** Water consumed for the day.
   - **Actual Avg Weight:** Sample bird weight *(compared against **Expected Avg Weight**)*.
   - **Light Hours:** Lighting hours given.
   - **Light Period:** Lighting programme used.
   - **Medications / Vet & Health:** Record vaccine/medication product and dosage.
4. Click **Post to Stock** *(or **Approve & Post** by Farm Manager if approval is triggered)* — *(**Stock Move:** validates a **Stock Scrap** moving **Mortality** to **Mortality Scrap Location** and **Culling** to **Culling Scrap Location**, and deducts feed/medications from the Farm Warehouse. If the product category uses **Automated** inventory valuation, Odoo posts the scrap journal entry automatically; if **Manual**, it updates stock quantities only)*.

### Step 4: Harvest Birds to Abattoir *(Role: Farm Manager)*
1. Go to `Taghini Farm → Abattoir → Abattoir Harvest → New`.
2. Fill in **Source Origin**:
   - **Flock Type:** Choose `Broiler` or `Breeder`.
   - **Flock:** Select the active Flock *(auto-fills **Pen**, **Farm**, and **Available Birds**)*.
   - **Abattoir:** Auto-fills from the Farm's **Default Abattoir** (can be changed).
   - **Date:** Date of dispatch.
3. Fill in **Farm Dispatch** & **Quality Control**:
   - **Birds Dispatched:** Number of live birds being sent *(reduces live flock balance; compared against **Available Birds**)*.
   - **Total Live Weight:** Total weight on dispatch *(auto-computes **Avg Harvest Weight (g)** and is used later to calculate carcass yield % in Abattoir Daily Production)*.
   - **Unrecorded Birds:** Automatically highlights any variance between available and dispatched birds.
   - **Feather Condition:** Rate feather condition before dispatch.
   - **Visual Quality:** Rate overall visual quality before dispatch *(FCR, feed consumed, and meds count auto-calculate under **Performance Analysis**)*.
4. Click **Confirm Dispatch** *(records the Farm's dispatched count/weight and creates the **Daily Production** record for the Abattoir Officer to confirm actual received birds/weight; **Stock Move:** internal transfer from **Pen Stock Location** → **Transit Location**)*.

### Step 5: Abattoir Reception & Verification *(Role: Abattoir Officer / Manager)*
1. Go to `Taghini Farm → Abattoir → Daily Production` and open the auto-created record from **Abattoir Harvest** *(or click **New** and link the **Harvest Reference**)*.
2. Check the header summary:
   - **Birds Dispatched:** Auto-filled from the Farm's **Abattoir Harvest** dispatch.
   - **Input Weight (kg):** Auto-filled total live weight dispatched.
3. Click **Start Reception**, open the **1. Verification (Reception)** tab, and fill in:
   - **Birds Arrived:** Actual live bird count received at the abattoir gate *(auto-computes **Transit Variance** against **Birds Dispatched**)*.
   - **Weight Arrived:** Actual total live weight received at the abattoir *(auto-computes **Average Weight Arrived**)*.
   - **Condition of Birds:** Record overall arrival condition.
   - **Mortality Arrived:** Birds dead on arrival *(auto-computes percentages)*.
   - **Defected Birds:** Birds rejected for defects *(auto-computes percentages)*.
4. Click **Confirm Verification** *(if **Transit Variance** ≠ 0, enter **Variance Reason** and have the Farm Manager click **Approve Transit Variance**; **Stock Move:** internal transfer from **Transit Location** → **Abattoir Location**, and any dead-on-arrival birds are scrapped)*.

### Step 6: Abattoir Slaughtering, QC & Stock Posting *(Role: Abattoir / Farm Manager)*
1. On the verified **Daily Production** record, open the **2. Slaughtering Info** tab and record compliance parameters:
   - **Hanging Start Time:** Time hanging started.
   - **Hanging End Time:** Time hanging ended *(auto-computes **Total Hanging Hour**)*.
   - **Time Last Bird Leaves Chiller:** Chiller exit time.
   - **Packaging/Locking of Blast:** Time the blast freezer was locked.
   - **Bleeding Time:** Bleeding duration.
   - **Evisceration Time:** Evisceration duration.
   - **Scalding Time:** Scalding duration.
   - **Scalding Temp (°C):** Scalding water temperature.
   - **Stunning Time:** Stunning duration.
   - **Stunning Volt (V):** Stunning voltage.
2. Click **Finish Slaughtering** *(moves the batch into **`3. Production (Cutting)`** state; if processing loss exceeds **Processing Loss Threshold %**, have the Farm Manager click **Approve Processing Loss**; **Stock Move:** internal transfer from **Abattoir Location** → **WIP Location**)*.
3. Open the **3. Production Output (Cuts)** tab and fill in:
   - **Chicken Series / Chicken Parts / Chicken Cuts / Residuals / Waste:** Select the product for the output line.
   - **Pieces / Quantity:** Pieces packed on that line.
   - **Weight (Kg):** Line weight *(auto-computes **Yield %** and **Processing Loss (kg)** against **Live Weight In**)*.
   - **Start Time:** Production start time.
   - **End Time:** Production end time.
   - **Attendants Present (%):** Share of the crew present.
   - **Defects Count:** Number of defects recorded.
   - **Dirty Section Score:** Hygiene score for the section.
   - **Cold Room Score:** Cold room condition score.
4. Click **Post to Stock** *(**Stock Move:** moves finished dressed output from **WIP Location** → **Storage / Cold Room Location** and by-products → **By-product Location**; use **Print Production & Yield (TF/ABT/001)** and **Print QA Summary (TF/QA/022)** for compliance printouts)*.
5. Click **Create Bagging** *(generates the linked **Bagging & Freezer** record)*.

### Step 7: Bagging & Move to Freezer *(Role: Abattoir / Packaging Supervisor)*
1. Go to `Taghini Farm → Abattoir → Bagging & Freezer` and open the linked record *(or click the **Bagging** smart button on Daily Production)*.
2. Verify **Batch & Destination**:
   - **Batch / Harvest:** Auto-filled from Daily Production.
   - **Farm:** Auto-filled from the source farm.
   - **Abattoir:** Auto-filled from the producing abattoir.
   - **Checklist:** Linked **Taghini Grading Checklist** used to validate piece counts and weights.
   - **Destination Location:** Defaults to the Abattoir's **Freezer Location** / Cold Room.
3. Fill in **Bagging & Grading Lines**:
   - **Product:** Select the finished product (with **Abattoir Category** and **Grading Series Spec**).
   - **Pieces / Birds:** Packed pieces or birds *(or click **Auto-Fill Expected Bags** to calculate bags from the Taghini pieces-per-bag formula)*.
   - **Total Wgt (Kg):** Total packed weight *(any deviation from the formula triggers a compliance warning)*.
4. Click **Confirm Bagging** → **Move to Freezer / Cold Room** *(**Stock Move:** internal transfer of packed cartons from **Storage Location** → **Freezer Location**)*.

---

## 4. Direct Farm Live-Bird Sales *(Role: Sales / Farm Manager)*
Instead of sending birds to the Abattoir, you can sell live birds directly from an active Flock:
1. Open the active **Broiler Flock** or **Breeder Flock** and click **Direct Live Sale** in the top header *(this creates the pre-filled Sales Order; use `Taghini Farm → Reporting → Direct Farm Live Sales` for viewing and reporting only)*.
2. Fill in the header:
   - **Customer:** Select the buyer.
   - **Direct Farm Live-Bird Sale:** Tick this box to enable farm pen stock validation.
   - **Source Farm:** Farm selling the birds.
   - **Source Pen:** Pen selling the birds *(validated against live stock in the Pen's **Stock Location**)*.
   - **Broiler / Breeder Pen Series:** Active pen series being sold from.
   - **Batch / Batch Lot:** Active batch lot linked to the sale.
3. Fill in **Order Lines**:
   - **Product:** Select a product marked **Bird Variant = True**.
   - **Quantity:** Enter the number of live birds sold.
4. Click **Confirm** *(validates available live birds in the pen; **Stock Move:** creates the customer delivery directly from **Pen Stock Location** → **Customer Location**)*.

---

## 5. Breeder Operations (Batch → Flock → Egg Room → Hatchery)

### Step 1: Receive a Breeder Batch *(Role: Farm Manager)*
You can create a Breeder Batch **automatically via Inventory Receipt (GRN)** or **manually**:
- **Option A — Automatic via Purchase Order / GRN Receipt:** Confirm a **Purchase Order** (`Purchase → Orders → Purchase Orders`) to auto-generate the Receipt (or create a Receipt directly under `Inventory → Operations → Receipts → New`), set **Destination Location** to the Breeder Farm's **Receiving Location** (or Breeder Warehouse), add a product marked **Bird Variant = True** and **Bird Workflow = Breeder Stock**, and click **Validate**. This automatically creates the Breeder Batch and links it back via **Source Receipt / Transfer**.
- **Option B — Manual:** Go to `Taghini Farm → Batches → Breeder Batches → New` and fill in:
  - **Batch Reference:** Auto-generated on save.
  - **Date:** Arrival date of the parent stock.
  - **Farm:** Breeder Farm *(determines the **Receiving Location**)*.
  - **Receiving Location:** Location where parent stock arrives.
  - **Source Receipt / Transfer:** Originating stock picking if auto-created.
  - **Source Type:** Hatchery or vendor origin type.
  - **Source Partner:** Hatchery/vendor name.
  - **Source Reference:** Delivery reference.
  - **Bird Variant:** Select the breeder product (**Bird Variant = True**, **Bird Workflow = Breeder Stock**).
  - **Egg Product:** Hatching egg product produced by this batch *(used later in Daily Pen Logs and Egg Room Operations)*.
  - **Commercial Egg Product:** Commercial egg product produced by this batch.
  - **Standard:** Link the **Breed & Performance Standard** *(used for AA hatchability and weight benchmarks)*.
  - **Female Order Qty:** Female chicks ordered.
  - **Male Order Qty:** Male chicks ordered.
  - **Gift Female Qty:** Bonus female chicks received.
  - **Gift Male Qty:** Bonus male chicks received.
  - **In-Transit Male Mortality:** Males lost in transit.
  - **In-Transit Female Mortality:** Females lost in transit.
  - **On-Premise Male Mortality:** Males lost after arrival.
  - **On-Premise Female Mortality:** Females lost after arrival *(the four fields auto-compute **Stocked Female / Male Qty** and **Remaining Female / Male Qty** available for pen allocation)*.
- Track lifecycle stages on the Batch using the header buttons (with prerequisites):
  - **Mark Received:** Requires **Farm** set.
  - **Mark Sorted:** Requires at least **1 Pen Series** allocated.
  - **Mark Mating** → **Mark Laying** *(requires an active Pen Series)* → **Mark Harvested** → **Close Batch**.

### Step 2: Allocate Breeder Flocks to Pens *(Role: Farm Manager)*
1. On the Breeder Batch, click **Allocate to Pens** (multi-pen **Allocation Wizard** with live Available/Planned counters) or **Allocate Pen Series** *(or go to `Taghini Farm → Flocks → Breeder Flocks → New`)*.
2. Fill in:
   - **Pen / House:** Select the Pen *(checked against **Pen Capacity**; **only one active flock is allowed per pen**)*.
   - **Batch:** Select the Breeder Batch *(shows **Available Batch Females** and **Available Batch Males**; allocations cannot exceed remaining batch stock)*.
   - **Start Date:** Date birds entered the pen *(used to compute **Age Week / Day**)*.
   - **Lifecycle Phase:** Current phase of the flock.
   - **Laying Started:** Tick once the flock is laying.
   - **Initial Females:** Number of hens placed.
   - **Initial Males:** Number of cocks placed *(with females, auto-computes **Total Initial Placed** and the **Males per 100 Females** ratio)*.
3. Click **Activate Flock** to open the flock for daily logging *(**Stock Move:** internal transfer from **Receiving Location** → **Pen Stock Location**)*.

### Step 3: Record Breeder Pen Daily Logs *(Role: Farm User)*
1. Open the active **Breeder Flock** (`Taghini Farm → Flocks → Breeder Flocks`) and click **Log Daily Operations** *(Note: `Taghini Farm → Flocks → Breeder Pen Daily Logs`, `Reporting → Daily Logs → Breeder Pen Operations`, and **Export Breeder 111-Col Ledger (Excel)** are for viewing and exporting only)*.
2. Fill in **Population Balances** tab:
   - **Female Mortality:** Dead females *(auto-computes **Closing Females** and cumulative female mortality %)*.
   - **Female Culls:** Females culled.
   - **Sex-Error Removals:** Females removed for sex error.
   - **Male Mortality:** Dead males *(auto-computes **Closing Males** and cumulative male mortality %)*.
   - **Male Culls:** Males culled.
   - **Males per 100 Females:** Auto-computed from the closing male/female counts.
   - **Main Cause of Death:** Main cause recorded for the day's losses.
   - **Post Mortem Done:** Tick if a post mortem was carried out.
   - **Females In/Out:** Females moved into or out of the pen.
   - **Males In/Out:** Males moved into or out of the pen.
   - **Transfer Pen:** Destination pen when transferring birds out.
3. Fill in **Feed Allocations (Sex-Separate)** tab:
   - **Feed Product:** Feed product issued to the pen.
   - **Feed Batch / Delivery No.:** Feed batch reference *(feed is deducted from the Farm Warehouse on post)*.
   - **Female Feed (kg):** Breeder feed issued to females in **kg** *(auto-computes g/bird vs **AA Feed Benchmark** and variance %)*.
   - **Male Feed (kg):** Breeder feed issued to males in **kg** *(broiler logs use Bags instead)*.
   - **Planned Nil Feed Day:** Tick if a nil-feed day was planned.
   - **Female Cleanup Hours:** Hours females had to clean up feed.
   - **Sex Separate Feeding OK:** Tick if sex-separate feeding was followed.
4. Fill in **Egg Collection** *(visible once laying starts)*, **Biometrics / Environment**, and **Remarks**.
5. **Watch Automated Danger Flags (D01–D27):**
   - **Flags:** Every breeder pen log runs 27 checks and writes `danger_flags`, `danger_count`, and `row_status = 'danger'` when a rule fires.
   - **Checks Covered:** High mortality, feed deviation vs AA, unplanned nil-feed day, water:feed ratio, water drop, heat/cold stress, wet litter, photoperiod drift, BW/uniformity, egg weight, floor eggs (> 2%), cracked eggs (> 1%), mating ratio, sex-separate feeding failure, and footbath checks.
   - **Vet Alert:** Sent automatically to the assigned **Vet** when any flag fires.
6. Click **Post Daily Log** *(if approval is triggered, it parks in `Pending Approval` with no stock movement until Farm Manager clicks **Approve & Post**; **Stock Move:** mortality/culling → **Scrap Location**; pen transfers → destination **Pen Stock Location**; collected hatching eggs → **Egg Room Location**)*.

### Step 4: Egg Room Stock & Dispatch (`Taghini Farm → Egg Room & Hatchery → Egg Room Operations`) *(Role: Egg Room / Farm User)*
1. Go to `Taghini Farm → Egg Room & Hatchery → Egg Room Operations → New`.
2. Fill in **Batch & Harvest Date** (**Batch**, **Date**) and **Egg Stock Reconciliation**:
   - **Opening Stock:** Auto-tracked from daily pen logs.
   - **Received from Pens:** Eggs received from pen collections.
   - **Rejected in Room:** Eggs damaged/rejected in the egg room *(**Stock Move:** moved to **Scrap Location**)*.
   - **Dispatched to Hatchery:** Number of hatching eggs sent to the hatchery.
   - **Dispatch Note No:** Dispatch note reference *(with the quantity above, auto-computes **Closing Stock**, **Transit Loss %**, and **Days Since Last Dispatch**)*.
   - **Confirmed by Hatchery:** Quantity confirmed at hatchery arrival.
3. Fill in **Egg Room Climate & Biosecurity** (**Room Min/Max Temp**, **Room RH**, **Fumigated** toggle).
4. Click **Confirm Dispatch** *(**Stock Move:** moves **Dispatched to Hatchery** eggs from **Egg Room Location** → **Hatchery Location**)*.

### Step 5: Hatchery Dispatch & Incubation (`Taghini Farm → Egg Room & Hatchery → Hatchery Dispatch & Incubation`) *(Role: Hatchery / Farm Manager)*
1. Go to `Taghini Farm → Egg Room & Hatchery → Hatchery Dispatch & Incubation → New` (or open the linked record from Egg Room).
2. Fill in **Dispatch & Setting**:
   - **Egg Room:** Egg Room record being dispatched from.
   - **Batch:** Breeder batch the eggs came from.
   - **Dispatch Note No:** Egg Room dispatch note reference.
   - **Dispatch Date:** Date the eggs left the egg room.
   - **Eggs Dispatched:** Hatching eggs sent.
   - **Received at Hatchery:** Eggs confirmed on arrival.
   - **Set Date:** Date eggs were placed in the incubator.
   - **Eggs Set:** Number of eggs set.
3. Click **Start Incubation**.
4. During candling, fill in **Embryo Breakout & Candling Loss Breakdown** (**Candling Date**, **Infertile Clears**, **Early Dead**, **Mid Dead**, **Late Dead**, **Pipped Dead**, **Contaminated Exploders**) and click **Record Candling**.
5. At hatch, fill in **Hatch Output** (**Saleable Chicks** and **Cull Chicks** — auto-computes **Chicks Hatched**, **Fertility %**, **Hatch % of Set**, **AA Hatch %**, **Chicks per Hen Housed**) and click **Complete Hatch**.
   - *(Culled or spent breeders can only use **Create Harvest** on the Breeder Flock when in the **`Laying`** phase, or be sold via **Direct Live Sale**.)*

---

## 6. Dashboards, Reports, Printed Forms & Import/Export
- **Overview Dashboard (`Taghini Farm → Dashboard → Overview Dashboard`):**
  - **Date Presets:** `30d`, `Month`, `Quarter`, or `Custom`.
  - **Filters:** Status, stage, and alert level.
  - **Broiler Flocks Tab:** Active flocks with mortality, feed, and performance KPIs.
  - **Abattoir Production & Defects Tab:** QC faults, DOA, bagging compliance, and yield %.
  - **Breeder Alerts Tab:** Mating ratio, hatching eggs, and hatchability alerts.
  - **Drill-Down:** Click any row to open the underlying record.
  - **Farm Monitor *(Farm Manager only)*:** Live operational monitoring across farms and pens.
- **Import / Export Daily Logs (`Taghini Farm → Reporting → Daily Logs → Import / Export Daily Logs`):**
  - **Download Import Template:** Blank import workbook with an instructions sheet.
  - **Import:** Upload logs with duplicate handling (`Update` / `Skip` / `Error`).
  - **Auto-Post Stock Moves after Import:** Leave OFF for the review pass; post after checking the draft logs.
  - **Export:** Filter by flock, farm, date, and status to `.xlsx` or `.csv`.
  - *Recommended Import Procedure:* Download the template first, **import unposted** (`Auto-Post` OFF), review the draft logs, and then post.
- **Printed PDF Reports & Exports:**
  - **Abattoir Production & Yield (`TF/ABT/001`):** Production and yield printout from Daily Production.
  - **Abattoir QA Summary (`TF/QA/022`):** QA/compliance printout from Daily Production.
  - **Flock Performance / Print Performance Ledger:** Flock performance and feed ledger.
  - **Breeder Pen:** Per-pen breeder performance report.
  - **Breeder Weekly:** Weekly breeder summary report.
  - **Export Breeder 111-Col Ledger (Excel):** Full breeder workbook export.
- **Stock & Operational Reports (`Taghini Farm → Reporting`):**
  - **Bird Lifecycle Report:** Batch → flock → harvest → production trail for each cycle.
  - **Live Bird Stock (Broilers / Breeders):** Current live birds per flock and pen.
  - **Farm-to-Abattoir Reconciliation:** Dispatched vs received vs processed variances.
  - **Egg Room & Hatchery Stock:** Egg stock by stage (egg room, hatchery, hatch).
  - **Direct Farm Live Sales:** Live-bird sales orders raised from the farm.
  - **Daily Logs:** Filtered log views, including **Breeder Pen Operations**.
  - **Performance & Analytics:** Pivots and graphs comparing actuals against standards.

---

## 7. Worked End-to-End Example (Broiler Batch → Freezer)
1. **Batch Intake:** Validate Receipt for `5,000` Day-Old Chicks into `Receiving Location` → creates Broiler Batch (`5,000` unallocated).
2. **Pen Allocation:** Click **Allocate to Pens** → place `5,000` into `Pen 01` (Capacity `5,500`) → **Activate Flock** (`5,000` move to `Pen 01` Stock Location).
3. **Daily Logs (35–42 days):** Total mortality & culls = `120` birds (scrapped via **Post to Stock**) → `4,880` live birds remain.
4. **Harvest Dispatch:** Create **Abattoir Harvest** for `4,880` birds at `9,760 kg` live weight (avg `2,000 g`) → **Confirm Dispatch** (`Pen 01` → `Transit Location`).
5. **Abattoir Reception:** On **Daily Production**, **Start Reception** → `4,880` arrived, `9,760 kg` → **Confirm Verification** (`Transit` → `Abattoir Location`).
6. **Slaughtering & Stock Posting:** Record **Slaughtering Info** (Hanging, Stunning, Scalding) → **Finish Slaughtering** (`Abattoir` → `WIP`) → enter `3,900 kg` dressed Chicken Series + cuts/parts (`Yield = 39.96%` or ~`72–75%` with cuts/by-products) → **Post to Stock** (`WIP` → `Storage / Cold Room` & `By-product`).
7. **Bagging & Freezer:** Click **Create Bagging** → **Auto-Fill Expected Bags** → **Confirm Bagging** → **Move to Freezer / Cold Room** (`Storage` → `Freezer Location`).

---

## 8. Common Blocks & How to Clear Them

| Block / Error | Why It Happens | How to Clear It |
|---|---|---|
| **Flock list is empty for a Farm User** | Record rule filters farms by **Assigned Users** (`farm_id.user_ids` — unassigned users cannot see the farm at all). | Add the user to **Assigned Users** on the Farm (`Configuration → Farms`). |
| **Pen allocation refused (`already occupied`)** | Only **one active flock per pen** is permitted. | Close or harvest the existing active flock in that pen first. |
| **Daily Log stuck in `Pending Approval`** | Daily mortality % exceeded **Daily Mortality Approval Threshold (%)**; stock moves are **deferred**. | Have a **Farm Manager** click **Approve & Post**. |
| **Cannot delete a Farm/Abattoir record** | Posted production batches, moved bagging records, and confirmed egg room records **cannot be deleted**. | Use offsetting/reversal entries instead of deleting posted records. |
| **Cannot Finish Slaughtering / Post to Stock** | **Transit Variance** ≠ 0 or **Processing Loss** exceeds **Processing Loss Threshold %** (default 35%). | Enter **Variance Reason** and have a **Farm Manager** click **Approve Transit Variance** or **Approve Processing Loss**. |
| **Insufficient live birds on Direct Live Sale** | Pen Stock Location has fewer live birds than ordered. | Check live stock in the Pen's **Stock Location** or reduce order quantity. |
| **Grading compliance warning on Bagging** | Pieces-per-bag or unit weight deviates from **Grading Checklist**. | Adjust bagging lines to match the checklist spec or click **Auto-Fill Expected Bags**. |
