Campus Solid Waste Management Reporting System (Group 14)
Stakeholder: Property Office, Dalubhasaan ng Lungsod ng Lucena

PREREQUISITES
- Python 3.11+ (with pip)
- Node.js 18+ (with npm)
- No XAMPP or external database server required (uses built-in SQLite3)

HOW TO RUN ON LOCALHOST (5 STEPS)

1. Load the Clean Database
   Copy "campus_waste_db.sqlite" into the "backend" folder and rename it to "db.sqlite3":
   - Windows (PowerShell): Copy-Item campus_waste_db.sqlite backend\db.sqlite3 -Force
   - macOS / Linux:        cp campus_waste_db.sqlite backend/db.sqlite3
   (Note: "campus_waste_db.sql" is also included as a standard SQL dump of the same clean database.)

2. Install Project Dependencies
   - Backend:  python -m venv backend/venv
               backend\venv\Scripts\activate        (or: source backend/venv/bin/activate)
               pip install -r requirements.txt
   - Frontend: cd frontend
               npm install

3. Start the Backend API Server (Terminal 1)
   cd backend
   venv\Scripts\python manage.py runserver
   (Runs the Django REST API at http://127.0.0.1:8000)

4. Start the Frontend Web App (Terminal 2)
   cd frontend
   npm run dev
   (Runs the React + Vite frontend at http://localhost:5173)

5. Open Localhost in Your Browser
   Visit http://localhost:5173 and log in with any demo account below (or register a new account):
   - Property Office Admin : username: admin     | password: 1234
   - Maintenance Staff     : username: Ariel     | password: staff1234
   - Maintenance Staff     : username: Mike      | password: staff1234
   - Student Reporter      : username: Student1  | password: student1234

