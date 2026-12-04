# QueueLink: Simple Distributed Queue Management System

A beginner-friendly Django project for a BSCS final project. Customers,
staff, and administrators use the same Django server from different devices.
Customers see queue changes automatically through JavaScript polling.

Project folder:

```text
C:\Users\HP i7\distributed_queue_system
```

The application code is already complete in this folder. It does not depend
on WebSockets, React, Docker, or microservices.

---

## 1. What the system does

### Customer

- Creates an account and logs in.
- Gets a queue number such as Q001.
- Sees the number currently being served.
- Sees their own status: Waiting, Serving, Served, or Skipped.
- Sees their position in the waiting line.
- Can get a new number after the old ticket is finished.
- Can have only one active ticket at a time.

### Staff

- Logs in and sees the waiting queue.
- Calls the next waiting customer.
- Marks the current customer as Served or Skipped.
- Cannot call another customer until the current one is finished.
- Sees the queue update automatically on other staff devices.

### Administrator

- Logs in to a separate admin dashboard.
- Creates customer and staff accounts.
- Activates or deactivates non-admin accounts.
- Views simple queue statistics.
- Views the latest 100 queue records.

### Main queue rules

- Numbers are created as `Q001`, `Q002`, `Q003`, and so on.
- A database unique constraint prevents duplicate queue numbers.
- Only one ticket can have the Serving status at a time.
- Database locks and transactions protect the queue when two staff devices
  click at the same time.
- Screens refresh queue data with JavaScript polling every 4 seconds.
- All devices share one MySQL/MariaDB database through the Django server.

---

## 2. Why this is a distributed system

This project is a **distributed multi-tier client-server system**.

```text
Customer phone  ---- Wi-Fi / HTTP ---->  Django server on laptop  ---->  MySQL
Staff laptop    ---- Wi-Fi / HTTP ---->  Django server on laptop  ---->  MySQL
Admin laptop    ---- Wi-Fi / HTTP ---->  Django server on laptop  ---->  MySQL
```

It is distributed because:

1. **Different devices (nodes)** use the system at the same time. A customer
   can be on an Android phone while staff use a laptop.
2. **Communication happens over a network** using HTTP requests and JSON.
3. **Resources are shared.** All devices read and write the same centralized
   Django application and database.
4. **Concurrent users must be coordinated.** Database transactions and row
   locks prevent two staff members from serving two customers at once and
   prevent one customer from receiving two active tickets.
5. **Device screens stay synchronized.** The customer phone learns about a
   "Now Serving" change through repeated polling requests to the server.

The server and database are centralized in this classroom version, while the
clients are distributed across multiple devices. That is what is meant by a
distributed system in this project.

The polling cycle is deliberately simple:

1. The browser asks `GET /api/customer-status/` or `GET /api/staff-queue/`.
2. The Django server reads the current data from MySQL.
3. The server returns JSON.
4. JavaScript updates the page without a full refresh.
5. The browser repeats the request after 4 seconds.

---

## 3. Software requirements

Install these first:

- Python 3.10 or newer (this project was tested with Python 3.13)
- XAMPP with MySQL/MariaDB
- Visual Studio Code
- A modern browser (Chrome, Edge, or Firefox)
- A phone and a laptop connected to the same Wi-Fi network for the final test

The Python packages are listed in:

```text
C:\Users\HP i7\distributed_queue_system\requirements.txt
```

Contents:

```text
Django==4.2.30
PyMySQL==1.1.1
```

`PyMySQL` is used instead of `mysqlclient` because it is pure Python and easier
to install on Windows. The project tells Django to use PyMySQL in:

```text
C:\Users\HP i7\distributed_queue_system\queue_system\__init__.py
```

---

## 4. Project folder structure

