# Quality Control \& Scrap Tracking (`quality\_scrap\_management`)

Custom **Odoo 17 Community Edition** module developed for the *5th Year Industrial Engineering \& Maintenance — ERP Lab Mini-Project: Odoo 17 ERP Integration \& Custom Module Development*.

\---

## 1\. Project Objective \& Business Case

Odoo 17 Community Edition provides Manufacturing (`mrp`), Inventory (`stock`), and Sales (`sale\_management`), including native scrap movements (`stock.scrap`), but does not include a full standalone Quality Control application in Community Edition.

This module adds a structured manufacturing quality control and scrap tracking layer on top of Odoo 17 CE so operators and managers can:

* Record quality inspections linked to Manufacturing Orders (`mrp.production`).
* Classify defects by category and quantity (`quality.defect`).
* Automatically compute batch-level quality KPIs (Accepted Qty, Rejected Qty, Defect Rate %, First Pass Yield %, and Estimated Scrap Cost).
* Classify batches as **Accepted**, **Partially Accepted**, or **Rejected** using a configurable rejection threshold.
* Trigger and validate native Odoo inventory scrap orders (`stock.scrap`) directly from validated inspections.
* Monitor weighted product-level KPIs via a PostgreSQL-backed SQL view (`quality.kpi.summary`).

\---

## 2\. Odoo Version \& Dependencies

* **Platform:** Odoo 17.0 Community Edition (tested on Windows on-premise setup)
* **Module Version:** `17.0.3.0.0`
* **License:** `LGPL-3`
* **Dependencies:** `base`, `sale\_management`, `stock`, `mrp`

\---

## 3\. Main Features

|Feature|Implementation|
|-|-|
|**Quality Inspections**|`quality.inspection` model linked to `mrp.production` with auto-generated references (`QC/0001`, via `ir.sequence`).|
|**Defect Breakdown**|`quality.defect` one-to-many line model supporting 6 defect types (*Dimensional*, *Surface*, *Material*, *Assembly*, *Functional Failure*, *Other*) with positive-quantity SQL constraint.|
|**Automatic KPI Calculation**|Computed and stored fields for `accepted\_qty`, `rejected\_qty`, `defect\_rate (%)`, `yield\_rate (%)`, `scrap\_cost`, and `inspection\_result`.|
|**Configurable Rejection Threshold**|Global default (`10.0%`) configured under **Settings → Manufacturing → Quality Control \& Scrap Tracking** (`ir.config\_parameter`), overridable per Draft inspection.|
|**State Transition \& Lock Enforcement**|Inspections start in `draft`; direct backend edits to `state` are blocked outside `action\_validate()` and `action\_reset\_draft()`. Validated (`done`) inspections and their defect lines are locked against editing and deletion.|
|**Inventory Scrap Integration**|One-click **Register \& Validate Scrap** action creates a native `stock.scrap` order linked to the inspection and Manufacturing Order and calls `action\_validate()`. Duplicate scrap orders are prevented.|
|**Role-Based Access Control**|Two security groups: **Quality User** (create/read/write, validate, view KPIs; no delete) and **Quality Manager** (full access, delete, and **Reset to Draft**).|
|**Quality Dashboard \& Defect Analysis**|Read-only SQL view (`quality.kpi.summary`) computing weighted `Σ rejected / Σ inspected` and `Σ accepted / Σ inspected` per product (Tree, Graph, Pivot), plus Defect Breakdown views (Tree, Form, Bar Graph).|

\---

## 4\. BPMN 2.0 Process Models

Both editable `.bpmn` XML files (openable in Camunda Modeler, draw.io, or Bizagi) and SVG previews are included in the `bpmn/` folder:

1. **Main Operational Process** — `bpmn/01\_main\_operational\_process.bpmn`  
Covers Manufacturing Order execution, inspection creation, defect recording, KPI computation, result gateway (*Accepted / Partially Accepted / Rejected*), corrective action documentation, inspection validation, and conditional `stock.scrap` inventory move.

