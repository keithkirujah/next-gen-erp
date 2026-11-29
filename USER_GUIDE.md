# NextGen ERP — Quick guide for shop owners

## Your first day
1. **System Settings → Business**: enter your business name, tagline, address, phone, email, tax number, upload your **logo**, add M-Pesa/bank **payment details** and an **invoice footer**.
2. Set **tax**: enter your rate (16% VAT) and tick **"Prices already include tax"** if your shelf prices already contain VAT.
3. **Printer setup** (button in Settings and on the POS): pick your printer and paper — A4 sheets, or a 58/80 mm receipt roll. Print the test page once. On the POS, tick **Receipt** to print each completed sale automatically; untick it to stop.
4. **Database and Backup**: choose a backup folder on a USB drive or Google Drive/OneDrive folder. Real-time Backups are ON by default; pick how often. You will see a notice after every backup.
5. Add products (or import a CSV in Inventory) and start selling.

## School / training centre
1. Select **School / training centre** under Business profile, then open **Students & Enrolment**.
2. In **Academic setup**, create the academic year, its terms, and class/course sections. Set each class capacity and homeroom teacher before enrollment.
3. In **Admissions**, enter applications, record review decisions, and enroll accepted applicants. Enrollment can assign the student to an active class section; capacity limits are enforced.
4. Use **Students & admissions** for the student register, **Guardians & contact log** for linked family contacts and follow-up history, and **Attendance** for daily attendance.
5. In **Class timetable**, add weekly periods. The system blocks overlapping class, teacher, and room bookings. **Assessments & results** records marks against the configured terms and classes.
6. **Report cards & transcripts** generates term summaries and cumulative transcripts for printing or CSV export. **Fee accounts** records charges and payments in the shared cash ledger.

Guardian communications are currently recorded as a staff contact log. The app does not send SMS, email, or portal messages, and M-Pesa entries are references rather than live payment confirmations.

## Every day
- **Open shift** on the POS with your cash float. **Close shift** at night: count the cash, and the system shows over/short and prints the **Z-report**.
- The **Dashboard Pulse card** shows today's sales, your daily goal, the last 14 days, your selling streak and a useful insight. Click the ring to set a goal.
- **F6** holds a sale while you serve someone else, **F7** recalls it. **F9** completes the sale.
- **Ctrl+F** jumps straight to record search. **Ctrl+K** opens the command palette: type a module or task (sale, customer, receive stock, repair intake, add product, expense, reports, backup, printer…) and press Enter. It only lists destinations your account can access. **Ctrl+L** locks the screen.
- **Reports** has ten ready reports (sales by day, best sellers, takings by payment method, tax collected, profit, unpaid invoices, stock value, reorder list, expenses, shifts). Export any to CSV or print it.

## If something goes wrong
- Backups failing? A red notice appears with a **Retry now** button. Check the backup folder is connected.
- Anything strange: Database and Backup → **Open log folder** and send `nextgen_erp.log` to support.
- Forgot to close the app? It saves a final backup when you close it.

## Good to know (limits of this version)
- Single till per business; one shift open at a time.
- No KRA eTIMS integration yet — receipts say "not a fiscal receipt".
- No POS discounts, no cash-drawer kick command, no M-Pesa STK push yet.

## Guided walkthrough — every workspace
The **Guided tour** button in the top bar can be replayed whenever you need it. It is role-aware and adds a page-by-page explanation for the destinations visible to your account. It explains what a page is for, the normal workflow, and a practical safety tip. You can move Back/Next, skip it, or finish it; it does not lock you into a training mode.