```text
C:\Users\HP i7\distributed_queue_system\
|
+-- manage.py
+-- requirements.txt
+-- README.md
+-- .gitignore
|
+-- queue_system\                    Project settings and main URLs
|   +-- __init__.py                  PyMySQL setup
|   +-- settings.py                  Database, templates, static files, auth
|   +-- urls.py                      Main URL routes and built-in login/logout
|   +-- wsgi.py
|   +-- asgi.py
|
+-- queue_app\                       Main queue application
|   +-- __init__.py
|   +-- admin.py
|   +-- apps.py
|   +-- decorators.py                customer / staff / admin access checks
|   +-- forms.py                     Registration and admin account forms
|   +-- models.py                    QueueTicket database model
|   +-- urls.py                      Dashboard, action, and API URLs
|   +-- views.py                     Main server logic
|   +-- tests.py                     Automated tests
|   +-- migrations\
|       +-- __init__.py
|       +-- 0001_initial.py          Database table definition
|
+-- templates\
|   +-- base.html                    Shared page layout and navigation
|   +-- 403.html                     Access-denied page
|   +-- registration\
|   |   +-- login.html
|   +-- queue_app\
|       +-- register.html
|       +-- customer_dashboard.html
|       +-- staff_dashboard.html
|       +-- admin_dashboard.html
|
+-- static\
    +-- css\
    |   +-- style.css                White and blue responsive design
    +-- js\
        +-- customer.js              4-second customer polling
        +-- staff.js                 4-second staff polling
```

The `.venv` folder is created later and is not part of the source code.

---

## 5. Start XAMPP MySQL and create the database

### Step 5.1: Start the services

1. Open **XAMPP Control Panel**.
2. Click **Start** beside **MySQL**.
3. Click **Start** beside **Apache** as well if you want to use phpMyAdmin.
4. Both services should turn green.

XAMPP's default MySQL account is:

```text
Username: root
Password: (blank)
Host: 127.0.0.1
Port: 3306
```

If your MySQL port is different, write down the real port. You will need it in
`settings.py`.

### Step 5.2: Open phpMyAdmin

Open this address in your browser:

```text
http://localhost/phpmyadmin
```

### Step 5.3: Create the database

1. Click the **SQL** tab at the top.
2. Paste and run this exact SQL:

```sql
CREATE DATABASE IF NOT EXISTS distributed_queue_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

3. Click **Go**.
4. The database `distributed_queue_db` should appear on the left.

Do not manually create tables. Django migrations will create all tables.

If XAMPP's root account has a password, remember it. You must put it into the
Django setting described below.

---

## 6. Open the project in VS Code and install packages

### Step 6.1: Open the folder

In VS Code, choose **File > Open Folder** and select:

```text
C:\Users\HP i7\distributed_queue_system
```

Open a terminal with **Terminal > New Terminal**.

### Step 6.2: Create a virtual environment

Run this in the VS Code PowerShell terminal:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script, run this once **in the same
terminal**, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

If your VS Code terminal is using Command Prompt instead, use:

```bat
.venv\Scripts\activate.bat
```

After activation, the prompt normally starts with `(.venv)`.

### Step 6.3: Install the required packages

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Check the installation:

```powershell
python -c "import django, pymysql; print(django.get_version(), pymysql.__version__)"
```

Expected output looks like:

```text
4.2.30 1.1.1
```

---

## 7. Configure Django and XAMPP

The important database settings are in:

```text
C:\Users\HP i7\distributed_queue_system\queue_system\settings.py
```

Current configuration:

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": "distributed_queue_db",
        "USER": "root",
        "PASSWORD": "",
        "HOST": "127.0.0.1",
        "PORT": "3306",
        "OPTIONS": {
            "charset": "utf8mb4",
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}
```

Change only what is different on your computer:

- If XAMPP MySQL root has a password, change `"PASSWORD": ""` to that password.
- If XAMPP uses another port, change `"PORT": "3306"`.
- Keep `"HOST": "127.0.0.1"` because MySQL is on the same laptop as Django.
- Keep the database name exactly `distributed_queue_db` unless you also change
  the name created in phpMyAdmin.

The same file also contains:

```python
ALLOWED_HOSTS = ["*"]
```

This allows phones and other computers on your local network to connect during
the classroom demonstration. It is intentionally open for local development.
For a real public website, replace `"*"` with your real domain names.

---

## 8. Create the database tables

In the VS Code terminal, with `.venv` activated, run:

```powershell
python manage.py makemigrations
python manage.py migrate
```

`makemigrations` should normally say:

```text
No changes detected
```

because the initial migration is already included. `migrate` creates the Django
tables plus the `queue_app_queueticket` table.

If you get a database error, see the Troubleshooting section below.

---

## 9. Create the administrator account

Run:

```powershell
python manage.py createsuperuser
```

Enter:

- Username
- Email address (you may press Enter to leave it blank if allowed)
- Password
- Password again

Use a strong password such as `AdminProject!2026`. The password will not be
shown while typing. This account becomes the system administrator because it
has Django's superuser permission.

The first admin account must be created with `createsuperuser`. After that, the
admin dashboard can create staff and customer accounts.

---

## 10. Run the project on your laptop

