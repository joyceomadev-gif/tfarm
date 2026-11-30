# Taghini Farm Management — Module Guide & Test Manual (v1.6.4)
*Odoo 19.0 Enterprise / Community*

This document is a **hands-on operating and validation manual**. It takes you from an empty database to a fully working farm-to-abattoir inventory lifecycle, one screen at a time, and tells you exactly what to check at each step.

Every setup step and test case lists:

- **Navigation** — the exact menu path and button labels as they appear in the UI.
- **Enter** — the fields to fill and the test values to use.
- **Expect** — what the system must show when it works.
- **Validate** — the database query that proves inventory actually moved.
- **Known issue** — where the current build does not meet the specification, so testers can distinguish a bug from a configuration mistake.

> **Critical navigation note.** Farm User records are filtered by record rule: a Farm User only sees Flocks, Daily Logs, Harvests and Pens for farms listed in that farm's **Assigned Employees / Users**. If a list appears empty, either use a **Farm Manager** account or add your user to the farm. This single rule causes most "the module is broken" reports.

---

## Table of contents

1. [Test environment and conventions](#1-test-environment-and-conventions)
2. [Menu map (verified against the views)](#2-menu-map)
3. [Part 0 — Versioning, migration and upgrade validation (V1–V6)](#part-0--versioning-migration-and-upgrade-validation-v1v6)
4. [Part 1 — Minimal configuration, in order](#part-1--minimal-configuration)
5. [Part 2 — Broiler lifecycle validation (B1–B12)](#part-2--broiler-lifecycle-validation)
6. [Part 3 — Breeder lifecycle validation (R1–R8)](#part-3--breeder-lifecycle-validation)
7. [Part 4 — Report validation (P1–P13)](#part-4--report-validation)
8. [Part 5 — Approval and control validation (A1–A9)](#part-5--approval-and-control-validation)
9. [Part 6 — Reconciliation validation](#part-6--reconciliation-validation)
10. [Workspace mapping: which module functionality serves which workspace](#workspace-mapping)
11. [Part 7 — Known defects and expected failures](#part-7--known-defects)
12. [Part 8 — Sign-off checklist](#part-8--sign-off-checklist)
13. [Appendix A — Data model reference](#appendix-a--data-model-reference)
14. [Appendix B — SQL query library](#appendix-b--sql-query-library)
15. [Appendix C — Excel ledger export test](#appendix-c--excel-ledger-export-test)
16. [Appendix D — Troubleshooting](#appendix-d--troubleshooting)

---

## 1. Test environment and conventions

### 1.1 What you need

| Item | Requirement |
|---|---|
| Odoo | 19.0, module `chicken_farm_module` installed |
| Modules | `stock`, `product`, `sale`, `mail`, `board` (declared dependencies) |
| Users | One **Farm Manager** and one **Farm User** (see L1) |
| Records | 1 company, 2 warehouses (farm + abattoir), 2 pens, 1 abattoir site, 4 products |
| Time | ~45 minutes for the full broiler run, ~30 minutes for the breeder run |

The module does **not** depend on `purchase`. Procurement is tested through a stock receipt, not a purchase order (see B1).

### 1.2 Conventions used in this manual

| Convention | Meaning |
|---|---|
| `A > B > C` | Menu path |
| *Button* | A button in the form header |
| `field` | A field label on the form |
| **Bold** | An expected value or hard requirement |
| `⚠` | Known limitation — record it, do not raise it as a new bug |

### 1.3 Recommended test approach

Run the sections **in order**. Later steps depend on data created earlier:

```
Part 1 (config) → B1–B4 (procurement → pen) → B5–B8 (stock management)
                → B9–B12 (harvest → processing → freezer)
                → Part 3 (breeder, independent track)
                → Parts 4–6 (reports, approvals, reconciliation)
```

### 1.4 Creating a clean test company

For a repeatable run, use a dedicated company and database copy rather than the live database. To reset a specific test:

| Record | How to reset |
|---|---|
| Draft flock / batch | *Cancel*, then delete |
| Posted daily log | **Cannot be deleted** — create an offsetting log with negative values |
| Dispatched or received harvest | **Cannot be deleted** |
| Abattoir batch in `Done` | **Cannot be deleted** |
| Bagging moved to freezer | **Cannot be deleted** |

---

## 2. Menu map

Verified from `views/*.xml`. Use this to find any screen described later.

| Top menu | Sub-menu | Screen |
|---|---|---|
| **Taghini Farm** | Dashboard > Overview Dashboard | KPI board |
| | Dashboard > Farm Monitor *(Farm Manager only)* | Live monitoring |
| | Batches > Broiler Batches | `taghini.chicken.batch` |
| | Batches > Breeder Batches | `taghini.breeder.batch` |
| | Flocks > Broiler Flocks | `taghini.flock` |
| | Flocks > Breeder Flocks | `taghini.breeder.flock` |
| | Flocks > Breeder Pen Daily Logs | `taghini.breeder.pen.log` |
| | Egg Room & Hatchery > Egg Room Operations | `taghini.breeder.egg.room` |
| | Egg Room & Hatchery > Hatchery Dispatch & Incubation | `taghini.breeder.hatchery.dispatch` |
| | Abattoir > Abattoir Harvest | `taghini.harvest` |
| | Abattoir > Daily Production | `taghini.abattoir.batch` |
| | Abattoir > Bagging & Freezer | `taghini.abattoir.bagging` |
| | Reporting > Bird Lifecycle Report | `taghini.bird.lifecycle.report` |
| | Reporting > Live Bird Stock (Broilers) | Active flocks |
| | Reporting > Live Bird Stock (Breeders) | Active breeder flocks |
| | Reporting > Farm-to-Abattoir Reconciliation | Abattoir batches |
| | Reporting > Direct Farm Live Sales | `sale.order` filtered |
| | Reporting > Egg Room & Hatchery Stock | Egg room ledger |
| | Reporting > Daily Logs > Operations (Mortality / Feed / Biometrics / Vet & Health / Harvesting) | Filtered log lists |
| | Reporting > Daily Logs > Import / Export Daily Logs | Bulk wizard |
| | Reporting > Performance & Analytics > Farm Analytics / Abattoir Analytics / Flocks by Farm | Graph + pivot |
| | Reporting > Breeder Pen Operations | Pivot/graph |
| | Reporting > Breeder Performance Analysis | Pivot/graph |
| | Reporting > Export 111-Col Breeder Ledger | Excel wizard |
| | Configuration > Farms | `taghini.farm` |
| | Configuration > Pens / Houses | `taghini.pen` |
| | Configuration > Abattoirs | `taghini.abattoir` |
| | Configuration > Breed & Performance Standards | `taghini.farm.standard` |
| | Configuration > Grading Checklists | `taghini.grading.checklist` |
| | Configuration > Symptoms & Remarks | `taghini.farm.remark` |

---

# Part 0 — Versioning, migration and upgrade validation (V1–V6)

Do this **before** Part 1 when you are working on an existing database, or after any code change.

## 0.1 How the version is defined

Odoo derives the installed version from `__manifest__.py` as `19.0.<version>`.

| Layer | Source | Current value |
|---|---|---|
| Code | `__manifest__.py` → `'version': '1.6.4'` | `1.6.4` |
| Database | `ir_module_module.latest_version` for `chicken_farm_module` | `19.0.1.6.4` |
| Migration folders | `migrations/` | `1.6.0`, `1.6.2`, `1.6.3`, `1.6.4` |
| Dependency baseline | `depends` | `base`, `stock`, `product`, `sale`, `mail`, `board` |

**The two version numbers must always agree.** A code version higher than the database version means the module is out of date in the database and must be upgraded; the reverse means the database has a newer version than the deployed code and you are running the wrong branch.

## 0.2 When migration scripts execute

Odoo runs `migrations/<version>/pre-migrate.py` **before** the models load and `post-migrate.py` **after**, and **only when upgrading from a strictly lower installed version**.

| Situation | Do `migrations/` scripts run? |
|---|---|
| Fresh install of a new database | **No** — there is no previous version |
| Upgrade from 1.6.3 to 1.6.4 | Yes — only `migrations/1.6.4/` |
| Upgrade from 1.6.0 to 1.6.4 | Yes — `1.6.2`, `1.6.3`, `1.6.4` in order (1.6.0 already applied) |
| Reinstall / upgrade the same version | **No** |
| Database restored from a dump with a higher `latest_version` | **No** — the upgrade is skipped silently |

> This is the most common migration mistake: a fresh install never runs the scripts, then someone restores old data into it and expects 1.6.x clean-up to have happened. Verify with the queries in V1.

## 0.3 What each migration actually does

| Version | Pre-migrate | Post-migrate |
|---|---|---|
| **1.6.0** | Adds missing stored columns on `taghini_daily_log`, `taghini_flock`, `taghini_pen`; backfills NULL `taghini_pen.farm_id` by creating `Main Farm Site`; fixes NULL `standard_type` / `farm_type`; deletes rules, ACLs and views belonging to the removed model `taghini.breeder.daily.log` | Migrates legacy `taghini_breeder_daily_log` rows into `taghini_breeder_pen_log`, then renames the old table to `legacy_taghini_breeder_daily_log_backup`; recalculates breeder batch allocations; backfills `farm_id`, `warehouse_id`, `name` and `feed_product_id` on daily logs; recomputes `taghini_flock.current_birds` |
| **1.6.2** | Re-asserts the 1.6.0 columns | Reassigns daily-log names; recomputes flock metrics again |
| **1.6.3** | Logging only | Backfills `maturity_age_days = 42` on broiler standards; backfills bagging `destination_location_id`; backfills QA `storage_class`/`is_within_spec`; backfills bagging traceability fields from abattoir batches |
| **1.6.4** | — | Creates a `taghini.farm` for every farm warehouse that lacks one; links `farm_id` on pens, flocks, batches, daily logs, harvests, abattoir batches, bagging and all breeder records |

## 0.4 Supported upgrade procedure

**Step 1 — back up the database.** Never skip this; the 1.6.0 script performs `DELETE` and `ALTER TABLE`.

**Step 2 — confirm the starting version.**

```sql
SELECT name, latest_version, state FROM ir_module_module WHERE name = 'chicken_farm_module';
```

**Step 3 — run the repair utility (optional but recommended), then the upgrade.**

```bash
# from inside the Odoo container, or with the same config/addons path
docker exec -it <odoo-container> python3 \
  /mnt/odoo-source/chicken_farm_addons/chicken_farm_module/scripts/migrate_taghini_database.py \
  -d Taghini_live --dry-run

# apply only after the dry run is clean
docker exec -it <odoo-container> python3 \
  /mnt/odoo-source/chicken_farm_addons/chicken_farm_module/scripts/migrate_taghini_database.py \
  -d Taghini_live

# run the module upgrade (restart-based; do not use --stop-after-init on a live server)
docker exec -it <odoo-container> odoo -c /etc/odoo/odoo.conf -d Taghini_live -u chicken_farm_module --stop-after-init
```

The bundled `scripts/auto_upgrade.sh` performs steps 3a and 3b in one go:

```bash
docker exec -it <odoo-container> bash \
  /mnt/odoo-source/chicken_farm_addons/chicken_farm_module/scripts/auto_upgrade.sh Taghini_live
```

**Step 4 — restart the server normally** so the new registry, views and assets load.

## V1 — Version consistency

**Validate:**

```sql
SELECT name, latest_version, state
FROM ir_module_module
WHERE name IN ('chicken_farm_module','stock','product','sale','mail','board')
ORDER BY name;
```

| Check | Pass condition |
|---|---|
| `latest_version` | `19.0.1.6.4` |
| `state` | `installed` |
| Any `state = 'to upgrade'` | Must be **none** after a completed upgrade |

A lingering `to upgrade` means the server has not been restarted since the flag was set, or a migration raised and rolled back.

## V2 — Upgrade actually executed

**Validate:** the container log must contain the migration banners, in ascending order:

```bash
docker logs <odoo-container> 2>&1 | grep -i "Migration to v1\.6\|Post-Migration\|Pre-Migration"
```

**Expect** entries like `Starting Post-Migration to v1.6.4...` and `Post-Migration to v1.6.4 completed successfully.`

| Check | Pass condition |
|---|---|
| Banner for the target version | present |
| "completed successfully" for the target version | present |
| Any traceback between the two | **none** |

## V3 — 1.6.0 legacy breeder-log migration

The script moves rows out of `taghini_breeder_daily_log` and renames the table. Verify both halves:

```sql
SELECT tablename FROM pg_tables
WHERE schemaname = 'public'
  AND (tablename LIKE '%breeder_daily_log%' OR tablename LIKE 'legacy%');

SELECT count(*) AS backup_rows FROM legacy_taghini_breeder_daily_log_backup;
SELECT count(*) AS migrated FROM taghini_breeder_pen_log WHERE name LIKE 'BPLOG/MIG/%';
```

| Check | Pass condition |
|---|---|
| `legacy_taghini_breeder_daily_log_backup` | exists, row count matches the pre-upgrade legacy count |
| `taghini_breeder_pen_log` rows named `BPLOG/MIG/%` | equals the legacy count |
| `taghini_breeder_daily_log` | **should not exist** — see V6, defect 33 |

## V4 — 1.6.4 farm backfill

**Validate:** every farm warehouse should now have a farm, and operational records should carry `farm_id`.

```sql
SELECT w.id, w.name FROM stock_warehouse w
WHERE UPPER(COALESCE(w.name,'')) NOT LIKE '%ABATTOIR%'
  AND w.id NOT IN (SELECT warehouse_id FROM taghini_farm WHERE warehouse_id IS NOT NULL);

SELECT count(*) FILTER (WHERE farm_id IS NOT NULL) AS with_farm, count(*) AS total
FROM taghini_flock;

SELECT count(*) FILTER (WHERE farm_id IS NOT NULL) AS with_farm, count(*) AS total
FROM taghini_daily_log;
```

| Check | Pass condition |
|---|---|
| Unlinked farm warehouses | **0 rows** |
| `taghini_flock.farm_id` populated | all rows |
| `taghini_daily_log.farm_id` populated | all rows |

## V5 — What the migration does *not* do (lifecycle transactions)

The 1.6.4 script backfills **farm links only**. It cannot rebuild lifecycle history, because the historical `stock_move` rows were created before `farm_tx_type` existed and there is no reliable way to infer the stage, pen or receipt for them.

**Consequence — set expectations before testing:**

- The **Bird Lifecycle Report will stay empty for all pre-upgrade activity**.
- It starts producing rows only from the first operation performed through the module **after** the upgrade (B1 onward).
- Historical stock quantities are left exactly as they were, so any pre-existing pen imbalance remains until it is manually reconciled (see Part 6).

```sql
-- This is expected to be 0 immediately after an upgrade, and to grow as new activity runs
SELECT farm_tx_type, count(*) FROM stock_move
WHERE farm_tx_type IS NOT NULL GROUP BY 1;
```

| Check | Pass condition |
|---|---|
| Immediately after upgrade | 0 rows — **expected, not a bug** |
| After running B1–B12 | one row per stage of the lifecycle |

> **Live-database fact:** `Taghini_live` was upgraded to `19.0.1.6.4`, and this query still returns **0 rows** — the upgrade succeeded, but no operation has been run through the module since. That is why the lifecycle report is empty in production.

## V6 — The in-code "auto-migration" hook

`models/daily_log.py` contains a `_register_hook` that (a) re-runs `ALTER TABLE … ADD COLUMN IF NOT EXISTS` and (b) compares the installed version to a **hardcoded constant** and writes `state = 'to upgrade'` when the database is older.

**What to verify:**

```sql
SELECT name, latest_version, state FROM ir_module_module WHERE name = 'chicken_farm_module';
```

| Check | Pass condition |
|---|---|
| State after a normal server restart | stays `installed` (must not flip to `to upgrade`) |
| Container log on start | no repeated "AUTO-MIGRATION RULE" warnings for an already-current database |

**Why this matters:** the constant is `19.0.1.6.2` while the module is at `1.6.4`. It therefore cannot detect a 1.6.3 or 1.6.4 upgrade, and it can never trigger for future versions. Treat the hook as **non-functional** and upgrade explicitly with `-u` (V2). See defect 29 in Part 7.

---

# Part 1 — Minimal configuration

The lifecycle only works if the warehouse → location → farm → pen chain is complete. Do these **in order**; each step depends on the previous one.

## L1 — Create the test users and groups

**Navigation:** `Settings > Users & Companies > Users`

1. Open your own user, scroll to **Access Rights**.
2. Under *Taghini Farm*, tick **Farm Manager** (implies Farm User).
3. Create a second user and give them **Farm User** only.
4. Save.

**Expect:** Both users can open the `Taghini Farm` app. Only the manager sees *Farm Manager* menu items and the *Farm Monitor* dashboard.

**Validate:**

```sql
SELECT u.login, g.name
FROM res_users u
JOIN res_groups_users_rel r ON r.uid = u.id
JOIN res_groups g ON g.id = r.gid
WHERE g.name IN ('Farm User','Farm Manager')
ORDER BY g.name, u.login;
```

> If this query returns nothing, every later list will look empty for non-admin users.

---

## L2 — Create the products

**Navigation:** `Inventory > Products > Products` (or `Purchase > Products`)

Create these four products. The **General Information** tab carries the poultry fields.

| # | Product name | Type | `bird_variant` | `bird_flow` | `bird_sex` | `abattoir_type` | Purchase OK | Sale OK |
|---|---|---|---|---|---|---|---|---|
| 1 | `Test Ross 308 Broiler DOC` | Storable | ☑ | Commercial Broiler | Both Sexes | — | ☑ | ☐ |
| 2 | `Test Arbor Acres Female DOC` | Storable | ☑ | Breeder Stock | Female | — | ☑ | ☐ |
| 3 | `Test Arbor Acres Male DOC` | Storable | ☑ | Breeder Stock | Male | — | ☑ | ☐ |
| 4 | `Test Whole Dressed Chicken` | Storable | ☐ | — | — | Series | ☐ | ☑ |

Add two more for the processing test (needed for the cut and residual tabs):

| # | Product name | `abattoir_type` | UoM |
|---|---|---|---|
| 5 | `Test Chicken Cuts` | Cuts | Units |
| 6 | `Test Offal / By-Products` | Residuals | Units |

**Expect:** `bird_variant = True` is what makes the module treat the product as a live bird. **If this flag is off, no batch will be created on receipt and no pen will accept the stock.**

**Validate:**

```sql
SELECT pp.id, pt.name->>'en_US' AS product, pt.bird_variant, pt.bird_flow, pt.bird_sex, pt.abattoir_type
FROM product_product pp JOIN product_template pt ON pt.id = pp.product_tmpl_id
WHERE pt.name->>'en_US' LIKE 'Test %';
```

### ⚠ Master-data warning

The live database currently has flocks running on a product named `STARTER` with `abattoir_type = Series`, and harvests on a product named `oss 308 Standard` with `bird_variant = False`. Both are wrong and break traceability. Always confirm `bird_variant` before allocating.

---

## L3 — Prepare the warehouses and stock locations

**Navigation:** `Inventory > Configuration > Warehouses` and `Inventory > Configuration > Locations`

Create (or reuse) two warehouses:

| Warehouse | Code | Purpose |
|---|---|---|
| `Test Broiler Farm` | `TBF` | Farm operations |
| `Test Abattoir` | `TAB` | Slaughter and cold chain |

Under each warehouse, create these internal locations (the module can auto-create most of them, but for testing create them explicitly so you can see the movements):

**Farm warehouse (`TBF`):**

| Location name | Type | Used for |
|---|---|---|
| `TBF/Pen 01` | Internal | Pen 1 floor |
| `TBF/Pen 02` | Internal | Pen 2 floor |
| `TBF/Farm Receiving` | Internal | Birds awaiting allocation |

**Abattoir warehouse (`TAB`):**

| Location name | Type | Used for |
|---|---|---|
| `TAB/Live Birds` | Internal | Intake |
| `TAB/WIP` | Internal | Slaughter work-in-progress |
| `TAB/Finished Goods` | Internal | Post-production storage |
| `TAB/By-Products` | Internal | Offal and residuals |
| `TAB/Freezer 01` | Internal | Cold room / freezer |

**Expect:** Every location is `Internal` usage. `Production`, `Scrap` and `Inventory adjustment` are provided by Odoo automatically.

**Validate:**

```sql
SELECT sl.id, sl.complete_name, sl.usage
FROM stock_location sl
WHERE sl.complete_name LIKE 'TBF/%' OR sl.complete_name LIKE 'TAB/%'
ORDER BY sl.complete_name;
```

> `Could not find a Virtual Production location` errors later mean Odoo's `Production` location (usage `production`) is missing for your company.

---

## L4 — Create the farm

**Navigation:** `Taghini Farm > Configuration > Farms > New`

| Field | Test value | Notes |
|---|---|---|
| `Farm Name` | `Test Broiler Farm` | |
| `Farm Type` | Broiler | Breeder/Mixed for the breeder track |
| `Warehouse` | `Test Broiler Farm (TBF)` | **This is the critical link** |
| `Main Stock Location` | auto-filled | Read-only |
| `Farm Receiving / Holding Location` | `TBF/Farm Receiving` | Auto-created if left blank |
| `Default Abattoir` | `Test Abattoir` | Filled in L5 — save the farm first, then set |
| `Daily Mortality Approval Threshold (%)` | `2` | Mortality above this needs approval |
| `Farm Manager` / `Vet` / `Managing Director` | your test users | MD receives discrepancy alerts |
| `Assigned Employees / Users` | add the Farm User | Required for record rules |

**Expect after save:**

- `Farm Code / ID` shows a sequence such as `FRM/2026/001`.
- `Farm Receiving` is created automatically under the warehouse if you left it empty.
- The smart buttons *Pens*, *Active Flocks*, *Live Birds* all show 0.

**Validate:**

```sql
SELECT id, name, code, farm_type, warehouse_id, receiving_location_id, default_abattoir_id
FROM taghini_farm WHERE name = 'Test Broiler Farm';
```

`receiving_location_id` must **not** be NULL. If it is, procurement will not land in Farm Receiving.

### ⚠ Fields only visible in Developer Mode

`Mortality Scrap Location` and `Culling Scrap Location` are hidden unless Developer Mode is on (`Settings > Activate the developer mode`). Leave them empty — the module creates them on first use. The **Harvest Transit** location is also auto-created at the first dispatch and is not on the form.

---

## L5 — Create the abattoir site

**Navigation:** `Taghini Farm > Configuration > Abattoirs > New`

| Field | Test value |
|---|---|
| `Abattoir Name` | `Test Abattoir` |
| `Warehouse` | `Test Abattoir (TAB)` |
| `Live Bird Intake Location` | `TAB/Live Birds` |
| `Processing / WIP Location` | `TAB/WIP` |
| `Storage / Freezer Location` | `TAB/Finished Goods` |
| `By-Products Location` | `TAB/By-Products` |
| `Cold Room Location` | `TAB/Freezer 01` |
| `Freezer Location` | `TAB/Freezer 01` |
| `Max Normal Processing Loss (%)` | `35` |
| `Abattoir Manager` | your manager user |

**Expect:** `Abattoir Code / ID` auto-sequences to `ABT/2026/001`.

Then go back to **L4** and set `Default Abattoir = Test Abattoir` on the farm.

### ⚠ Locations created on demand, not on the form

`DOA / Reception Scrap`, `Processing Waste` and `Transit Variance Loss` locations are **not on the form**. They are created automatically the first time they are needed (reception with mortality, processing loss, transit variance). Verify with:

```sql
SELECT name, usage FROM stock_location
WHERE name IN ('Abattoir DOA Mortality','Abattoir Processing Waste','Farm-to-Abattoir Transit Loss','Farm-to-Abattoir Transit');
```

---

## L6 — Create the pens

**Navigation:** `Taghini Farm > Configuration > Pens / Houses > New`

Create two pens with **a real capacity** — this is what makes the over-stocking guard work:

| Field | Pen 01 | Pen 02 |
|---|---|---|
| `Pen Name` | `Pen 01` | `Pen 02` |
| `Farm` | Test Broiler Farm | Test Broiler Farm |
| `Pen Stock Location` | `TBF/Pen 01` | `TBF/Pen 02` |
| `Housing System` | Open-sided, Deep Litter | Open-sided, Deep Litter |
| `Floor Area (m²)` | 1000 | 1000 |
| `Chicks Capacity (Max)` | **5000** | **5000** |
| `Stocking Density` | auto = 5.00 | auto = 5.00 |

**Expect:** `Pen ID` auto-sequences to `PEN/2026/001`. `Stocking Density` = Capacity ÷ Floor Area.

### ⚠ Every pen in the live database has Capacity = 0

`Capacity = 0` **disables** the capacity constraint completely (`if rec.pen_model_id.capacity > 0`). All 42 pens in `Taghini_live` are at 0, so over-stocking is currently impossible to prevent. Always set a capacity on test and production pens.

**Validate:**

```sql
SELECT p.id, p.name, p.capacity, p.floor_area_m2, p.stocking_density, sl.complete_name AS location
FROM taghini_pen p JOIN stock_location sl ON sl.id = p.location_id
JOIN taghini_farm f ON f.id = p.farm_id
WHERE f.name = 'Test Broiler Farm';
```

---

## L7 — Create the breed and performance standard

**Navigation:** `Taghini Farm > Configuration > Breed & Performance Standards > New`

Header:

| Field | Test value |
|---|---|
| `Standard Name` | `Test Ross 308 Standard` |
| `Breed` | `Ross 308` |
| `Standard Type` | Broiler |
| `Maturity Age (Days)` | `42` |
| `Maturity Weight (g)` | `0` (no weight gate) |

Add 4–6 **Rules** lines covering the ages you will log:

| Min Age (Days) | Max Age (Days) | Recommended Feed | Expected Feed (g/bird) | Target Weight (g) |
|---|---|---|---|---|
| 0 | 10 | Starter feed | 25 | 180 |
| 11 | 24 | Grower feed | 90 | 1100 |
| 25 | 42 | Finisher feed | 160 | 2400 |

**Expect:** Daily logs pick `Feed Type` and `Exp. Feed` / `Exp. Avg Wgt` automatically from the age rule.

### ⚠ Maturity: `0` does not disable the age check

The code is `target_age = maturity_age_days if maturity_age_days > 0 else 42`. Setting the maturity age to `0` falls back to **42 days**, it does not disable the gate. To test harvesting quickly, either:

- set `Maturity Age (Days) = 1` **and** backdate the flock's `Stocking Date` to yesterday, or
- backdate `Stocking Date` by 43 days and keep 42.

---

## L8 — Create the grading checklist (needed for bagging)

**Navigation:** `Taghini Farm > Configuration > Grading Checklists > New`

| Field | Test value |
|---|---|
| `Checklist Name` | `Test Taghini Grading` |
| `Code` | `TF-GRADE-TEST` |
| `Is Default` | ☑ |

Add one line:

| Series / SKU | Pieces per Bag | Exp Bag Wgt Min (Kg) | Exp Bag Wgt Max (Kg) |
|---|---|---|---|
| `Whole` | 20 | 14 | 16 |

**Expect:** Bagging lines auto-match this spec and flag `Penalty Risk` when bags are out of tolerance.

---

## L9 — Seed standard remarks (so mortality has a reason)

**Navigation:** `Taghini Farm > Configuration > Symptoms & Remarks`

Confirm the demo data exists (or add rows). Remarks with `Need Escalation` ticked notify the vet when selected on a daily log.

---

## Configuration checkpoint

Run this before starting the lifecycle tests. **All four checks must pass.**

```sql
-- 1. Farm has receiving location, warehouse and abattoir
SELECT name, warehouse_id IS NOT NULL AS has_wh,
       receiving_location_id IS NOT NULL AS has_receiving,
       default_abattoir_id IS NOT NULL AS has_abattoir
FROM taghini_farm WHERE name = 'Test Broiler Farm';

-- 2. Abattoir has intake, WIP and storage
SELECT name,
       abattoir_location_id IS NOT NULL AS has_intake,
       wip_location_id IS NOT NULL AS has_wip,
       storage_location_id IS NOT NULL AS has_storage
FROM taghini_abattoir WHERE name = 'Test Abattoir';

-- 3. Pens have capacity and a distinct location
SELECT name, capacity, location_id FROM taghini_pen ORDER BY id DESC LIMIT 2;

-- 4. Bird product is a bird variant
SELECT pt.name->>'en_US', pt.bird_variant FROM product_template pt
WHERE pt.name->>'en_US' = 'Test Ross 308 Broiler DOC';
```

| Check | Pass condition |
|---|---|
| 1 | `has_wh`, `has_receiving`, `has_abattoir` all `t` |
| 2 | `has_intake`, `has_wip`, `has_storage` all `t` |
| 3 | `capacity > 0`, and the two pens have **different** `location_id` |
| 4 | `bird_variant = t` |

> **Do not proceed** if check 1 or 4 fails. Every downstream step will silently skip.

---

# Part 2 — Broiler lifecycle validation

Each test is a self-contained procedure with an explicit pass condition. Record results in the [sign-off checklist](#part-8--sign-off-checklist).

## B1 — Procurement receipt creates a batch and lands in Farm Receiving

**Purpose:** Supplier birds must arrive in Farm Receiving and generate a traceable batch.

**Navigation:** `Inventory > Operations > Receipts > New`

1. `Operation Type`: **Receipts** into `Test Broiler Farm (TBF)`.
2. `Vendor`: any test partner.
3. `Order Lines`:

| Product | Demand |
|---|---|
| `Test Ross 308 Broiler DOC` | **5,000** |

4. *Confirm*, set `Done` quantity to **5,000**, then *Validate*.

**Expect:**

- `Taghini Farm > Batches > Broiler Batches` contains a new batch **in state `Received`**.
- Batch `Purchased Quantity` = **5,000**, `Supplier` = the vendor, `Source Receipt / Transfer` = the picking reference.
- On the batch form, `Available in Receiving` = **5,000**.
- The stock did **not** land in `TBF/Stock` — it landed in `TBF/Farm Receiving`.

**Validate:**

```sql
-- The batch exists and is linked to the receipt
SELECT b.name, b.total_quantity, b.state, b.picking_id, b.receiving_location_id, b.product_id
FROM taghini_chicken_batch b ORDER BY b.id DESC LIMIT 1;

-- The birds are physically in Farm Receiving
SELECT sl.complete_name, sq.quantity
FROM stock_quant sq JOIN stock_location sl ON sl.id = sq.location_id
WHERE sl.complete_name = 'TBF/Farm Receiving';
```

| Check | Pass condition |
|---|---|
| Batch state | `received` |
| Quantity | 5,000 |
| `picking_id` | **not null** |
| Quant in `TBF/Farm Receiving` | 5,000 |

**Known issues:**
- There is **no purchase-order reference** anywhere. `depends` does not include `purchase`, so a PO cannot be linked. ⚠
- `Expected Maturity Date`, `Supervisor`, `Vet` and `QA Officer` exist on the form but are **not auto-populated**.

**If it fails:** confirm the product has `bird_variant = True` and the receipt destination was the warehouse's **main stock** location (not a pen). The redirect only fires when `location_dest_id == warehouse.lot_stock_id`.

---

## B2 — Review the batch and its allocation status

**Navigation:** `Taghini Farm > Batches > Broiler Batches` → open the batch

**Expect:**

| Field | Value |
|---|---|
| `Allocation Status` | **Unallocated** |
| `Allocated Qty` | 0 |
| `Remaining Qty` | 5,000 |
| `Purchased Qty` | 5,000 |
| `Available in Receiving` | 5,000 |

`Allocated Flocks / Pens` tab is empty. *Allocate to Pens* is visible.

**Validate:** nothing to change — this is a read-only checkpoint.

---

## B3 — Allocate the batch across multiple pens (draft)

**Purpose:** Prove one batch can be split across several pens without moving stock yet.

**Navigation:** On the batch → *Allocate to Pens*

| Header field | Value |
|---|---|
| `Batch Type` | Broiler |
| `Broiler Batch` | the B1 batch |
| `Farm` | Test Broiler Farm |
| `Placement Date` | today |
| `Bird Variant` | Test Ross 308 Broiler DOC |
| `Growth Profile` | Test Ross 308 Standard |

`Available Unallocated Birds` must show **5,000**.

**Pen Allocations** lines:

| Pen | Birds to Allocate |
|---|---|
| `Pen 01` | 3,000 |
| `Pen 02` | 2,000 |
| **Total Planned Allocation** | **5,000** |

Click **Create Draft Allocations**.

**Expect:**

- Two **Draft** flocks are created and opened in a list.
- `Batches > Broiler Batches` now shows `Allocated 5,000`, `Remaining 0`, `Allocation Status = Full`.
- **No stock has moved** — `TBF/Farm Receiving` still holds 5,000.

**Validate:**

```sql
SELECT b.name, b.total_quantity, b.allocated_quantity, b.remaining_quantity, b.allocation_status
FROM taghini_chicken_batch b ORDER BY b.id DESC LIMIT 1;

SELECT f.flock_code, f.name, f.quantity_placed, f.state, p.name AS pen, f.placement_move_id
FROM taghini_flock f JOIN taghini_pen p ON p.id = f.pen_model_id
WHERE f.batch_id = (SELECT max(id) FROM taghini_chicken_batch);
```

| Check | Pass condition |
|---|---|
| Flocks created | 2, both `draft` |
| `allocation_status` | `full` |
| `remaining_quantity` | 0 |
| `placement_move_id` | **NULL** (correct — stock not moved yet) |

**Negative test — over-allocation:** repeat the wizard and try 5,500. **Expect** a blocking error: *"Allocation Exceeds Pen Capacity"* or *"Total planned allocation exceeds unallocated batch quantity"*.

**Negative test — capacity:** set `Pen 01` capacity to 2,500 and allocate 3,000. **Expect** a blocking error.

---

## B4 — Activate the flocks (this is the actual inventory transfer)

**Purpose:** Reduce Farm Receiving and increase each pen. This is the module's core "move, never duplicate" step.

**Navigation:** `Taghini Farm > Flocks > Broiler Flocks` → open the first draft flock → *Activate Flock* → repeat for the second.

**Expect after the first activation:**

- Flock state becomes **In Progress**.
- Batch state moves to `In Progress` (or `Allocated` if fully allocated).
- `TBF/Farm Receiving` drops by 3,000.
- `TBF/Pen 01` rises to 3,000.
- The flock's placement move appears in the chatter/history.

**Validate:**

```sql
-- Stock actually moved
SELECT sl.complete_name, sq.quantity
FROM stock_quant sq JOIN stock_location sl ON sl.id = sq.location_id
WHERE sl.complete_name IN ('TBF/Farm Receiving','TBF/Pen 01','TBF/Pen 02')
ORDER BY sl.complete_name;

-- Tagged lifecycle moves exist
SELECT id, farm_tx_type, farm_id, pen_id, chicken_batch_id, source_picking_id,
       location_id, location_dest_id, product_uom_qty, state
FROM stock_move WHERE farm_tx_type = 'pen_allocation' ORDER BY id DESC;
```

| Check | Pass condition |
|---|---|
| Receiving after both activations | **0** |
| Pen 01 / Pen 02 | **3,000 / 2,000** |
| `farm_tx_type` | `pen_allocation` |
| `farm_id`, `pen_id`, `chicken_batch_id`, `source_picking_id` | **all populated** on the move |

This is the first point where the Bird Lifecycle Report should start showing rows (see P1).

**Negative test — insufficient receiving stock:** try to activate a flock for 6,000 when receiving holds 0. **Expect:** *"Insufficient birds in Farm Receiving Location"*.

**Negative test — occupied pen:** activate a second flock into `Pen 01` while the first is active. **Expect:** *"This Pen is already occupied by an Active Series"*.

---

## B5 — Record mortality and post it to inventory

**Purpose:** A death must reduce pen stock, not just a counter.

**Navigation:** `Flocks > Broiler Flocks` → open a flock → *Add Daily Log*

| Field | Value |
|---|---|
| `Date` | today |
| `Mortality` | **20** |
| `Feed Type` | auto from standard |
| `Bags` | 5 |
| `Actual Avg Wgt (g)` | 300 |
| `Water (L)` | 400 |
| `Standard Remarks` | pick one with escalation if testing vet alerts |

Save, then click **Post to Stock**.

**Expect:**

- `Status` becomes **Posted**.
- `Daily Mort %` = 20 ÷ birds at start of day.
- `Cumm. Mortality` and `Cumm. Mort %` update.
- Pen location drops by 20; a scrap `SP/…` is created against `Farm Mortality`.
- The flock's `Total Mortality` and `Mortality %` update.

**Validate:**

```sql
SELECT sl.complete_name, sq.quantity
FROM stock_quant sq JOIN stock_location sl ON sl.id = sq.location_id
WHERE sl.complete_name = 'TBF/Pen 01';

SELECT s.name, s.scrap_qty, s.state, s.origin, sl2.complete_name AS scrap_location
FROM stock_scrap s JOIN stock_location sl2 ON sl2.id = s.scrap_location_id
ORDER BY s.id DESC LIMIT 3;
```

| Check | Pass condition |
|---|---|
| Pen quant | 3,000 − 20 = **2,980** |
| Scrap | 1 new record, qty 20, state `done`, location *Farm Mortality* |
| Log state | `done` |

**⚠ Critical business rule:** a **draft** daily log still reduces the flock's `Current Birds` (the compute reads all logs) but creates **no** stock move. In the live database 532 of 538 logs are draft, carrying 3,646 deaths — the farm report and the warehouse therefore disagree. Always post logs, and treat a large draft backlog as a data-integrity incident.

---

## B6 — High-mortality approval

**Purpose:** Mortality above the farm threshold must not post without a manager.

**Setup:** Farm `Daily Mortality Approval Threshold (%)` = **2**.

**Navigation:** *Add Daily Log* on a flock with a large daily mortality.

| Field | Value |
|---|---|
| `Mortality` | a number that is **> 2% of birds at start of day**, e.g. 100 on a 2,900-bird flock |

Click *Post to Stock*.

**Expect:**

- Log state becomes **Pending Approval** (not Posted).
- Chatter message: *"Daily mortality X% exceeds threshold Y%. Pending Farm Manager approval."*
- **No scrap, no stock move, pen quantity unchanged.**

**Validate:**

```sql
SELECT name, state, mortality, daily_mortality_percent, approved_by
FROM taghini_daily_log ORDER BY id DESC LIMIT 1;
```

| Check | Pass condition |
|---|---|
| `state` | `pending_approval` |
| `approved_by` | NULL |
| Pen quant | unchanged |

Then as a **Farm Manager**, click **Approve & Post**. **Expect** state `done`, `Approved By` set, scrap created, pen reduced.

**⚠ Gap:** the threshold gates `mortality` only. `Approved Culling` on the same log is **not** gated.

---

## B7 — Approved culling is a separate transaction

**Navigation:** *Add Daily Log* → `Approved Culling` = **15**, `Culling Reason` = `Leg deformity`.

**Expect after posting:**

- A **second, separate** scrap against *Farm Culling* (not *Farm Mortality*).
- The scrap origin reads `Culling (Leg deformity) …`.
- Pen reduces by 15 more.

**Validate:**

```sql
SELECT s.name, s.scrap_qty, s.origin, sl.complete_name
FROM stock_scrap s JOIN stock_location sl ON sl.id = s.scrap_location_id
WHERE s.origin ILIKE '%Culling%' ORDER BY s.id DESC LIMIT 3;
```

| Check | Pass condition |
|---|---|
| Scrap location | *Farm Culling*, not *Farm Mortality* |
| Origin | contains the reason |

---

## B8 — Direct live-bird sale from the pen

**Purpose:** A farm-gate sale must leave the pen directly and never touch the abattoir.

**Navigation:** `Flocks > Broiler Flocks` → open an **active** flock → *Direct Live Sale*

1. Confirm `Direct Farm Live-Bird Sale` is ticked and `Source Pen`, `Source Farm`, `Broiler Batch` are pre-filled.
2. `Customer`: any test customer.
3. `Order Lines`: product **Test Ross 308 Broiler DOC**, quantity **100**.
4. *Confirm* the order, then open the generated delivery and *Validate*.

**Expect:**

- Order state `Sales`, delivery validated.
- Pen stock drops by 100.
- Flock `Direct Sales Qty` = 100, `Current Birds` drops by 100.
- The delivery stock move is tagged `direct_sale` with farm, pen and batch references.

**Validate:**

```sql
SELECT sq.quantity FROM stock_quant sq JOIN stock_location sl ON sl.id = sq.location_id
WHERE sl.complete_name = 'TBF/Pen 01';

SELECT so.name, so.state, so.is_farm_live_sale, so.pen_id, so.chicken_batch_id
FROM sale_order so WHERE so.is_farm_live_sale ORDER BY so.id DESC LIMIT 3;

SELECT id, farm_tx_type, pen_id, chicken_batch_id, product_uom_qty
FROM stock_move WHERE farm_tx_type = 'direct_sale' ORDER BY id DESC;
```

| Check | Pass condition |
|---|---|
| Pen quant | reduced by the sold quantity |
| `is_farm_live_sale` | `t` |
| Move `farm_tx_type` | `direct_sale` |

**Negative test:** order more than the pen holds. **Expect:** *"Insufficient live birds in Pen"*.

---

## B9 — Harvest and dispatch to the abattoir

**Purpose:** Birds leave the pen into transit and stop being farm inventory.

**Pre-requisite:** the flock must be **mature**. Backdate `Stocking Date` by 43 days (or set maturity age to 1 and backdate by 1 day).

**Navigation:** `Flocks > Broiler Flocks` → open the flock → *Create Harvest*

| Field | Value |
|---|---|
| `Flock Type` | Commercial Broiler Flock |
| `Source Broiler Batch` | pre-filled |
| `Destination Abattoir` | Test Abattoir |
| `Harvest Date` | today |
| `Birds Dispatched (Head)` | **900** |
| `Total Live Weight (Kg)` | **1,800** |

Click **Confirm Dispatch**.

**Expect:**

- Harvest state **Dispatched (In Transit)**.
- Pen stock drops by 900.
- `Farm-to-Abattoir Transit` location gains 900 (auto-created).
- `Abattoir Live Birds` is still **0** — the birds are not yet at the abattoir.
- `Avg Body Weight (g)` = 2,000.
- A daily log row is created with `Harvested Qty = 900`.
- If the pen is now empty, the flock moves to **Closed**.

**Validate:**

```sql
SELECT sl.complete_name, sq.quantity
FROM stock_quant sq JOIN stock_location sl ON sl.id = sq.location_id
WHERE sl.complete_name IN ('TBF/Pen 01','Farm-to-Abattoir Transit','TAB/Live Birds')
ORDER BY sl.complete_name;

SELECT h.name, h.state, h.birds_received, h.transit_location_id, h.move_id, h.abattoir_id
FROM taghini_harvest h ORDER BY h.id DESC LIMIT 1;

SELECT id, farm_tx_type, pen_id, chicken_batch_id, location_dest_id, product_uom_qty
FROM stock_move WHERE farm_tx_type = 'harvest_dispatch' ORDER BY id DESC LIMIT 1;
```

| Check | Pass condition |
|---|---|
| Pen | reduced by 900 |
| Transit | **900** |
| Abattoir intake | **0** |
| Harvest `move_id` / `transit_location_id` | not null |
| Move `farm_tx_type` | `harvest_dispatch` |

**Negative tests:**

| Action | Expected error |
|---|---|
| Dispatch more than `Available Live Birds` | *"Cannot dispatch N birds: only M live birds are available in this pen"* |
| Harvest with no abattoir configured | *"Destination Abattoir Location is missing"* |
| Harvest an immature flock | *"This flock has not reached maturity yet"* |
| Harvest a draft/inactive flock | *"You can only create a harvest from an active flock"* |

**⚠ Gap:** there is **no approval step** for harvesting or dispatch. Any Farm User with create rights can dispatch. `taghini.harvest` has no approval fields at all.

---

## B10 — Abattoir reception and transit-variance approval

**Purpose:** Confirm physically received birds, capture the discrepancy, and block processing until a manager approves it.

**Navigation:** `Abattoir > Daily Production > New`

| Field | Value |
|---|---|
| `Production Date` | today |
| `Source Harvest` | the B9 harvest (domain: only `dispatched` harvests appear) |

Click **Start Reception**.

Enter in the *Reception Data* group:

| Field | Value |
|---|---|
| `Number of Birds (Arrived)` | **895** |
| `Total Weight (kg)` | 1,790 |
| `Condition of Birds` | Active |
| `Mortality (Dead on Arrival)` | **5** |
| `No. of Defected Chicken` | **0** |

**Expect:**

- `Transit Variance (Dispatched − Arrived)` = **5**, highlighted red.
- *Approve Transit Variance* becomes visible.

Click **Confirm Verification**.

**Expect:**

- State → **Slaughtering**.
- 895 birds moved Transit → `TAB/Live Birds`; Transit retains **5** (the discrepancy is held in transit, not yet written off).
- 5 DOA birds scrapped from `TAB/Live Birds` to *Abattoir DOA Mortality*.
- Harvest state → **Received**.
- `variance_approved` is still **false**.

Now click **Approve Transit Variance** (enter `Variance Reason` = `Crate count short at gate` first). **Expect:** the remaining 5 move Transit → *Farm-to-Abattoir Transit Loss*, Transit reaches **0**, and `Variance Approved By` is stamped.

**Validate:**

```sql
SELECT sl.complete_name, sq.quantity
FROM stock_quant sq JOIN stock_location sl ON sl.id = sq.location_id
WHERE sl.complete_name IN ('Farm-to-Abattoir Transit','TAB/Live Birds','Abattoir DOA Mortality')
ORDER BY sl.complete_name;

SELECT name, input_birds, birds_arrived, transit_variance, variance_approved,
       variance_reason, variance_approved_by, reception_move_id, doa_scrap_id
FROM taghini_abattoir_batch ORDER BY id DESC LIMIT 1;
```

| Check | Pass condition |
|---|---|
| Transit | **0** after variance approval |
| `TAB/Live Birds` | 895 − 5 = **890** |
| `transit_variance` | 5 |
| `variance_approved` | `t`, with approver and reason |

**Variance gating test:** run this on a fresh batch, and click **Finish Slaughtering** *before* approving. **Expect** the blocking error:

> *"Transit Variance of 5 bird(s) … must be investigated and approved by a Manager before finishing slaughtering."*

This is the strongest control in the module — verify it explicitly.

**⚠ Gap:** `No. of Defected Chicken` is validated for negatives and for `mortality + defected ≤ arrived`, but **defected birds are never removed from stock**. Slaughter quantity is `arrived − mortality`, so defected birds are processed as normal live birds. Record this.

---

## B11 — Slaughter, production output and posting

**Purpose:** Consume live birds into WIP, then produce finished goods from **actual** output.

**Navigation:** on the abattoir batch → **Finish Slaughtering**

**Expect:**

- State → **Production**.
- `TAB/Live Birds` drops by 890; `TAB/WIP` gains 890.

Then on the **Production Output** tabs, add lines. The `Product / Series` field is a **product template**, and the tab is chosen by that template's `abattoir_type`:

| Tab | Product | Pieces | Weight (kg) |
|---|---|---|---|
| Chicken Series | Test Whole Dressed Chicken | 500 | 700 |
| Chicken Cuts | Test Chicken Cuts | 300 | 250 |
| Residuals | Test Offal / By-Products | 50 | 30 |

**Expect:** `Total Output Weight` = 980, `Yield %` = 980 ÷ 1,800 × 100 ≈ **54.4%**, `Process Loss %` ≈ 45.6%.

Because 45.6% > the 35% threshold, posting must be blocked.

Click **Post to Stock**.

**Expect (first attempt):** blocking error

> *"Processing Loss (45.6%) exceeds the configured threshold (35.0%). A Manager must click 'Approve Processing Loss' before posting to stock."*

Click **Approve Processing Loss**, then **Post to Stock** again.

**Expect:**

- State → **Done**.
- `TAB/WIP` → 0.
- `TAB/Finished Goods` gains 500 / 250 pieces, `TAB/By-Products` gains 50.
- A bagging record is auto-created and linked.
- The chatter posts a fetch/alert if produced bird count ≠ `input − mortality`.

**Validate:**

```sql
SELECT sl.complete_name, pt.name->>'en_US' AS product, sq.quantity
FROM stock_quant sq
JOIN stock_location sl ON sl.id = sq.location_id
JOIN product_product pp ON pp.id = sq.product_id
JOIN product_template pt ON pt.id = pp.product_tmpl_id
WHERE sl.complete_name IN ('TAB/WIP','TAB/Finished Goods','TAB/By-Products')
ORDER BY sl.complete_name, product;

SELECT id, farm_tx_type, product_id, product_uom_qty, location_id, location_dest_id
FROM stock_move
WHERE farm_tx_type IN ('slaughter_wip','finished_output','byproduct_output')
ORDER BY id DESC LIMIT 12;
```

| Check | Pass condition |
|---|---|
| WIP | **0** |
| Finished goods | 500 + 250 |
| By-products | 50 |
| Moves | one `slaughter_wip`, several `finished_output`, one `byproduct_output` |
| Each move | carries farm / pen / batch references |

**Double-posting test (regression for a live defect):** try **Post to Stock** a second time. **Expect:** *"This Production Batch has already been posted to stock."* If two `slaughter_wip` moves exist for one batch, the idempotency guard has failed — this exact defect exists in production (`PROD/2026/0002` consumed 700 birds twice).

---

## B12 — Bagging and freezer transfer

**Purpose:** Finished goods move from production storage into the cold chain.

**Navigation:** `Abattoir > Bagging & Freezer` → open the auto-created record (or *Create Bagging* from the production batch)

**Expect:** Lines are pre-filled from the production output; `Destination (Cold Room / Freezer)` = `TAB/Freezer 01`.

1. Click **Auto-Fill Expected Bags**.
2. Adjust `Actual Bags (Sacks)` so the average bag weight is inside 14–16 kg.
3. Click **Confirm Bagging**.
4. Click **Move to Freezer / Cold Room**.

**Expect:**

- `Total Expected Bags`, `Total Bags`, `Bag Difference` computed.
- `Grading Compliance` shows **100% Compliant** (or flags **Penalty Risk** when out of spec).
- *Move to Freezer* is blocked until the production batch is `Done`.
- After the move: state **Moved to Freezer/Cold Room**, stock moves from `TAB/Finished Goods` to `TAB/Freezer 01`, tagged `cold_room_transfer`.

**Validate:**

```sql
SELECT name, state, total_bags, total_weight_kg, destination_location_id, has_penalty_risk
FROM taghini_abattoir_bagging ORDER BY id DESC LIMIT 1;

SELECT sl.complete_name, sq.quantity
FROM stock_quant sq JOIN stock_location sl ON sl.id = sq.location_id
WHERE sl.complete_name IN ('TAB/Finished Goods','TAB/Freezer 01');

SELECT id, farm_tx_type, product_id, product_uom_qty
FROM stock_move WHERE farm_tx_type = 'cold_room_transfer' ORDER BY id DESC;
```

**Negative tests:**

| Action | Expected |
|---|---|
| Move to freezer before production posting | *"Please 'Post to Stock' on the Production Batch before moving bagged goods"* |
| Confirm bagging with zero bags | *"Please specify the 'Actual Bags'"* |
| Second bagging for the same batch | *"Production Batch already has a Bagging record"* |

**⚠ Gap:** finished-goods **sales** are not tagged with a lifecycle type, so a delivery from the freezer never appears in the Bird Lifecycle Report.

---

# Part 3 — Breeder lifecycle validation

The breeder track mirrors the broiler track but has female/male splits and an egg stream. Configuration is the same as Part 1 except: farm type **Breeder**, and set the batch's `Hatching Egg Product` and `Commercial / Table Egg Product`.

## R1 — Breeder batch from an internal transfer

**Navigation:** `Inventory > Operations > Internal Transfers > New`

Move `Test Arbor Acres Female DOC` **1,000** and `Test Arbor Acres Male DOC` **120** into the breeder farm warehouse.

**Expect:**

- `Batches > Breeder Batches` contains a batch in **Draft**.
- `Ordered Female DOCs` = 1,000; `Ordered Male DOCs` = 120.
- Source type reflects the transfer; `Source Reference` = picking name.

**Validate:**

```sql
SELECT name, state, female_order_qty, male_order_qty, stocked_total_qty, picking_id, bird_variant_id
FROM taghini_breeder_batch ORDER BY id DESC LIMIT 1;
```

**⚠ Gap:** on the live database, batch `BRD/2026/0001` is stocked at **113** birds while its pen series allocates **1,120** — pre-existing over-allocation. The current constraint prevents recurrence, but existing data must be corrected.

## R2 — Intake adjustments and Mark Received

**Navigation:** open the breeder batch

| Field | Value |
|---|---|
| `Gift Female Qty` | 10 |
| `Gift Male Qty` | 2 |
| `In-Transit Female Mortality` | 5 |
| `On-Premise Female Mortality` | 0 |

**Expect:** `Final Stocked Female Qty` = 1,000 + 10 − 5 = **1,005**; `Final Day-One Qty` updates automatically.

Click **Mark Received**.

**Expect:** state **Received**. Clicking with 0 stocked birds must raise *"Cannot mark batch as Received with 0 stocked birds"*.

## R3 — Allocate pen series

**Navigation:** on the batch → *Allocate to Pens* (wizard) or *Allocate Pen Series* (single form)

Wizard lines:

| Pen | Females | Males | Total |
|---|---|---|---|
| `Pen 01` | 1,005 | 122 | 1,127 |

Click **Create Draft Allocations**.

**Expect:** a **Draft** breeder flock. Batch state auto-advances to **Sorted** when 100% allocated.

**Negative tests:**

| Action | Expected |
|---|---|
| Allocate 1,200 females when only 1,005 remain | *"Total planned females exceed unallocated females"* |
| Allocate into a pen occupied by an active flock | *"Pen is already occupied by an active flock"* |
| Exceed pen capacity | *"Allocation Exceeds Pen Accommodation Capacity"* |

## R4 — Activate the breeder flock

**Navigation:** `Flocks > Breeder Flocks` → open → **Activate Flock**

**Expect:**

- Birds move Farm Receiving → pen location (tagged `pen_allocation`, with `breeder_batch_id`).
- State **Active**; batch auto-advances (`_check_auto_sorted`).
- Batch `Current Live Females/Males` reflect the pen.

**Validate:**

```sql
SELECT f.name, f.initial_females, f.initial_males, f.state, f.placement_move_id
FROM taghini_breeder_flock f ORDER BY id DESC LIMIT 1;

SELECT id, farm_tx_type, breeder_batch_id, pen_id, product_uom_qty
FROM stock_move WHERE farm_tx_type = 'pen_allocation' AND breeder_batch_id IS NOT NULL
ORDER BY id DESC LIMIT 2;
```

## R5 — Daily pen operations (mortality and eggs)

**Navigation:** `Flocks > Breeder Flocks` → **Log Daily Operations**

The form has 7 tabs. The **Egg Collection & Grading** tab is hidden during brooding/rearing and appears when the flock reaches laying phase (week 24) or when `Laying Phase Active` is toggled on the breeder flock.

| Tab | Test entry |
|---|---|
| Bird Population & Mortality | 5 female deaths, 2 culls |
| Feed & Nutrition | 12 bags |
| Water & Environment | 1,500 L, temp 27 |
| Body Weight & Uniformity | sample 1,800 g |
| Egg Collection & Grading | 800 hatching eggs, 40 table, 10 cracked (only when laying) |

Post the log.

**Expect:**

- Female mortality scrap against *Farm Mortality*; culls against *Farm Culling*.
- Egg collection creates an `egg_collection` move from Production → **Egg Room** (hatching and commercial products separately).
- `Danger Flags` populate on threshold breaches (female mortality > 0.03%, feed variance > ±3%, water:feed < 1.5 or > 2.5).
- If a danger flag fires and the batch has a vet, the vet receives a chatter message.

Click **Post Daily Log** to post the operations.

**Validate:**

```sql
SELECT name, state, female_mortality, male_mortality, total_eggs_collected, hatching_eggs, danger_flags
FROM taghini_breeder_pen_log ORDER BY id DESC LIMIT 1;

SELECT id, farm_tx_type, pen_id, breeder_batch_id, product_id, product_uom_qty, location_dest_id
FROM stock_move WHERE farm_tx_type = 'egg_collection' ORDER BY id DESC;
```

| Check | Pass condition |
|---|---|
| Egg moves | one per egg product, tagged `egg_collection`, with pen and batch |
| Egg room quant | equals eggs collected |

**⚠ Gap:** egg moves are only created if the batch has `Hatching Egg Product` / `Commercial Egg Product` set **and** the pen log's egg quantities are non-zero. With no egg product, eggs are counted but never stocked.

## R6 — Egg room reconciliation and dispatch to hatchery

**Navigation:** `Egg Room & Hatchery > Egg Room Operations > New`

| Field | Value |
|---|---|
| `Breeder Batch` | the breeder batch |
| `Date` | today (this is also the key that links the day's pen logs) |
| `Eggs Rejected / Broken in Egg Room` | 10 |
| `Eggs Dispatched to Hatchery` | 700 |
| `Dispatch Note No.` | `DN-TEST-001` |
| `Count Confirmed by Hatchery` | 695 (optional — captures transit breakage) |

`Opening Stock (eggs)`, `Hatching Eggs Received from Pens` and `Closing Stock (eggs)` are **computed and read-only** — do not type them.

**Expect:**

- `Opening Stock` carries forward the previous entry's closing balance.
- `Hatching Eggs Received from Pens` equals the day's egg collection from R5.
- `Closing Stock` = Opening + Received − Rejected − Dispatched.
- Danger flag if days since last dispatch > 7; data error if dispatch > 0 without a dispatch note.
- Click **Confirm Dispatch**: rejected eggs scrapped from Egg Room, 700 moved Egg Room → **Hatchery**, tagged `egg_dispatch`.

**Validate:**

```sql
SELECT name, state, opening_stock, received_from_pens, rejected_in_room,
       dispatched_to_hatchery, closing_stock, dispatch_move_id, reject_scrap_id
FROM taghini_breeder_egg_room ORDER BY id DESC LIMIT 1;
```

## R7 — Hatchery candling and hatch results

**Navigation:** `Egg Room & Hatchery > Hatchery Dispatch & Incubation > New`

Enter `Eggs Set`, `Setting Date`, then Day-18 candling (`Infertile Clears`, `Early Dead`) and Day-21 take-off (`Chicks Hatched`, `Cull Chicks`).

Input fields: `Eggs Set in Incubator`, `Infertile (Clears)`, `Early Dead (0–7 d)`, `Mid Dead (8–14 d)`, `Late Dead (15–21 d)`, `Pipped Dead`, `Contaminated / Exploders`, `Chicks Hatched (Total)`, `Saleable Chicks (Grade-A DOCs)`, `Cull Chicks`.

**Expect these computed automatically:**

| Metric | Formula |
|---|---|
| `Fertility %` | (Eggs Set − Infertile Clears) ÷ Eggs Set |
| `Hatch % (of set)` | Saleable Chicks ÷ Eggs Set |
| `Hatch of Fertile %` | Saleable Chicks ÷ Fertile Eggs |
| `Early Dead %`, `Contaminated %`, `Cull Chicks %` | component ÷ Eggs Set |
| `Hatch Dev. vs AA (pts)` | variance vs the flock-age benchmark curve |

**Validate:**

```sql
SELECT name, eggs_set, infertile_clears, chicks_hatched, saleable_chicks, cull_chicks,
       fertility_pct, hatch_pct_of_set, hatch_pct_of_fertile, hatch_dev_pts
FROM taghini_breeder_hatchery_dispatch ORDER BY id DESC LIMIT 1;
```

## R8 — End-of-cycle spent-hen harvest

**Pre-requisite:** the breeder flock must be in the **laying** phase with live birds remaining.

**Navigation:** `Flocks > Breeder Flocks` → **Create Harvest** → `Flock Type = Breeder Pen Series (Spent Hens)` → **Confirm Dispatch**

**Expect:** identical to B9 but with `breeder_batch_id` on every move and `current_females`/`current_males` reduced. When the last bird leaves, the pen series closes and the mother batch can be **Marked Harvested**, then **Closed**.

**Negative tests:**

| Action | Expected |
|---|---|
| Close a breeder pen series with live birds | *"Cannot close … while N live bird(s) remain unharvested"* |
| Mark batch harvested with an open pen | *"All non-cancelled Pen Series must be harvested/closed"* |
| Cancel a batch that has logs or harvests | *"…daily logs or harvests already exist"* |

---

# Part 4 — Report validation

Open each report and assert the listed result. **P** = pass, **F** = fail (raise it), **⚠** = known gap.

| ID | Report | Navigation | What to assert | Status |
|---|---|---|---|---|
| **P1** | Bird Lifecycle Report | `Reporting > Bird Lifecycle Report` | After B4–B12 there must be rows for `pen_allocation`, `mortality`, `harvest_dispatch`, `abattoir_receipt`, `slaughter_wip`, `finished_output`. Pivot by batch × stage × quantity. Every row must show farm, pen and batch. | Must pass |
| **P2** | Live Bird Stock (Broilers) | `Reporting > Live Bird Stock (Broilers)` | Active flocks only; `Live` equals placed − mortality − culled − harvested − direct sales. Must **match** the pen quant in B5/B8. | Must match inventory |
| **P3** | Live Bird Stock (Breeders) | `Reporting > Live Bird Stock (Breeders)` | Same, split by females/males. | Must pass |
| **P4** | Daily Mortality Report | `Reporting > Daily Logs > Operations (Mortality)` | Grouped by pen and batch; `Total Dead` sum; `Cumm. Mort %` with a red decoration above 5%. Filter by date range. | Partial — no week dimension, no print |
| **P5** | Harvest Report | `Abattoir > Abattoir Harvest` | Sums on birds and kg; FCR badge; state. Not under Reporting, no by-farm aggregation. | Partial |
| **P6** | Farm-to-Abattoir Reconciliation | `Reporting > Farm-to-Abattoir Reconciliation` | Per batch: `Birds Dispatched` vs `Number of Birds (Arrived)` and `Transit Variance`, with approval status. | Partial — no aggregate across harvests |
| **P7** | Abattoir Production Report | `Abattoir > Daily Production` → print `Daily Production & Yield Report (TF/ABT/001)` | Yield %, output by category, staff, QC scores. Print the PDF and check totals against B11. | Must pass |
| **P8** | Direct Farm Sales Report | `Reporting > Direct Farm Live Sales` | Only `is_farm_live_sale` orders; quantities match B8. | Must pass |
| **P9** | Egg Room & Hatchery Stock | `Reporting > Egg Room & Hatchery Stock` | Daily reconciliation rows and dispatch notes from R6. | Must pass |
| **P10** | Bird Procurement Report | — | **Does not exist.** Closest is `Batches > Broiler Batches`. No PO reference exists in the data model. | ⚠ Missing |
| **P11** | Batch Register | `Batches > Broiler Batches` / `Breeder Batches` | Lists batches with supplier, quantity and dates. `Source Receipt` column is only populated for auto-created batches. | Partial |
| **P12** | Pen Allocation Report | — | **Does not exist.** Verify allocation from the batch's `Allocated Flocks / Pens` tab instead. | ⚠ Missing |
| **P13** | Finished Goods Stock Report | — | **Does not exist.** Use `Inventory > Reporting > Stock` on `TAB/Freezer 01`. | ⚠ Missing |

### Why P1 can be empty even when everything else works

`taghini.bird.lifecycle.report` is a SQL view over:

```sql
SELECT … FROM stock_move WHERE state = 'done' AND farm_tx_type IS NOT NULL
```

If the lifecycle report is empty, check whether any move carries a lifecycle type:

```sql
SELECT farm_tx_type, count(*) FROM stock_move
WHERE farm_tx_type IS NOT NULL GROUP BY 1 ORDER BY 2 DESC;
```

> **Live-database fact:** this query returns **0 rows** in `Taghini_live`, and 0 of 40 moves carry any farm, pen, batch or receipt reference. The lifecycle report is therefore empty in production, and no flock has ever been placed through `Activate Flock` (`placement_move_id` is NULL on all 20 flocks).

---

# Part 5 — Approval and control validation

| ID | Control | How to test | Expected | Status |
|---|---|---|---|---|
| **A1** | Mortality above threshold | B6 | `pending_approval`, no stock moved, manager `Approve & Post` required | Works |
| **A2** | Farm→abattoir transit variance | B10, click *Finish Slaughtering* before approving | Hard block until reason + approver recorded | Works |
| **A3** | Processing loss above threshold | B11, post before approving | Hard block until *Approve Processing Loss* | Works |
| **A4** | Harvest and dispatch approval | B9 — look for any approval field or gate | **None exists.** Any Farm User can dispatch. | ⚠ Missing |
| **A5** | Inventory adjustment approval | Try to post an adjustment with a reason | **No adjustment transaction type and no approval.** Only raw Inventory Adjustments, which carry no traceability. | ⚠ Missing |
| **A6** | Culling approval | B7 | Culling is **not** gated by the mortality threshold — it posts immediately | ⚠ Gap |
| **A7** | Unrecorded-bird alert | Close a flock with `Placed ≠ mortality + culled + harvested + sold` | Chatter alert to the farm MD | Works |
| **A8** | Abattoir bird-count discrepancy alert | Post production where produced ≠ arrived − mortality | Chatter alert to MD | Works |
| **A9** | Farm-based access restriction | Log in as the Farm User | Only assigned farms' flocks, logs, harvests and pens are visible | Works |

---

# Part 6 — Reconciliation validation

These are the control equations from the specification. Validate them after the full broiler run.

## 6.1 Pen control equation

```
Closing = Opening + Transfers In − Mortality − Culling − Direct Sales − Harvested − Transfers Out
```

```sql
SELECT f.flock_code,
       f.quantity_placed                                            AS opening,
       COALESCE(SUM(l.mortality), 0)                                AS mortality,
       COALESCE(SUM(l.culling_qty), 0)                              AS culling,
       COALESCE(SUM(l.harvested_qty), 0)                            AS harvested,
       f.direct_sales_qty                                           AS direct_sales,
       f.quantity_placed - COALESCE(SUM(l.mortality),0)
                         - COALESCE(SUM(l.culling_qty),0)
                         - COALESCE(SUM(l.harvested_qty),0)
                         - COALESCE(f.direct_sales_qty,0)         AS closing_expected,
       (SELECT COALESCE(SUM(q.quantity),0) FROM stock_quant q
        WHERE q.location_id = p.location_id AND q.product_id = f.product_id) AS closing_physical,
       (SELECT COALESCE(SUM(q.quantity),0) FROM stock_quant q
        WHERE q.location_id = p.location_id AND q.product_id = f.product_id)
         - (f.quantity_placed - COALESCE(SUM(l.mortality),0)
            - COALESCE(SUM(l.culling_qty),0)
            - COALESCE(SUM(l.harvested_qty),0)
            - COALESCE(f.direct_sales_qty,0))                      AS variance
FROM taghini_flock f
JOIN taghini_pen p ON p.id = f.pen_model_id
LEFT JOIN taghini_daily_log l ON l.flock_id = f.id
WHERE f.state = 'active'
GROUP BY f.id, p.location_id
ORDER BY f.id;
```

**Pass condition:** `variance = 0` for every flock. Any non-zero value is a traceability failure and must be investigated before go-live.

> **Live-database fact:** every active flock has `closing_physical = 0` against a computed closing of thousands (e.g. `FLK/0020` expects 9,836 and holds 0). Total divergence across 17 active flocks: **~79,373 birds**. The module's design is correct; the live data was never onboarded onto it.

## 6.2 Abattoir live-bird equation

```
Opening + Receipts − Processed − Other Issues = Closing
```

```sql
SELECT ab.name,
       ab.birds_arrived                                     AS receipts,
       ab.mortality_arrived                                 AS doa,
       COALESCE(ab.birds_arrived - ab.mortality_arrived, 0) AS processed_expected,
       (SELECT COALESCE(SUM(q.quantity),0)
          FROM stock_quant q
          JOIN product_product pp  ON pp.id = q.product_id
          JOIN product_template pt ON pt.id = pp.product_tmpl_id
         WHERE q.location_id = a.abattoir_location_id
           AND pt.bird_variant = TRUE)                       AS closing_live
FROM taghini_abattoir_batch ab
JOIN taghini_abattoir a ON a.id = ab.abattoir_id
WHERE ab.state <> 'draft'
ORDER BY ab.id DESC;
```

**Pass condition:** `closing_live = 0` once the batch is `Done`.

## 6.3 Batch allocation equation

```
Purchased = Allocated + Remaining
```

```sql
SELECT name, total_quantity, allocated_quantity, remaining_quantity,
       total_quantity - (allocated_quantity + remaining_quantity) AS must_be_zero,
       allocation_status
FROM taghini_chicken_batch ORDER BY id;
```

**Pass condition:** `must_be_zero = 0` and `allocation_status` never `over`.

## 6.4 Never-in-two-places test

After every step, the total across the whole chain must equal the quantity received:

```sql
SELECT sl.complete_name, sq.quantity
FROM stock_quant sq JOIN stock_location sl ON sl.id = sq.location_id
WHERE sl.complete_name LIKE 'TBF/%' OR sl.complete_name LIKE 'TAB/%'
   OR sl.complete_name IN ('Farm-to-Abattoir Transit')
ORDER BY sl.complete_name;
```

Sum the bird-product quantities only. They must equal **received − mortality − culling − sales − processed**. If the total is higher than the birds received, a movement has been duplicated.

---

## Workspace mapping

The three functional workspaces in `chicken_farm_addons` each own a different slice of this lifecycle. They are **not** independent inventory engines — all three write to the same `stock_quant`.

| Workspace | Owns | Does not own |
|---|---|---|
| **`chicken_farm_addons/chicken_farm_module`** | Farm and abattoir configuration (`taghini.farm`, `taghini.pen`, `taghini.abattoir`), procurement intake, batches, pen allocation, mortality/culling, harvest dispatch, abattoir reception and variance, processing output, bagging and cold-chain, breeder and egg/hatchery operations, live-bird and finished-goods stock, lifecycle reporting | Purchase orders, invoicing, accounting valuation |
| **`chicken_farm_addons` (Odoo `stock`)** | Quantities, locations, lots, the authoritative `stock_quant`, all `stock_move` records that the farm module creates | Business rules such as allocation guards, mortality thresholds, harvest maturity |
| **`chicken_farm_addons` (Odoo `sale`)** | Direct live-bird sales orders and deliveries; finished-goods sales | Farm-to-abattoir transfers and processing |

Rule of thumb when testing: **the farm module decides *what* should move; Odoo stock decides *how much* is there.** If they disagree, the bug is in the module (untagged or duplicate moves) or in unposted documents — never in `stock_quant` itself, which is the source of truth.

---

# Part 7 — Known defects

Defects confirmed by code review and by querying `Taghini_live`. Testers should log these as **already known**, not as new findings.

## 7.1 Code-level gaps (missing functionality)

| # | Defect | Impact | Where |
|---|---|---|---|
| 1 | No approval on harvest / dispatch | Any Farm User can dispatch birds to the abattoir with no manager sign-off | `models/harvest.py` — no approval fields |
| 2 | No inventory-adjustment transaction type or approval | Adjustments can only be made via raw Odoo adjustments, which carry no farm/pen/batch reference | `stock.move.farm_tx_type` selection |
| 3 | Processing waste is never posted | `_get_or_create_waste_location()` is defined but never called; loss is a computed kg figure only | `models/abattoir_site.py:149` |
| 4 | Defected birds at reception are never removed | They are flagged but processed as normal live birds (`arrived − mortality`) | `models/abattoir.py:action_confirm_verification` |
| 5 | Collision between mortality and culling approval | The threshold gates `mortality` only | `models/daily_log.py:action_post_log` |
| 6 | Finished-goods sales are not tagged | A freezer delivery never appears in the lifecycle report | `models/sale_order.py` |
| 7 | Broiler batch has no close action | The batch stays `received`/`in_progress` forever; `state = 'closed'` is unreachable | `models/batch.py` — only two `action_*` methods |
| 8 | Flock auto-closes at zero without a reconciliation check | `unrecorded_birds` is computed but never gates closure | `models/harvest.py:368` |
| 9 | One pen cannot hold multiple batches | Hard blocked, while the specification allows it with separate batch balances | `models/flock.py:_check_pen_availability` |
| 10 | No purchase-order reference | `depends` omits `purchase`; only a receipt reference exists | `__manifest__.py` |
| 11 | No receipt quality-check step | Only a free-text `qa_officer_id` | `models/batch.py` |
| 12 | Maturity `0` does not disable the age check | Falls back to 42 days | `models/flock.py:_compute_is_mature` |
| 13 | Five reports missing | Procurement, Pen Allocation, Harvest, Finished Goods Stock, and a true reconciliation report | `views/lifecycle_report_views.xml` |
| 14 | Two parallel model families | Broiler and breeder duplicate allocation, mortality, harvest and roll-up logic | `models/flock.py` vs `models/breeder_flock.py` |
| 15 | Label typo | The flock header button reads **"Close Sseries"** | `views/flock_views.xml` |

## 7.2 Live-data defects

| # | Defect | Evidence |
|---|---|---|
| 16 | **No traceable inventory movement at all** | 0 of 40 `stock_move` rows carry `farm_tx_type`, `farm_id`, `pen_id`, batch or `source_picking_id` |
| 17 | **Bird Lifecycle Report empty** | SQL view returns 0 rows |
| 18 | **No flock placed through the module** | `placement_move_id` NULL on all 20 flocks |
| 19 | **Pen inventory does not reconcile** | 17 active flocks report ~79,373 live birds; 0 in pen stock for their product |
| 20 | **Orphan inventory** | `IIF/Pen 8` holds 20,389 birds with no flock; `OGCBF/Stock/pen 1` 32,000; `ORCB/Stock` 40,516 |
| 21 | **Product mismatch** | Flocks run on product `674 STARTER` (`abattoir_type = Series`); harvests on `673 oss 308 Standard` (`bird_variant = False`) |
| 22 | **Duplicate abattoir posting** | `PROD/2026/0002`: 700 birds consumed twice (moves 38 and 44), output duplicated (39–41 / 45–47) |
| 23 | **99% of mortality unposted** | 532 draft logs carrying 3,646 deaths; only 6 logs posted; 2 scraps totalling 24 birds |
| 24 | **Harvests bypass pen and intake** | All done harvests move from farm main stock (loc 48) to `ARCPT/Stock` (loc 114), never from a pen, never into `TAB/Live Birds` |
| 25 | **Breeder over-allocation** | `BRD/2026/0001` stocked 113, pen series allocated 1,120 |
| 26 | **Capacity guard inert** | All 42 pens have `capacity = 0` |
| 27 | **No configured receiving/transit/egg/hatchery locations** | 0 of 6 farms; 1 abattoir has intake + storage only |
| 28 | **Batches not traceable to receipts** | 23 batches: 0 with `picking_id`, `lot_id`, `product_id`, vet, QA or maturity date |

---

## 7.3 Migration and version defects

| # | Defect | Impact | Where |
|---|---|---|---|
| 29 | **Hardcoded auto-migration version** — `manifest_ver = '19.0.1.6.2'` while the module is `1.6.4` | The hook can never detect a 1.6.3/1.6.4 upgrade and will drift further behind on every release. Upgrades must be run manually with `-u`. | `models/daily_log.py:71` |
| 30 | **DDL and `ir_module_module` writes inside `_register_hook`** — `ALTER TABLE … ADD COLUMN IF NOT EXISTS` plus `UPDATE ir_module_module SET state = 'to upgrade'`, both wrapped in bare `except: pass` | Runs on **every** registry load: takes an `ACCESS EXCLUSIVE` lock on three tables, requires DDL rights at runtime, can flip the module into `to upgrade` unexpectedly, and silently swallows failures. | `models/daily_log.py:19-77` |
| 31 | **Migrations recompute stored fields with a different formula than the model** — `current_birds = initial_birds − dead − harvested` (omits culling and direct sales) and `unrecorded_birds = 0` | After every upgrade the flock counters disagree with the runtime compute, and the discrepancy signal (`unrecorded_birds`) is erased. | `migrations/1.6.0/post-migrate.py`, `1.6.2/post-migrate.py` |
| 32 | **Migrations fabricate breeder flocks** — `INSERT INTO taghini_breeder_flock … VALUES (…, 1000, 120, 'active', …)` for any legacy batch without a flock | Creates 1,120 birds of allocation regardless of the real stocked quantity. This is the direct origin of the live over-allocation: `BFLK/MIG/0001` on `BRD/2026/0001` (113 stocked, 1,120 allocated). | `migrations/1.6.0/post-migrate.py` |
| 33 | **Orphan legacy table survives** — `taghini_breeder_daily_log` was renamed to `legacy_…_backup`, then re-created, so **both** exist now | Data in the live-named table is invisible to users (the model no longer exists) and is neither migrated nor archived. | `Taghini_live` |
| 34 | **Migrations cannot rebuild lifecycle history** — 1.6.4 backfills `farm_id` but never `farm_tx_type`, `pen_id`, `source_picking_id`, and never creates receiving/transit/egg/hatchery locations | All pre-upgrade movements stay untraceable; the Bird Lifecycle Report remains empty for history. This is a design limit, not a bug, but it must be communicated before go-live. | `migrations/1.6.4/post-migrate.py` |
| 35 | **Stale script documentation** — the utility docstring states "current module version (v1.6.2)" | Misleads operators about which migrations the script applies. | `scripts/migrate_taghini_database.py:7` |
| 36 | **Broad destructive clean-up** — `DELETE FROM ir_ui_view WHERE … arch_db::text LIKE '%taghini.breeder.daily.log%'` | Deletes any view whose *content* mentions the removed model, including unrelated inherited views. Run on a backup first. | `migrations/1.6.0/pre-migrate.py` |

**Evidence that both migrations actually ran on the live database:** `taghini_farm` contains `Main Farm Site` (created by 1.6.0 pre-migrate) alongside `FRM/2026/003`–`FRM/2026/007` (created by 1.6.4 post-migrate); `legacy_taghini_breeder_daily_log_backup` exists with 1 row (1.6.0 rename); `BFLK/MIG/0001` exists with 1,000 females and 120 males (1.6.0 fabrication).

---

# Part 8 — Sign-off checklist

Copy this table into your test report. One row per test case.

| ID | Test | Expected | Result | Observed | Tester | Date |
|---|---|---|---|---|---|---|
| L1 | Users and groups | Farm Manager + Farm User exist | | | | |
| L2 | Products with `bird_variant` | 1 broiler + 2 breeder DOC flagged | | | | |
| L3 | Warehouses and locations | TBF/TAB locations exist, all internal | | | | |
| L4 | Farm with warehouse + receiving | `receiving_location_id` set | | | | |
| L5 | Abattoir with intake/WIP/storage | three locations set | | | | |
| L6 | Pens with capacity | capacity > 0, distinct locations | | | | |
| L7 | Breed standard | maturity age/weight set | | | | |
| L8 | Grading checklist | default checklist with a series line | | | | |
| — | **Config checkpoint** | 4/4 SQL checks pass | | | | |
| B1 | Procurement receipt | batch `received`, 5,000 in Farm Receiving | | | | |
| B2 | Batch review | unallocated, 5,000 remaining | | | | |
| B3 | Allocate to 2 pens | 2 draft flocks, status `full`, no stock moved | | | | |
| B4 | Activate flocks | receiving 0, pens 3,000/2,000, moves tagged | | | | |
| B5 | Mortality posted | pen −20, scrap created | | | | |
| B6 | High-mortality approval | `pending_approval`, then manager posts | | | | |
| B7 | Culling | separate culling scrap with reason | | | | |
| B8 | Direct live sale | pen −100, move tagged `direct_sale` | | | | |
| B9 | Harvest dispatch | pen −900, transit +900, intake 0 | | | | |
| B10 | Reception + variance | transit 0, intake 890, approved | | | | |
| B11 | Slaughter + production | WIP 0, finished goods posted | | | | |
| B12 | Bagging + freezer | stock in Freezer 01, state `moved` | | | | |
| R1 | Breeder batch | draft, female/male split | | | | |
| R2 | Intake + Mark Received | stocked qty correct | | | | |
| R3 | Allocate pen series | draft flock, batch `sorted` | | | | |
| R4 | Activate breeder flock | pen stock moved | | | | |
| R5 | Daily pen log | mortality scrap + egg moves | | | | |
| R6 | Egg room dispatch | closing stock correct, hatchery move | | | | |
| R7 | Hatchery KPIs | fertility/hatch % computed | | | | |
| R8 | Spent-hen harvest | breeder harvest, pen closes | | | | |
| V1 | Version consistency | DB version = manifest = `19.0.1.6.4`, state `installed` | | | | |
| V2 | Upgrade executed | migration banners present, no traceback | | | | |
| V3 | 1.6.0 legacy log migration | backup table + `BPLOG/MIG/%` rows match | | | | |
| V4 | 1.6.4 farm backfill | no unlinked farm warehouse, `farm_id` populated | | | | |
| V5 | Post-upgrade lifecycle baseline | 0 tagged moves before activity (expected) | | | | |
| V6 | Auto-migration hook | state stays `installed` after restart | | | | |
| P1–P13 | Reports | see Part 4 | | | | |
| A1–A9 | Approvals and controls | see Part 5 | | | | |
| 6.1–6.4 | Reconciliation | all variances 0 | | | | |

**Exit criteria for go-live:** every row from `Config checkpoint` to `B12`, all `V*`, `R*`, `P1–P3`, `P7–P9` and `6.1–6.4` must be **Pass**. Items marked ⚠ in Parts 4–7 are accepted gaps and must be listed as known limitations in the release note.

---

# Appendix A — Data model reference

### Configuration

| Model | Purpose | Key fields |
|---|---|---|
| `taghini.farm` | Farm site | `farm_type`, `warehouse_id`, `receiving_location_id`, `transit_location_id`, `mortality_location_id`, `culling_location_id`, `egg_room_location_id`, `hatchery_location_id`, `mortality_approval_threshold_pct`, `default_abattoir_id`, `manager_id`, `vet_id`, `md_user_id`, `user_ids` |
| `taghini.abattoir` | Abattoir site | `warehouse_id`, `abattoir_location_id`, `wip_location_id`, `storage_location_id`, `byproduct_location_id`, `waste_location_id`, `cold_room_location_id`, `freezer_location_id`, `doa_location_id`, `transit_loss_location_id`, `processing_loss_threshold_pct` |
| `taghini.pen` | Pen / house | `farm_id`, `location_id`, `capacity`, `floor_area_m2`, `stocking_density`, `housing_system` |
| `taghini.farm.standard` | Breed standard | `standard_type`, `maturity_age_days`, `maturity_weight_g`, line-level feed/weight curve |
| `taghini.grading.checklist` | Grading spec | `pieces_per_bag`, `expected_bag_weight_min/max`, `is_default` |

### Broiler track

| Model | Purpose | Key fields |
|---|---|---|
| `taghini.chicken.batch` | Procurement batch | `total_quantity`, `allocated_quantity`, `remaining_quantity`, `allocation_status`, `picking_id`, `receiving_location_id`, `lot_id` |
| `taghini.flock` | Batch in a pen | `batch_id`, `pen_model_id`, `quantity_placed`, `current_birds`, `total_mortality`, `direct_sales_qty`, `placement_move_id`, `is_mature`, `unrecorded_birds` |
| `taghini.daily.log` | Daily operations | `mortality`, `culling_qty`, `culling_reason`, `feed_consumed_bags`, `actual_avg_weight`, `harvested_qty`, `state` |
| `taghini.harvest` | Farm→abattoir dispatch | `flock_id` / `breeder_flock_id`, `birds_received`, `total_live_weight`, `abattoir_id`, `transit_location_id`, `move_id`, `state` |
| `taghini.abattoir.batch` | Reception and production | `harvest_id`, `birds_arrived`, `mortality_arrived`, `defected_birds`, `transit_variance`, `variance_approved`, `line_ids`, `yield_percentage`, `processing_loss_pct`, `loss_approved` |
| `taghini.abattoir.line` | Output line | `product_id` (template), `category_type`, `quantity`, `weight_kg` |
| `taghini.abattoir.bagging` | Bagging and cold chain | `line_ids`, `no_bags`, `expected_bags`, `bag_difference`, `has_penalty_risk`, `destination_location_id`, `state` |

### Breeder track

| Model | Purpose |
|---|---|
| `taghini.breeder.batch` | Mother batch with female/male intake, gifts, transit mortality, egg products |
| `taghini.breeder.flock` | Pen series with `initial_females` / `initial_males`, `laying_started` |
| `taghini.breeder.pen.log` | 7-tab daily ledger including egg collection and inter-pen transfers |
| `taghini.breeder.egg.room` | Daily stock reconciliation and dispatch to hatchery |
| `taghini.breeder.hatchery.dispatch` | Set / candle / hatch results with fertility and hatchability KPIs |

### Transactions

`stock.move` is extended with `farm_id`, `pen_id`, `chicken_batch_id`, `breeder_batch_id`, `source_picking_id` and `farm_tx_type`:

`receipt`, `pen_allocation`, `mortality`, `culling`, `inter_pen`, `direct_sale`, `harvest_dispatch`, `abattoir_receipt`, `slaughter_wip`, `finished_output`, `byproduct_output`, `cold_room_transfer`, `egg_collection`, `egg_dispatch`.

`taghini.bird.lifecycle.report` is a read-only SQL view over `stock_move WHERE state = 'done' AND farm_tx_type IS NOT NULL`.

---

# Appendix B — SQL query library

Run with `psql` or inside the container:

```bash
docker exec <postgres-container> psql -U <user> -d <database> -c "<query>"
```

**Lifecycle coverage (the single most important health check):**

```sql
SELECT farm_tx_type, state, count(*) FROM stock_move
WHERE farm_tx_type IS NOT NULL GROUP BY 1,2 ORDER BY 1;
```

**Traceability coverage of all moves:**

```sql
SELECT count(*) AS total,
       count(*) FILTER (WHERE farm_id IS NOT NULL)            AS has_farm,
       count(*) FILTER (WHERE pen_id IS NOT NULL)             AS has_pen,
       count(*) FILTER (WHERE chicken_batch_id IS NOT NULL)   AS has_batch,
       count(*) FILTER (WHERE source_picking_id IS NOT NULL)  AS has_receipt
FROM stock_move;
```

**Bird stock by location:**

```sql
SELECT sl.complete_name, pt.name->>'en_US' AS product, sq.quantity, sq.lot_id
FROM stock_quant sq
JOIN stock_location sl ON sl.id = sq.location_id
JOIN product_product pp ON pp.id = sq.product_id
JOIN product_template pt ON pt.id = pp.product_tmpl_id
WHERE pt.bird_variant = TRUE AND sq.quantity <> 0
ORDER BY sl.complete_name;
```

**Posted vs draft daily logs:**

```sql
SELECT state, count(*) AS logs, sum(mortality) AS deaths,
       sum(culling_qty) AS culled, sum(harvested_qty) AS harvested
FROM taghini_daily_log GROUP BY state;
```

**Scrap vs recorded deaths:**

```sql
SELECT (SELECT COALESCE(SUM(mortality),0) FROM taghini_daily_log) AS recorded,
       (SELECT COALESCE(SUM(scrap_qty),0) FROM stock_scrap WHERE state='done') AS scrapped;
```

**Duplicate abattoir postings (regression):**

```sql
SELECT origin, product_id, product_uom_qty, count(*) AS occurrences
FROM stock_move
WHERE farm_tx_type = 'slaughter_wip' AND state = 'done'
GROUP BY origin, product_id, product_uom_qty
HAVING count(*) > 1;
```

**Farms missing lifecycle locations:**

```sql
SELECT name, farm_type,
       receiving_location_id IS NULL AS no_receiving,
       transit_location_id   IS NULL AS no_transit,
       mortality_location_id IS NULL AS no_mortality,
       culling_location_id   IS NULL AS no_culling
FROM taghini_farm ORDER BY id;
```

**Pens without capacity (guard disabled):**

```sql
SELECT count(*) AS pens, count(*) FILTER (WHERE capacity > 0) AS guarded
FROM taghini_pen;
```

---

# Appendix C — Excel ledger export test

**Navigation:** open a **Breeder Mother Batch** or **Breeder Pen Series** → **Export 111-Col Ledger (Excel)**.

**Steps:**

1. Ensure at least one posted breeder pen log exists (R5).
2. Click the button.
3. Open the downloaded `.xlsx`.

**Expected:**

| Check | Expected |
|---|---|
| Sheet is generated | `.xlsx` downloads and opens in Excel/LibreOffice |
| Column count | 103 active operational columns in 10 colour-coded sections |
| Freeze panes | cell `E6` (Date, Age Days, Age Weeks, Pen locked) |
| Totals | formula-based `=SUM()` / `=AVERAGE()` on the summary row |
| Conditional formatting | red/amber where Arbor Acres thresholds are breached |

**Negative test:** run the export on a batch with **no** logs. **Expect:** *"No daily operations logs found for Mother Batch …"*.

---

# Appendix D — Troubleshooting

| Error / symptom | Cause | Fix |
|---|---|---|
| Lists are empty for a normal user | Farm record rule: user not in `Assigned Employees / Users` | Add the user to the farm, or use a Farm Manager |
| No batch created after validating a receipt | Product has `bird_variant = False`, or the receipt destination was not the warehouse main stock location | Flag the product; receive into the warehouse, not into a pen |
| *"Insufficient birds in Farm Receiving Location"* | Procurement not validated, or the batch/product/lot does not match the quant | Complete and validate the receipt; clear the flock's lot filter |
| *"This Pen is already occupied by an Active Series"* | One active flock per pen is enforced | Close or harvest the existing flock |
| *"Allocation Exceeds Pen Accommodation Capacity"* | `total > pen.capacity` | Raise capacity or reduce the allocation |
| Over-stocking is never blocked | `pen.capacity = 0` disables the guard | Set a real capacity |
| *"Cannot dispatch N birds: only M live birds are available"* | `flock.current_birds` computed from logs is lower than the dispatch | Post pending logs, or check for a direct sale |
| *"This flock has not reached maturity yet"* | Maturity age/weight not met (remember `0` falls back to 42) | Backdate `Stocking Date`, or set maturity age to 1 and backdate one day |
| *"Destination Abattoir Location is missing"* | Farm has no default abattoir, or the abattoir has no intake location | Set `Default Abattoir` and `Live Bird Intake Location` |
| *"Transit Variance … must be investigated and approved"* | Dispatched ≠ arrived | Enter `Variance Reason`, click *Approve Transit Variance* |
| *"Processing Loss … exceeds the configured threshold"* | Weight loss above 35% | Correct the output weights, or click *Approve Processing Loss* |
| *"Please 'Post to Stock' on the Production Batch before moving bagged goods"* | Bagging moved to freezer before posting | Post the production batch first |
| *"Could not find a Virtual Production location"* | Odoo `Production` location missing for the company | Inventory > Configuration > Locations: restore defaults |
| *"You cannot delete a Posted log line"* | Posted documents are immutable | Create an offsetting log with negative values |
| Lifecycle report is empty | No `stock_move` carries `farm_tx_type` | Verify the flows ran through the module buttons, not manual inventory adjustments |
| Egg moves are not created | Batch has no `Hatching Egg Product` / `Commercial Egg Product` | Set them on the breeder batch |
| Bagging flags *Penalty Risk* | Bag weight or pieces-per-bag outside the grading checklist | Adjust `Actual Bags` or output quantities |
| `relation "taghini_batch_allocate_wizard" does not exist` | Module code is newer than the database — the new models were never created | Upgrade: `odoo -u chicken_farm_module --stop-after-init`, then restart (V2) |
| `latest_version` still shows an old version after upgrading | The upgrade did not run, or it rolled back on an exception | Check the container log for the "Post-Migration to vX" banner and any traceback (V2) |
| Module shows `to upgrade` but nothing happens | The flag is set but Odoo only applies it on the next `-u` / restart | Restart the Odoo service, or run the upgrade command explicitly |
| Migration scripts did not run at all | The database was **installed fresh** at the current version, or its stored version is already equal/higher | Confirm with V1; migrations only run on a strictly lower stored version |
| Bird Lifecycle Report empty right after an upgrade | Expected — historical moves carry no `farm_tx_type` and cannot be rebuilt | Run B1–B12; the report populates from new activity (V5) |
| Flock live-bird counts changed unexpectedly after an upgrade | 1.6.0/1.6.2 recompute `current_birds` with a reduced formula and zero `unrecorded_birds` | Re-post or re-save the affected flocks; compare against Part 6.1 |
| Two breeder tables exist (`taghini_breeder_daily_log` and the backup) | 1.6.0 renamed the old table, then it was re-created | Export the orphan rows, confirm they are duplicates, then archive the table (defect 33) |
| `permission denied for schema public` during startup | `_register_hook` runs `ALTER TABLE` on every load and the DB user has no DDL rights | Grant DDL to the Odoo DB user, or remove the DDL from the hook (defect 30) |

---

*End of guide. Version 1.6.4 — companion document to the Farm-to-Abattoir Inventory Lifecycle verification report.*