| Workspace | What it is for |
|---|---|
| Dashboard | A quick view of business activity and alerts; use it to spot work, then verify details in the underlying page. |
| Sales / Receipts | Record sales, customer details, payment/credit and the resulting receipt or invoice. |
| Point of Sale | Fast counter sales, held sales, shifts, cash float and closing reconciliation. |
| Stock / Inventory | Product catalogue, SKUs, prices, quantities, stock movement and reorder information. |
| Purchasing / Suppliers | Supplier records, purchase orders and goods receiving; only received and checked goods should increase stock. |
| Customers / CRM | Customer details, contact history, purchases and credit settings. |
| Product Lending | Temporary product issue agreements, due dates, approval limits, repayment and return/condition tracking. A loan is not an ordinary sale. |
| Service & Repairs | Intake, customer/device lookup, fault, quote/charge, customer approval, technician work, parts, ready status, payment and collection. |
| Returns | Find the original sale, confirm the item and reason, inspect its condition, record the refund/exchange and stock disposition. Defective items should be quarantined. |
| Finance / Cashbook | Track confirmed cash movements, payment channels, expenses and references. Reconcile against actual cash, M-Pesa and bank records. |
| Reports | Review filtered totals and exceptions, then print or export. Confirm the source records when something looks unusual. |
| User Management | Create/disable users and assign roles/individual authority. Use unique logins and remove access when a person leaves. |
| Role Permissions | Give each role only the capabilities required; test permissions with a non-admin account. |
| Module Manager | Enable the workspaces needed for the business. Disabling is not a data deletion operation. |
| Feature Store | Review optional capabilities and requirements before enabling. |
| Integrations | Configure external services and test connections. Credentials should be entered locally, not shared in messages/screenshots. |
| System Settings | Business identity, logo, tax, defaults and preferences. Test a sample receipt/invoice after changing branding or tax. |
| Database & Backup | Back up to a separate drive/cloud-synced folder, inspect backup history, and periodically verify a restore. Restore replaces current data; create a safety copy first. |
| Custom workspaces | The administrator-defined form holds records for that configured workflow. Read the field labels, search before creating duplicates, and keep the status/history accurate. |

Your tour only includes the pages that your role and enabled modules can access. Admin-only configuration pages are not shown to staff.

## Repairs: a simple recommended routine
1. **Receive device**: search the customer/device first; use the ticket/QR scan if available. Enter the customer name and phone, device/model, and the reported fault. The optional details include serial/IMEI, condition, accessories, warranty, specs and dates.
2. **Issue intake tickets**: print the device tag for the workshop and customer claim ticket. Keep the tag with the device and the claim ticket with the customer.
3. **Inspect & quote**: record diagnosis and estimate. Set the charge that the customer is expected to pay, then communicate it before work proceeds.
4. **Approval**: record the customer's approval or decline. Do not begin chargeable work until approval is documented.
5. **Work & parts**: update work performed and issue the correct stock part against the repair ticket.
6. **Ready**: mark ready only after the work is complete and the device has been checked.
7. **Payment & collection**: record payment against the ticket. Collect the device only after the remaining balance is zero (or the authorised workflow explicitly permits it). Keep the ticket searchable for future history.

## Safe application updates
- Open **System Settings → Update Centre** (administrator permission required).
- Select the full-update ZIP, review the version, file list and release notes, then choose **Install update & restart**.
- The update splash will appear after the ERP closes. It creates a recovery point, applies the files and restarts the ERP.
- The package is integrity-checked by SHA-256. This checks for accidental changes, but it does **not** prove the package publisher's identity; only install packages from a trusted source.
- If the new build behaves badly, open Update Centre and choose **Roll back…**. Select a saved recovery point. Rollback restores application files only; business records are intentionally left as they are.
- If the update cannot finish, the updater attempts to restore the prior files automatically. Keep the update backup folder and do not delete it until the new version has been used successfully.
- Update packages exclude the system database, business workspaces, settings and user backups. The ordinary installer is also designed to keep the user-data folder when upgrading/uninstalling.

## Package an in-app update (developer)
After building the Windows one-folder app, run:
```bat
python packaging\create_update_package.py --source dist\NextGenERP --version 2.1.0 --notes CHANGELOG.md --output dist\NextGenERP-Update-2.1.0.zip
```
Import that ZIP from the Update Centre on a user's installed copy. The package builder writes a manifest and SHA-256 hashes. Do not distribute a package until it has been tested on a clean Windows machine and a copy of a real backup has been restored successfully.