Start the Django development server:

```powershell
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

You will be sent to the login page.

### First-time accounts

1. **Administrator:** log in with the superuser account you created.
2. **Staff:** on the admin dashboard, use **Create a user**, choose **Staff**,
   and enter a strong password.
3. **Customer:** log out and open `/register/`, or use the admin form to create
   a customer.

All account management in this project happens inside the custom admin
dashboard. There is no separate Django built-in admin page, so staff accounts
cannot reach extra administration tools.

If an administrator forgets their password, run this command and follow the
prompt:

```powershell
python manage.py changepassword YOUR_ADMIN_USERNAME
```

### Role rules

- If `is_superuser` is true, the user is an **Administrator**.
- If `is_staff` is true and `is_superuser` is false, the user is **Staff**.
- Every other user is a **Customer**.
- A logged-in user cannot open another role's dashboard. They receive a 403
  Access Denied page.

---

## 11. Test it on one laptop first

Use a normal browser window and a private/incognito window so the sessions do
not replace each other.

1. In the incognito window, log in as the customer.
2. Click **Get Queue Number**.
3. The first ticket should be `Q001` in a fresh database.
4. In the normal window, log in as staff.
5. The customer appears in the waiting queue within about 4 seconds.
6. Click **Call Next Customer**.
7. The customer screen changes to **Serving** automatically within about 4
   seconds. The Now Serving card shows the number.
8. On the staff page, click **Mark Served**.
9. The customer screen changes to **Served** and offers a **Get Queue Number**
   button again.
10. In an admin session, check the statistics and the queue record.

### Test the safety rules

- Click the customer's get-number form twice quickly. The second request is
  rejected, so only one active ticket is created.
- Try opening the staff dashboard while logged in as a customer. You should get
  Access Denied.
- Try calling next while one customer is still serving. The system warns you to
  finish the current ticket first.
- Create a second staff account and open two staff dashboards. Each page polls
  the same shared database. Only one customer can be Serving.

### Run the automated tests

```powershell
python manage.py test
```

The included tests check queue number creation, one active ticket per customer,
role permissions, calling customers, serving/skipping, JSON APIs, registration,
and admin account actions.

Run a general Django check:

```powershell
python manage.py check
```

---

## 12. Use a phone and a laptop on the same Wi-Fi

### Step 12.1: Start Django for the local network

Stop the old server with `Ctrl+C`, then run:

```powershell
python manage.py runserver 0.0.0.0:8000
```

Do not use `127.0.0.1` for the phone. `0.0.0.0` tells Django to accept
connections from the local network.

### Step 12.2: Find the laptop's IPv4 address

In a second PowerShell window:

```powershell
ipconfig
```

Under the active Wi-Fi adapter, find a line like:

```text
IPv4 Address. . . . . . . . . . . : 192.168.1.25
```

Your number may be different. Write it down.

### Step 12.3: Allow the port through Windows Firewall

Usually Windows shows a firewall prompt when Django starts. Click **Allow
access**. If no prompt appeared or the phone still cannot connect, open
PowerShell as Administrator and run:

```powershell
netsh advfirewall firewall add rule name="QueueLink Django Port 8000" dir=in action=allow protocol=TCP localport=8000
```

Make sure the laptop's Wi-Fi network type is **Private**, not Public. Windows
Firewall settings should allow Python or TCP port 8000 on private networks.

### Step 12.4: Connect the phone

1. Connect the phone and laptop to the **same Wi-Fi network**.
2. On the phone, open Chrome.
3. Enter the laptop's address, for example:

```text
http://192.168.1.25:8000/
```

4. Log in as the customer on the phone.
5. On the laptop, log in as staff in a separate browser window.
6. Get a number on the phone and call it from the laptop.
7. The phone screen updates automatically within 4 seconds.

The database remains private on the laptop. The phone connects only to the
Django server; Django talks to XAMPP MySQL using `127.0.0.1`.

### If the phone cannot open the page

Check these in order:

1. The phone and laptop are on the same normal Wi-Fi network, not a guest
   network.
2. Django was started with `0.0.0.0:8000`, not `127.0.0.1:8000`.
3. The IPv4 address is correct. It can change after reconnecting to Wi-Fi.
4. Windows Firewall allows Python or TCP port 8000.
5. The Wi-Fi router does not have "AP isolation" or "client isolation" enabled.
6. The laptop network is set to Private.
7. Type the complete URL including `http://` and `:8000`.
8. If you changed `ALLOWED_HOSTS`, restore `ALLOWED_HOSTS = ["*"]` for the
   classroom demo.

