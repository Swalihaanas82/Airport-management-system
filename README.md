# Airport Management System — Web Version

This project converts the report's Python CLI + MySQL Airport Management System into a browser-based application using **HTML, CSS, JavaScript, Flask (Python), and MySQL**.

## Included features
- Public flight schedule and live search by flight number, airline, source, destination, or status.
- Administrator login.
- Flight CRUD: add, view, edit, and delete.
- Passenger CRUD: add, view, edit, and delete.
- Passenger records are linked to flights; deleting a flight cascades to its passengers.
- Automatic flight status rules from the report:
  - More than 30 minutes before departure: Scheduled
  - Within 30 minutes before departure: Departing Soon
  - After departure and before arrival: In Air
  - At/after arrival: Arrived
- Automatic passenger status rules from the report:
  - More than 2 hours before departure: Not Checked-in
  - Within 2 hours before departure: Checked-in
  - At/after departure: Boarded

## Requirements
- Python 3.9+
- MySQL Server 8+
- VS Code or another code editor

## Setup
1. Extract the ZIP and open the `airport_management_web` folder in VS Code.
2. Create and activate a virtual environment (optional but recommended):
   - Windows: `py -m venv venv` then `venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv venv` then `source venv/bin/activate`
3. Install packages: `pip install -r requirements.txt`
4. Create the database and tables by running `schema.sql` in MySQL Workbench or the MySQL command line.
5. Copy `.env.example` to `.env` and enter your MySQL password. Set a new admin password and secret key.
6. Run the application:
   - `python -m flask --app app run --debug`
7. Open `http://127.0.0.1:5000` in your browser.

## Default admin login
If you do not create a `.env` file, the development defaults are:
- Username: `admin`
- Password: `admin123`

Change these before using the application beyond a local demonstration.

## Project structure
```
airport_management_web/
├── app.py
├── schema.sql
├── requirements.txt
├── .env.example
├── README.md
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── script.js
```

## Notes
- This is a web implementation of the report's core flight and passenger functions. The report describes a command-line interface; this version replaces that interface with a responsive web dashboard.
- The report's abstract mentions staff records, but its shown database design and code focus on `flights` and `passengers`; this implementation follows those documented tables.
- Use sample data for demonstrations. Do not expose the development admin credentials or deploy the debug server publicly.