!\[Main Operational Process](bpmn/01\_main\_operational\_process.svg)

2. **Supporting Decision \& Analytics Process** — `bpmn/02\_supporting\_analytics\_process.bpmn`  
Covers message reception of validated inspection records, SQL weighted KPI aggregation (`quality.kpi.summary`), defect breakdown review, decision gateway (*Rate >= Threshold?*), root-cause investigation, corrective action, and threshold updates feeding back to operations.

!\[Supporting Decision \& Analytics Process](bpmn/02\_supporting\_analytics\_process.svg)

\---

## 5\. Project Structure

```text
odoo17-quality-scrap-management/
├── .gitignore
├── README.md
├── bpmn/
│   ├── 01\_main\_operational\_process.bpmn
│   ├── 01\_main\_operational\_process.svg
│   ├── 02\_supporting\_analytics\_process.bpmn
│   └── 02\_supporting\_analytics\_process.svg
└── quality\_scrap\_management/
    ├── \_\_init\_\_.py
    ├── \_\_manifest\_\_.py
    ├── data/
    │   └── ir\_sequence\_data.xml
    ├── models/
    │   ├── \_\_init\_\_.py
    │   ├── quality\_defect.py
    │   ├── quality\_inspection.py
    │   ├── quality\_kpi\_summary.py
    │   └── res\_config\_settings.py
    ├── security/
    │   ├── ir.model.access.csv
    │   └── quality\_security.xml
    └── views/
        ├── quality\_dashboard\_views.xml
        ├── quality\_inspection\_views.xml
        ├── quality\_menus.xml
        └── res\_config\_settings\_views.xml
```

\---

## 6\. Installation Instructions (Windows On-Premise)

1. Copy the `quality\_scrap\_management/` folder into your custom addons directory:

```text
   C:\\odoo-custom-addons\\quality\_scrap\_management\\
   ```

2. Verify that `C:\\odoo-custom-addons\\odoo.conf` includes `C:\\odoo-custom-addons` in `addons\_path`.
3. Start your Odoo 17 server and open `http://localhost:8070` (or your configured port).
4. Activate **Developer Mode** in **Settings**.
5. Navigate to **Apps → Update Apps List**.
6. Clear the default *Apps* filter, search for **Quality Control \& Scrap Tracking**, and click **Activate**.
7. Assign users to **Quality User** or **Quality Manager** under **Settings → Users \& Companies → Users**.

\---

## 7\. How to Test the Module

1. **Create Master Data:** Ensure at least one storable product (with a unit cost set) and a completed Manufacturing Order (`mrp.production`).
2. **Create a Quality Inspection:** Open **Quality Control → Inspections → New**, select the Manufacturing Order, and enter `Inspected Quantity` (e.g., `500`).
3. **Log Defects:** Under **Defect Breakdown**, add defect lines (e.g., `Dimensional Defect: 12`, `Surface Defect: 8`, `Material Defect: 5`). Verify:

   * `Accepted Quantity`: `475`
   * `Rejected Quantity (Scrap)`: `25`
   * `Defect Rate (%)`: `5.00`
   * `First Pass Yield (%)`: `95.00`
   * `Inspection Result`: `Partially Accepted` (with default `10.0%` threshold)
4. **Validate Inspection:** Click **Validate Inspection**. Confirm the status changes to `Validated` and fields become read-only.
5. **Register Scrap:** Click **Register \& Validate Scrap**. Verify a linked `stock.scrap` order is created and validated in Inventory.
6. **Check Analytics:**

   * Open **Quality Control → Quality Dashboard** to inspect weighted KPIs per product across Tree, Graph, and Pivot views.
   * Open **Quality Control → Defect Analysis** to view defects in Tree, Form, and Bar Graph views.
7. **Verify Rejection Rule:** Create an inspection whose defect rate meets or exceeds the configured threshold and confirm Odoo requires **Corrective Action / Notes** before validation.