If a POST action gives a CSRF error from another device, add your laptop's
exact address to `settings.py` and restart Django:

```python
CSRF_TRUSTED_ORIGINS = ["http://192.168.1.25:8000"]
```

This exact setting is normally unnecessary for simple HTTP on a LAN, but it is
the correct fix if Django asks for a trusted origin.

---

## 13. How the main code works

### Queue number generation

In `queue_app/models.py`, the database assigns a unique ID when the ticket is
saved. The model then stores the number as `Q` plus the ID, padded to three
digits:

```text
Database ID 1  -> Q001
Database ID 2  -> Q002
Database ID 12 -> Q012
Database ID 120 -> Q120
```

Because the database ID is already unique and the `queue_number` column also has
`unique=True`, duplicates are prevented.

### One active ticket per customer

In `queue_app/views.py`, `take_ticket()` locks the customer's user row with
`select_for_update()` before checking for an active ticket. Two fast clicks from
the same customer are processed one at a time, so only one ticket is created.

### One serving customer at a time

`call_next_customer()` runs inside `transaction.atomic()`. It locks the active
ticket rows, checks whether a Serving ticket already exists, and only then moves
the oldest Waiting ticket to Serving. A second staff device waits for the first
transaction to finish and then receives the warning instead of creating another
Serving ticket.

`finish_ticket()` also locks the ticket and validates that it is still Serving
before marking it Served or Skipped.

### Automatic updates

- `static/js/customer.js` calls the customer status API every 4000 ms.
- `static/js/staff.js` calls the staff queue API every 4000 ms.
- The API views return JSON only. They do not return full HTML pages.
- The JavaScript updates the existing page with `textContent`, so the page does
  not reload.

The two APIs are:

```text
GET /api/customer-status/
GET /api/staff-queue/
```

### Role enforcement

`queue_app/decorators.py` contains `role_required()`. The dashboards and POST
actions use this decorator. Staff cannot use customer or admin actions, and
customers cannot use staff or admin actions. Django's built-in login system
handles passwords and sessions.

---

## 14. Presentation notes

You can explain the project in this order:

1. **Problem:** separate devices need one organized queue.
2. **Architecture:** customer phone, staff laptop, and admin laptop are clients;
   Django is the shared server; MySQL is the shared database.
3. **Distributed aspect:** devices exchange HTTP requests over Wi-Fi and share
   database state. Polling every 4 seconds synchronizes the screens.
4. **Roles:** customer gets tickets, staff changes ticket status, admin manages
   accounts and views records.
5. **Concurrency protection:** database transactions and row locks ensure one
   serving customer and one active ticket per customer.
6. **Why polling:** it is reliable and easy to understand, without WebSockets or
   extra infrastructure.
7. **Limitation:** this is a small centralized classroom system. A real large
   system could use multiple application servers, a load balancer, Redis, and
   WebSockets. Those are outside the scope of this simple project.

---

## 15. Troubleshooting

### `ModuleNotFoundError: No module named 'django'`

The virtual environment is not active or packages are not installed.

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks activation, use the execution-policy command from Section
6.2.

### `No module named 'MySQLdb'` or `Error loading MySQLdb module`

Make sure you installed PyMySQL and that this file exists with its contents:

```text
C:\Users\HP i7\distributed_queue_system\queue_system\__init__.py
```

It must contain:

```python
import pymysql
pymysql.install_as_MySQLdb()
```

Then run:

```powershell
pip install -r requirements.txt
```

### `Can't connect to MySQL server on '127.0.0.1'` / error 2003

XAMPP MySQL is not running.

1. Open XAMPP Control Panel.
2. Start MySQL.
3. Wait for the green status.
4. Run `python manage.py migrate` again.

Also check that the port in `settings.py` matches XAMPP's actual MySQL port.

### `Access denied for user 'root'@'localhost'` / error 1045

The MySQL password in `settings.py` is wrong or missing. Open phpMyAdmin or
edit the XAMPP configuration to see the actual root password. Put that exact
password in:

```python
"PASSWORD": "your-mysql-password",
```

Do not put spaces around the value inside the quotes.

### `Unknown database 'distributed_queue_db'` / error 1049

The database was not created. Run the SQL from Section 5.3 in phpMyAdmin.

### `Table '...queue_app_queueticket' doesn't exist`

Run migrations:

