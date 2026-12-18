# How to Run the Bhima Hydro EWS Dashboard Locally

### Step 1. Clone the GitHub repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd bhima-hydro-ews
```

### Step 2. Create a Python virtual environment

```bash
python -m venv venv
```

### Step 3. Activate the virtual environment

For Windows (Git Bash):

```bash
source venv/Scripts/activate
```

For Windows (PowerShell):

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 4. Install dependencies

```bash
pip install -r requirements.txt
```

### Step 5. Start the FastAPI server

```bash
uvicorn src.api.main:app --reload
```

### Step 6. Open the dashboard

Open your browser and visit:

**http://127.0.0.1:8000/**

The Bhima Hydro EWS Dashboard should now be accessible locally.

API documentation (if enabled):

http://127.0.0.1:8000/docs

### Note
Keep the terminal running while accessing the dashboard. Press `Ctrl + C` to stop the server.
