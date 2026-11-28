# Cycle Predictor: Menstrual Cycle Prediction App

A modern, feedback-aware menstrual cycle prediction app built with FastAPI, Firestore, and a rolling-average ML model. Features a robust backend, a user-friendly UI, and best practices for Python project structure and version control.

---

## Features
- **Accurate Predictions:** Predicts next N cycles and for a selected month using a rolling average of recent intervals.
- **Feedback Integration:** Users can submit feedback on predictions, which is used to correct and retrain the model.
- **Manual Training:** Retrain the model on demand.
- **Modern UI:** Three views—Prediction, Feedback, and Train Model—built for clarity and ease of use.
- **Firestore Integration:** All data and feedback are securely stored in Firestore.
- **Comprehensive Logging:** All backend modules log key actions for traceability.
- **Best Practices:** Clean Python project structure, .gitignore for secrets and artifacts, and clear separation of concerns.

---

## Project Structure
```
cycle-predictor/
├── app/
│   ├── main.py                # FastAPI app, endpoints, CORS
│   ├── model.py               # Rolling average prediction logic
│   ├── firebase_service.py    # Firestore integration, feedback, correction
│   ├── training_utils.py      # Shared feedback-aware training logic
│   ├── cycle_predictor_ui.html# Modern UI (Prediction, Feedback, Train)
├── data/                      # Data and models (ignored)
├── requirements.txt           # Python dependencies
├── .gitignore                 # Ignore rules for secrets, data, venv, etc.
├── .env.example               # Example environment variables
├── Procfile                   # Railway deployment process file
└── README.md                  # Project documentation
```

---

## Getting Started

### 1. Clone the Repository
```sh
git clone <repo-url>
cd cycle-predictor
```

### 2. Set Up Python Environment
```sh
python -m venv venv
.\venv\Scripts\activate  # On Windows
pip install -r requirements.txt
```

### 3. Configure Firestore (Local Development)
- Place your `firebase_key.json` in `app/` (never commit this file).
- Set up your Firestore project as described in Google Cloud docs.

### 4. Run the App Locally
```sh
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- Run this command from the `cycle-predictor/` project root, not from `app/`.
- The separate frontend uses this backend by default at `http://127.0.0.1:8000` during local development.

### 5. (Optional) Reset Menstrual Data
- Use `app/reset_menstrual_data.py` to initialize or reset your data (one-time script).

---

## Usage
- **Prediction:** Enter your last period date and predict upcoming cycles or for a specific month.
- **Feedback:** Submit actual period dates and comments to improve predictions.
- **Train Model:** Manually retrain the model with all available data and feedback.

---

## Development & Best Practices
- All secrets, data, and environment files are ignored via `.gitignore`.
- Logging is enabled throughout the backend for debugging and traceability.
- UI and backend are decoupled for easy updates and maintenance.

---

## Deploying to Railway.app

1. **Set up secrets in Railway:**
   - Add `FIREBASE_KEY_JSON` as a Railway secret. Paste the full JSON content of your Firebase key (not the path).

2. **Push to GitHub:**
   - Make sure `.gitignore` excludes `firebase_key.json`, `.env`, and all secrets/data.
   - Push your code to your GitHub repository.

3. **Connect Railway to your GitHub repo:**
   - In Railway, create a new project and link your GitHub repo.
   - Railway will auto-detect the `Procfile` and deploy using `uvicorn`.

4. **Access your app:**
   - The FastAPI backend and UI will be available at your Railway app URL.
   - The UI will work out of the box with the deployed API (no URL changes needed).

---

## Environment Variables
- `FIREBASE_KEY_JSON`: Paste the full JSON content of your Firebase service account key (not a file path).
- `FRONTEND_URL`: Frontend URL used after Google Calendar authorization. For production, set this to `https://mpcfrontend.pages.dev`.
- `GOOGLE_OAUTH_REDIRECT_URI`: OAuth callback URL. For production behind Cloudflare Pages, set this to `https://mpcfrontend.pages.dev/api/auth/google/callback` and add the same URL to the Google OAuth client's authorized redirect URIs. The Pages `/api` function forwards the callback to the backend.

---

## Acknowledgments
- Built with FastAPI, Firestore, and modern Python best practices.
- UI inspired by modern web app design principles.
