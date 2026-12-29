# MedAssist AI

**Team 5 · Infosys Springboard internship**

MedAssist AI is a team-built educational platform for symptom intake, machine learning, risk assessment, follow-up guidance and reporting. Patients can record symptoms and review their history. Separate development branches extend the workflow to doctors, clinics and administrators.

[Project modules](#seven-project-modules) · [Branch index](#branch-index) · [Run locally](#run-locally) · [Try a sample assessment](#try-a-sample-assessment) · [API reference](#api-reference) · [Model and dataset](#model-and-dataset) · [Development status](#development-status)

## Project preview

![MediAssist AI in dark mode showing the Cards and Body map switch, search, category counts, five-column symptom grid and selection panel](docs/images/symptom-analysis.webp)

*Module 2 · Dark mode in the redesigned standalone frontend. The dashboard on `main` still uses the four-symptom form.*

### Explore the symptom selector

The redesigned selector has two steps, **Symptoms** and **Review**. Both browsing modes share one selection, so you can start with a keyword, explore a body region and review everything together.

| Feature | How it works |
| --- | --- |
| Cards | Browse 25 color-coded symptom cards across six categories. Category counts show the catalogue breakdown, and the results counter updates as you filter. Wide desktops display five cards per row. |
| Body map | Choose Head, Throat, Chest, Arms, Abdomen, Back or Legs to filter the cards. Choose General for whole-body symptoms, or All regions to return to the full list. Region buttons never select symptoms or infer a diagnosis. |
| Search | Search by name or everyday terms such as `tiredness` for Fatigue. Direct matches are highlighted. If no direct match exists, a query of four or more characters can suggest a spelling correction, such as `fevr` for Fever. |
| Selection | Select multiple cards, switch on **Selected only**, remove individual entries, or use **Clear All**. **Undo removal** restores the previous selection. **Reset filters** keeps selected items. |
| Layout and themes | The selection stays in a side panel on desktop and moves to an expandable bottom panel on smaller screens. Light and dark modes remember the theme preference. Symptom selections reset on reload. |
| Review and feedback | Checkmarks and brief notifications confirm changes. Flagged symptoms display an emergency notice. Expand **For information only** to read the disclaimer. Review stays disabled until at least one symptom is selected. |
| Keyboard access | Tab through the controls, use Enter or Space on buttons, and press Escape to clear a focused search or close the review dialog. Closing the dialog returns focus to Review. |

**Try it:** Select Fever in Cards, open Body map, choose Head and select Headache. Open Review to see both entries. Choose Edit selection to return without losing either one.

The standalone review is a local preview. It sends no patient data. When a parent application supplies an `onSubmit` callback, the dialog waits for confirmation, blocks repeat clicks while pending and keeps the selection available for retry if confirmation fails.

## Project guide

The team develops features across several branches. Choose the version that matches what you want to run.

| Goal | Where to start |
| --- | --- |
| Run the default patient dashboard | Follow [Run locally](#run-locally) on `main`. This is the four-symptom, binary-outcome application. |
| Explore the broader patient and staff workflow | Read the [integration guide](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/MEDASSIST_IMPLEMENTATION_DOCUMENTATION.md) on `feature/ramya/module4-integration`. |
| Try the standalone 25-symptom selector | Follow the [frontend module guide](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/d18673273d1f682f51ddf000ff768e58bbbd3de5/docs/SYMPTOM_SELECTION.md). This branch uses `npm start` and a local review dialog. |

### Seven project modules

The following inventory covers work across the repository. The [branch index](#branch-index) identifies separate implementations and shared snapshots. Code and tests on a feature branch do not establish that the feature is deployed or available on `main`.

| Module | Capabilities across branches | Implementation examples |
| --- | --- | --- |
| 1 · Accounts and access | Authentication, patient profiles, account status, permissions and separate patient, doctor, clinic and admin views. | [Administration](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/backend/routes/admin.py) · [Clinics](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/backend/routes/clinic.py) · [Doctors](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/backend/routes/doctor.py) |
| 2 · Symptom intake | The standalone redesign adds synchronized card and body-map views, category counts, search, undo and a responsive review panel. The integration branch correlates a saved entry with earlier symptoms and risk history. | [Search](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/d18673273d1f682f51ddf000ff768e58bbbd3de5/frontend/src/components/symptomSearch.js) · [History correlation](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/backend/routes/symptom_analysis.py) |
| 3 · Machine learning | Data preparation, model comparison, binary outcome classification and a separate expanded disease predictor. | [Data handoff](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/241c4623d69c3759fd4fff1df86531772da9a8b4/dataset/processed/TEAM_HANDOFF.md) · [Model selection](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/0d3c85703c753ca00663431d15d2065abe79f88b/ml_models/README.md) · [Expanded evaluation](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/MODULE3_MODEL_EVALUATION.md) |
| 4 · Risk and severity | Emergency flags, symptom severity evaluation, risk scoring and categorization. The integration branch also includes specialist assignment. | [Severity](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/backend/services/severity_evaluator.py) · [Risk](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/module4/risk_assessment_integration/backend/risk_assessment_router.py) · [Assignment](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/backend/routes/assignments.py) |
| 5 · Recommendations | Healthcare guidance, lifestyle advice, preventive suggestions and follow-up guidance. The integrated API assembles the sections into one response. | [Recommendation API](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/backend/routes/recommendations.py) · [Lifestyle advice](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/ef6767d19f21d6fe0518532628d1e1d2d8e3498b/README.md) |
| 6 · Reports | Patient summaries, assessment history, report retrieval and PDF downloads. The standalone and integrated routes use different paths. | [Summary and history](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/ccd038e350a3194de09593adb710222c6a7d6fbd/module6/health_reports/README.md) · [Integrated reports](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/backend/routes/health_reports.py) |
| 7 · Analytics | Date-filtered summaries, disease distribution, symptom trends, healthcare insights, system performance and BRFSS survey summaries. | [Summary](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/383edb97f9dead460d613f18f36912a60a5c5603/medassist-analytics/backend/README.md) · [Distribution](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/31c6f55d04c0b3a1f5560a93963b02c2f3931ff4/module7/disease_prediction_analytics/README.md) · [BRFSS](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/backend/routes/brfss_analytics.py) |

### Integrated patient workflow

In the [integration dashboard](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/frontend/src/App.jsx), a patient submits symptoms once. The application uses the saved record ID to request further analysis. The following diagram shows the request order. Some steps depend on available results and configured staff.

```mermaid
flowchart TD
    A["Save symptoms"] --> B["Assess risk and correlate history"]
    B --> C["Request expanded predictions"]
    C --> D{"Specialist category available?"}
    D -->|Yes| E["Request doctor assignment"]
    D -->|No| F["Generate guidance"]
    E --> F
    F --> G["Create report and refresh history"]
```

The integrated API includes `POST /predict-diseases`, `POST /api/symptom-analysis/{patient_symptom_id}/correlate`, `POST /patient/assignments/automatic`, `POST /api/recommendations/generate` and `GET /api/health-reports/{report_id}/download`. The [API reference](#api-reference) below covers only the default branch.

**Model distinction.** The integration branch’s evaluation notes describe a 33-class model with 33 input features and 300 trees. Its original training pipeline and dataset provenance remain unconfirmed. The binary training script on `main` cannot reproduce that artifact. Neither model has established clinical validity.

**Running the integration version.** To explore it without changing your current checkout, run the following from the repository root.

```bash
git fetch origin feature/ramya/module4-integration
git worktree add --detach ../medassist-integration FETCH_HEAD
cd ../medassist-integration
```

Read the integration guide and [Compose configuration](https://github.com/springboardmentor4132x/Med-Assist--Team5/blob/aa3c9300320786316bcdd9fe4064478be73e187f/docker-compose.yml) before starting services. Compose expects `backend/.env` and a `DATABASE_URL_DOCKER` value available to Compose. Provide a database reachable from the backend container. The configuration publishes ports 5173 and 8000, so stop any other local instance using those ports first. The integration branch includes tests for prediction, severity, emergency flags, risk, recommendations and administration.

## Branch index

<details>
<summary>All 25 branches reviewed on 30 December 2026</summary>

Each branch name links to its current files. The short commit ID links to the reviewed snapshot. Repeated IDs mean the branches shared the same commit at review time.

| Branch | Snapshot | Scope |
| --- | --- | --- |
| [`main`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/main) | [`58dc445`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/58dc445349b17d7875a6ecb28fd9bfc0fa1b599f) | Default application documented below. Four symptoms, binary prediction and user-specific history. |
| [`feature/ramya/module4-integration`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/ramya/module4-integration) | [`aa3c930`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/aa3c9300320786316bcdd9fe4064478be73e187f) | Broadest integration snapshot reviewed. Includes role dashboards, expanded prediction, risk, recommendations, reports, analytics and Docker configuration. |
| [`integration/team5-complete-project`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/integration/team5-complete-project) | [`ee5cca5`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/ee5cca599bc1b7e2fbf9882bc8b7c5b22e1ad934) | Earlier integration with patient profiles, expanded prediction, severity evaluation and role dashboards. |
| [`AdminDashboard`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/AdminDashboard) | [`29d547c`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/29d547cc0f651ba395646cf51df58bf006ecf0c8) | Standalone administration app with guarded routes, user and role management, clinics, doctors and patient lists. |
| [`feature/Ramyas/team5-registration-and-login-auth`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/Ramyas/team5-registration-and-login-auth) | [`b727c33`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/b727c33d30be10c157b6be2cddc996a7acb65345) | Account registration, sign-in, bearer-token workflow and client-side symptom validation. |
| [`feature/Prabhas-patient-profile-management`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/Prabhas-patient-profile-management) | [`5cde75a`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/5cde75a3ad007d2e006c4e5e9bc34ad765d3ea3b) | Profile models, schemas, service, endpoints and tests for patient account data. |
| [`feature/Prateek-Kumar-Symptom-Selection(Frontend)`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/Prateek-Kumar-Symptom-Selection%28Frontend%29) | [`d186732`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/d18673273d1f682f51ddf000ff768e58bbbd3de5) | Standalone React selector with 25 symptoms, aliases, typo suggestions, undo, theme controls, review and tests. Review is local by default. |
| [`feature/ramyas/symptom-validation`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/ramyas/symptom-validation) | [`4345edb`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/4345edbc5d79779523aa9254f31a1e627d5823ea) | Server-side normalization and validation of supported symptoms, blank entries and duplicates. |
| [`feature/prabhas-dataset-exploration-and-data-preprocessing`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/prabhas-dataset-exploration-and-data-preprocessing) | [`241c462`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/241c4623d69c3759fd4fff1df86531772da9a8b4) | Dataset comparison, exploration reports, preprocessing code and cleaned-data handoff. |
| [`member2-and-3`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/member2-and-3) | [`0d3c857`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/0d3c85703c753ca00663431d15d2065abe79f88b) | Model training, evaluation and selection, with separate model artifacts and label encoders for disease and outcome prediction. |
| [`feature/sharath-prediction-logic`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/sharath-prediction-logic) | [`d1535fb`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/d1535fb9d7384b24165c2fe47b7a5299ab163b2e) | Prediction logic, symptom normalization and result presentation in the nested Module 3 project. |
| [`feature/sharath/search-engine-backend-integration`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/sharath/search-engine-backend-integration) | [`30d140b`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/30d140b5ce8b30acc8140726ed106c4741bef5f8) | Backend integration work includes a nested Module 3 project under `Desktop/sharath/module3/`. The root application is separate. |
| [`feature/prabhas-emergency-case-identification`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/prabhas-emergency-case-identification) | [`5243d36`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/5243d36372de26b56695146991eedc09ba68f7c8) | Emergency identification rules, schemas, tests and UI alerts in `module4/`. |
| [`Project`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/Project) | [`9493638`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/9493638488a2084c7d609084b4949753e72f884a) | Risk categorization demo with rule explanations and tests. Same revision as `member4`. |
| [`member4`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/member4) | [`9493638`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/9493638488a2084c7d609084b4949753e72f884a) | Same risk categorization implementation as `Project`. |
| [`feature/sharath/Health-risk-calculation`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/sharath/Health-risk-calculation) | [`75d071a`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/75d071a87bda62377160bdba188e1f57b139ec2a) | Same revision as the risk reports branch. Integrated risk scoring lives under `module4/` on the Ramya integration branch. |
| [`feature/sharath-Risk-Assessment-reports`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/sharath-Risk-Assessment-reports) | [`75d071a`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/75d071a87bda62377160bdba188e1f57b139ec2a) | Same snapshot as the health risk calculation branch. See Module 6 for the separate report implementation. |
| [`member3`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/member3) | [`ef6767d`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/ef6767d19f21d6fe0518532628d1e1d2d8e3498b) | Lifestyle advice components, input handling, formatting, sample responses and tests. |
| [`feature/prabhas-preventive-care-suggestions`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/prabhas-preventive-care-suggestions) | [`f09808d`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/f09808d64b3479103d751f57a12559731944ef96) | Preventive care rules, API, panel and tests in `module5/`. |
| [`feature/Prabhas-Patient-Health-Summary-&-History`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/Prabhas-Patient-Health-Summary-%26-History) | [`ccd038e`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/ccd038e350a3194de09593adb710222c6a7d6fbd) | Patient summaries, report history, ReportLab PDF export and tests in `module6/health_reports/`. |
| [`feature/Ashish/pdf-generation`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/Ashish/pdf-generation) | [`2913975`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/29139757901f50b4f1c21475e53b166d892e360f) | PDF generation handoff in a ZIP archive. Archive contents and execution were not verified. |
| [`siva-prasad`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/siva-prasad) | [`383edb9`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/383edb97f9dead460d613f18f36912a60a5c5603) | Separate `medassist-analytics/` application for date-filtered summary analytics, sample data and tests. |
| [`feature/prabhas-disease-prediction-analytics`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/prabhas-disease-prediction-analytics) | [`58dc445`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/58dc445349b17d7875a6ecb28fd9bfc0fa1b599f) | Same revision as `main`. See the separate Module 7 branch for prediction analytics. |
| [`feature/prabhas-module7-disease-prediction-analytics`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/prabhas-module7-disease-prediction-analytics) | [`31c6f55`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/31c6f55d04c0b3a1f5560a93963b02c2f3931ff4) | Disease-distribution and summary analytics, dashboard components, API client and integration contract tests. |
| [`feature/sharath/Healthcare-insights`](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/sharath/Healthcare-insights) | [`58dc445`](https://github.com/springboardmentor4132x/Med-Assist--Team5/commit/58dc445349b17d7875a6ecb28fd9bfc0fa1b599f) | Same revision as `main`. The integrated insights endpoint is on the Ramya integration branch. |

</details>

## Default branch guide

The workflow diagram, setup commands, API reference and model details below describe the root application on `main`.

![After sign-in, the dashboard saves symptoms, requests a prediction and refreshes patient history.](docs/images/medassist-workflow.svg)

> [!IMPORTANT]
> Use fictional data for demonstrations. The model predicts the dataset’s **Positive** or **Negative** outcome label. It does not identify a disease, establish a diagnosis or recommend treatment.

## What you can do on main

- **Manage a session.** Register with a name, email and password. Sign in to access saved records and log out to revoke the current token.
- **Record an assessment.** Choose one or more of **Fever**, **Cough**, **Fatigue** and **Difficulty Breathing**. Add age, gender, symptom duration, blood pressure, cholesterol level and optional notes.
- **Generate a prediction.** The dashboard first saves the record, then requests a prediction and refreshes **My Patient Records**. The result appears separately from the saved form data.
- **Manage records through the API.** Authenticated endpoints support listing, reading, updating and deleting individual entries.

## How the project is organized

| Layer | Implementation | Entry points |
| --- | --- | --- |
| Dashboard | React 19, Vite, CSS | [App.jsx](frontend/src/App.jsx) · [Auth.jsx](frontend/src/components/Auth.jsx) · [API client](frontend/src/services/api.js) |
| Web API | FastAPI and Pydantic | [Routes and validation](backend/main.py) · [Account routes](backend/routes/auth.py) |
| Authentication | Bearer tokens, password hashing and token revocation | [Security service](backend/services/security.py) |
| Storage | SQLAlchemy with a configurable database URL | [Connection](backend/database/connection.py) · [Data models](backend/database/models.py) |
| Prediction | pandas, scikit-learn and joblib | [Training](backend/services/train_model.py) · [Inference](backend/services/predict.py) |

Use the top-level `frontend/`, `backend/`, `dataset/` and `ml_models/` directories. The commands below use those paths throughout.

## Run locally

The following setup targets macOS or Linux. Use Git, Python 3.10 or newer, Node.js 22.12 or newer, npm and a local PostgreSQL database. The [frontend lockfile](frontend/package-lock.json) records JavaScript dependencies. Python package versions are currently unpinned.

### 1. Clone the repository

```bash
git clone --branch main https://github.com/springboardmentor4132x/Med-Assist--Team5.git
cd Med-Assist--Team5
```

### 2. Prepare the Python environment

Run these commands from the repository root in the first terminal.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install fastapi uvicorn sqlalchemy psycopg2-binary python-dotenv \
  'pydantic[email]>=2' 'pwdlib[argon2]' PyJWT pandas scikit-learn joblib
```

### 3. Configure the database and sign-in secret

Create a dedicated local database named `medassist` and give your development user permission to create tables. Create `backend/.env` with your local connection details and an independent random secret.

```dotenv
DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@localhost:5432/medassist
SECRET_KEY=REPLACE_WITH_A_RANDOM_LOCAL_SECRET
```

Generate a value for `SECRET_KEY` with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Keep the environment file, credentials and local database contents out of commits.

### 4. Start FastAPI

From the repository root, initialize the tables in the new database and start the API.

```bash
python -m backend.database.create_tables
python -m uvicorn backend.main:app --reload --port 8000
```

Open [interactive API documentation](http://127.0.0.1:8000/docs) or [the health endpoint](http://127.0.0.1:8000/health). The health route reports that the service is responding. Saving a sample record checks the database path.

The prediction module loads `ml_models/random_forest_model.pkl` at startup using a path relative to the working directory. Only load model files from a trusted source.

### 5. Start the dashboard

In a second terminal, start from the repository root.

```bash
cd frontend
npm ci
npm run dev -- --port 5173 --strictPort
```

Open [http://localhost:5173](http://localhost:5173). The frontend calls `http://127.0.0.1:8000`. FastAPI allows both `localhost` and `127.0.0.1` on port 5173. If the port is busy, stop the conflicting process or coordinate an origin change in [backend/main.py](backend/main.py).

## Try a sample assessment

1. Register a fictional account and sign in.
2. Enter age **24**, gender **Female**, symptoms **Fever** and **Cough**, and duration **2 days**. Set both blood pressure and cholesterol to **Normal**.
3. Select **Generate Prediction**. Look for the outcome under **Prediction Results** and confirm that the entry appears under **My Patient Records**.
4. Sign out and back in to check that the saved entry is still available.

To exercise inference independently, run the following request with the API running. It calls the prediction endpoint without saving a patient record.

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{
    "age": 24,
    "gender": "Female",
    "symptoms": ["fever", "cough"],
    "duration_days": 2,
    "blood_pressure": "Normal",
    "cholesterol_level": "Normal"
  }'
```

Read the output from `prediction_result.prediction`. The server also returns a notice explaining the educational scope of the result.

## API reference

Use the token returned by `POST /auth/login` as `Authorization: Bearer <access_token>` for protected routes.

| Method | Route | Purpose | Token |
| --- | --- | --- | --- |
| GET | `/`, `/health` | Service information and status | No |
| POST | `/auth/register` | Create an account | No |
| POST | `/auth/login` | Obtain a bearer token | No |
| POST | `/auth/logout` | Revoke the current token | Yes |
| POST | `/symptoms` | Save an assessment | Yes |
| GET | `/patients` | List the signed-in user’s records | Yes |
| GET, PUT, DELETE | `/patients/{patient_id}` | Read, update or delete a record | Yes |
| POST | `/analyze-symptoms` | Run demonstration rules | No |
| POST | `/predict` | Compute a binary outcome | No |

### Input validation

| Field | Accepted values |
| --- | --- |
| `age` | Integer from 0 to 120 |
| `symptoms` | One or more supported names. The API trims whitespace, lowercases names and rejects blank, duplicate or unsupported entries. |
| `duration_days` | Integer from 1 to 365 |
| `gender` | Prediction requires `Female` or `Male` |
| `blood_pressure`, `cholesterol_level` | Prediction accepts `Low`, `Normal` or `High`. Both default to `Normal`. |
| `additional_notes` | Optional text up to 500 characters |

## Model and dataset

The [training script](backend/services/train_model.py) reads the [cleaned dataset](dataset/cleaned_disease_dataset.csv). Its 300 records contain **157 Positive** and **143 Negative** outcome labels.

| Training choice | Value |
| --- | --- |
| Target | `Outcome Variable` |
| Eight inputs | Four symptom flags, age, gender, blood pressure and cholesterol level |
| Preparation | One-hot encoding of categorical values |
| Split | Stratified 80% training and 20% testing, with random seed 42 |
| Estimator | Random Forest classifier with 100 trees |

The [prediction service](backend/services/predict.py) aligns the encoded input with the feature columns used during training. Duration and notes are stored with the record and do not enter the model. The dataset’s `Disease` column is outside the training target and input features.

<details>
<summary>Retrain the demonstration model</summary>

From the repository root with the Python environment active, run the training script only when you intend to replace the local model artifact.

```bash
python -m backend.services.train_model
```

The script reports training and test scores, prints a classification report and writes `ml_models/random_forest_model.pkl`. Review the resulting file change before committing. A normal application launch uses the existing artifact.

</details>

## Development status

| Area | Current scope |
| --- | --- |
| Dashboard | The main application accepts four symptoms. The [expanded symptom selector](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/Prateek-Kumar-Symptom-Selection%28Frontend%29) is a separate frontend prototype with 25 entries. Additional names require API and model mapping before integration. |
| Rule-based analysis | The [example rules](backend/services/symptom_analyzer.py) use symptom pairs that include names outside the current allowlist. Valid requests currently reach the fallback response. The dashboard uses `/predict` for its outcome. |
| Recommendations | [Module 5 documentation](docs/MODULE5_TREATMENT_RECOMMENDATIONS.md), [UI components](frontend/src/pages/TreatmentRecommendations.jsx) and [service code](backend/services/recommendation_service.py) are available. The main API does not register recommendation routes. |

## Checks and troubleshooting

Run `npm run lint` and `npm run build` inside `frontend/` to check the dashboard. For a quick API check, repeat the example request with `["fever", "Fever"]`. The API should reject the duplicate with HTTP 422.

| Symptom | What to check |
| --- | --- |
| API exits at startup | Confirm that `backend/.env` contains both variables and that the command runs from the repository root. |
| Model fails to load | Check the artifact path and scikit-learn compatibility with the environment used for training. |
| Login works but submission appears incomplete | Check the save and prediction requests separately. A successful save may already have created a record. Check history before resubmitting. |
| Recommendation tests fail during collection | The [Module 5 tests](backend/tests/test_recommendations_module5.py) import a recommendations router and Module 4 dependencies that are absent from this branch. |

## Contributing

Team 5 develops features on separate branches. Include the affected module, setup changes, test results and screenshots of visible changes in pull requests. Use fictional examples in screenshots and exclude secrets, generated builds and patient records.

[Contributors](https://github.com/springboardmentor4132x/Med-Assist--Team5/graphs/contributors) · [Issues](https://github.com/springboardmentor4132x/Med-Assist--Team5/issues) · [Pull requests](https://github.com/springboardmentor4132x/Med-Assist--Team5/pulls)