```powershell
python manage.py migrate
```

### `DisallowedHost` error

The project is already set to `ALLOWED_HOSTS = ["*"]` for classroom testing.
If you changed it, either restore that line or add your laptop's IP address.

### Phone shows "site cannot be reached"

Use the checklist in Section 12. The most common causes are starting Django on
`127.0.0.1` only, using the wrong IP, or Windows Firewall blocking port 8000.

### Phone can load the site, but buttons give a CSRF error

Add the exact LAN origin to `settings.py` and restart:

```python
CSRF_TRUSTED_ORIGINS = ["http://192.168.1.25:8000"]
```

Use your own laptop IP. Keep the `http://` prefix and the `:8000` port.

### `That port is already in use`

Another server is using port 8000. Use another port:

```powershell
python manage.py runserver 0.0.0.0:8001
```

Then open the same port in the browser: `http://LAPTOP_IP:8001/`.

### CSS looks missing or outdated

Make sure you are running with `DEBUG = True` in this classroom project and
the folders are exactly:

```text
static\css\style.css
static\js\customer.js
static\js\staff.js
```

Stop and restart the server, then press `Ctrl+F5` in the browser.

### Staff sees "Please finish the current ticket first"

This is intended behavior. Only one customer may be Serving. Mark the current
ticket Served or Skipped, then click Call Next Customer again.

### A customer says they already have an active ticket

The customer must wait until staff marks the existing ticket Served or Skipped.
This prevents duplicate active tickets.

### Admin created a staff account, but that user still cannot enter the staff dashboard

Use the admin dashboard's **Create a user** form and choose **Staff**. Do not
try to turn a normal customer into staff by editing only the username. The
staff account needs `is_staff = true`, which the form sets.

### Login says the account is inactive

An administrator deactivated the account. In the Admin Dashboard, activate it
again. Inactive users are not allowed to log in.

### PowerShell does not recognize `python`

Install Python with the "Add Python to PATH" option, or try:

```powershell
py --version
```

### MySQL strict-mode warning

The project already sets strict mode through `init_command` in `settings.py`.
If you still see a strict-mode warning, restart MySQL and Django, then confirm
that the installed `settings.py` contains the `init_command` line.

### Reset only the demo queue before a presentation

This deletes queue records but keeps user accounts. Use phpMyAdmin's SQL tab:

```sql
TRUNCATE TABLE queue_app_queueticket;
```

The next new ticket will be Q001 again because the table's auto-increment value
is reset. Do this only when you intentionally want a fresh demonstration. Do
not truncate Django's user or migration tables.

---

## 16. Security reminder

This setup is designed for a local classroom demonstration:

- `DEBUG = True`
- `ALLOWED_HOSTS = ["*"]`
- HTTP, not HTTPS
- The Django development server, not a production web server

Do not expose this directly to the public internet. For a real deployment, use
a strong secret key, `DEBUG = False`, a restricted host list, HTTPS, secure
cookies, a production server such as Gunicorn behind a reverse proxy, and a
dedicated database user with a strong password.

---

## 17. Quick command reference

Run these from:

```text
C:\Users\HP i7\distributed_queue_system
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install packages:

```powershell
pip install -r requirements.txt
```

Create/update database tables:

```powershell
python manage.py makemigrations
python manage.py migrate
```

Create the administrator:

```powershell
python manage.py createsuperuser
```

Start locally:

```powershell
python manage.py runserver
```

Start for phone and laptop:

```powershell
python manage.py runserver 0.0.0.0:8000
```

Run the tests:

```powershell
python manage.py test
```

Check the project:

```powershell
python manage.py check
```

Find the laptop IP:

```powershell
ipconfig
```

---

## 18. Extra features

The system now also includes:

- **Estimated wait time** shown to customers. It is based on the average time
  between Call Next and Mark Served for the 20 most recent served tickets,
  with a 5-minute fallback when there is no history yet.
- **Cancel My Ticket** for a waiting customer. Cancelled tickets stay in the
  records, and the customer can immediately take a new number.
- **Return to Queue** on the staff dashboard for tickets skipped today.
- **Queue Controls** on the admin dashboard. The queue can be closed to stop
  new queue numbers, and an announcement message can be shown at the top of
  every dashboard.

New endpoints:

```text
POST /ticket/cancel/
POST /staff/recall/
POST /manage/settings/
```

Run `python manage.py migrate` after updating the code, because these features
add the `QueueSettings` table and the `cancelled` ticket status.

