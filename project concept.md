# Project Concept — GYM-APP-by-python

## Purpose

Flask-based gym management system for admins. Features include member management (CRUD), attendance check-in/out, payments, dashboard statistics, and Excel export. Data is stored in SQLite.

## How to Run

1. Go to the app folder:

```bash
cd GYM-APP
```

2. Install dependencies:

```bash
pip install -r requirements.txt
pip install pandas openpyxl
```

3. Start the app:

```bash
python app.py
```

Or double-click `run_gym_app.bat`.

4. Open `http://localhost:5000` in your browser.

**Default login:** `admin` / `1234`

## Languages Used

- Python
- Flask, Flask-SQLAlchemy, Flask-Login
- SQLite
- HTML, CSS, JavaScript (templates)
