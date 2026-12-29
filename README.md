# MediAssist AI

**Team 5 · Infosys Springboard internship · Module 2 — Symptom selection**

MediAssist AI is an educational project for collecting symptoms and exploring how patient information can support rule-based analysis and machine learning. This branch focuses on the first step. A user can describe a symptom in everyday language, find a matching catalogue entry, and review the full selection before sharing it.

[Quick start](#quick-start) · [Try the demo](#try-the-demo) · [Architecture](#architecture) · [Testing](#testing) · [Backend setup](#backend-setup) · [API reference](#api-reference)

![Five-column symptom catalogue with Fever and Fatigue selected for review](docs/images/symptom-selection.svg)

*Illustration of the desktop catalogue. The 25 labels and icons come from the [symptom data](frontend/src/data/symptomsData.js).*

> [!IMPORTANT]
> The standalone frontend runs without a server. **Review** opens a local preview. It sends no symptoms to the API and creates no patient record. The separate FastAPI service includes authentication, record management, example rules and a binary outcome model. Use fictional data for demonstrations. This project is for education only and cannot diagnose a condition.

## Quick start

Use Git, Node.js and npm. The frontend was tested with Node.js 24.11 and npm 11.6. Choose a new directory for the clone if you already have a local copy.

```bash
git clone --single-branch \
  --branch 'feature/Prateek-Kumar-Symptom-Selection(Frontend)' \
  https://github.com/springboardmentor4132x/Med-Assist--Team5.git
cd Med-Assist--Team5/frontend
npm ci
npm start
```

Open [localhost:3000](http://localhost:3000) or the address printed by the development server. If you already have this branch checked out, run the last two commands from `frontend/`.

The branch uses **React 18**, **Tailwind CSS 3** and **Lucide React**. Its [package scripts](frontend/package.json) use `react-scripts`, even though a Vite configuration file is present.

## Try the demo

| Action | Expected behavior |
| --- | --- |
| Search for `fevr` | Fever appears as a possible spelling match. It stays unselected until you click it. |
| Select Fever, clear the search, then type `tiredness` | The search returns Fatigue. Select it and clear the search again. |
| Switch on **Selected only** | The grid contains Fever and Fatigue. |
| Choose **Clear All**, then **Undo removal** | Both entries return. |
| Open **Review** | The dialog lists both symptoms and explains that nothing was sent or saved. |
| Press Escape or choose **Edit selection** | The dialog closes and both selections remain available. |

### Search and selection behavior

- **Six categories** group the catalogue into General, Respiratory, Digestive, Pain, Skin and Other. Search and category filters work together. Changing filters preserves the selection.
- **Search** ignores case, trims input and collapses repeated spaces. Names and aliases take priority. When there is no direct match, a query of at least four characters can suggest a term one insertion, deletion or substitution away.
- **Selection** uses stable symptom IDs. A second click removes the item. Undo restores the most recent removal or clear action until another selection change.
- **Warning banner** appears when the selection includes Chest Pain, Shortness of Breath or Difficulty Breathing. The catalogue flags trigger the banner directly. It does not calculate a clinical risk score.
- **Responsive layout** displays five cards per row at 1200 CSS pixels and above. Smaller screens use one to four columns. The light or dark theme preference persists in local storage. Symptom selections reset on reload.

## Architecture

The browser holds the selection in React state. The server has its own entry point and can be explored independently through the API documentation.

| Layer | Responsibility | Source |
| --- | --- | --- |
| Application shell | Header, page layout and theme preference | [App.js](frontend/src/App.js) · [ThemeContext.js](frontend/src/context/ThemeContext.js) |
| Selection | State, filters, undo, warnings and review | [SymptomAnalysis.jsx](frontend/src/components/SymptomAnalysis.jsx) |
| Search | Alias lookup, text normalization and spelling suggestions | [symptomSearch.js](frontend/src/components/symptomSearch.js) |
| Controls | Search input, category tabs, cards and removable selections | [SearchAndFilter](frontend/src/components/SearchAndFilter.jsx) · [SymptomCard](frontend/src/components/SymptomCard.jsx) · [SelectedSymptoms](frontend/src/components/SelectedSymptoms.jsx) |
| Review | Preview, optional confirmation, pending state and retry | [ConfirmationModal.jsx](frontend/src/components/ConfirmationModal.jsx) |
| API | FastAPI routes and Pydantic request validation | [main.py](backend/main.py) · [auth.py](backend/routes/auth.py) |
| Persistence | SQLAlchemy models for users, symptom records and revoked tokens | [models.py](backend/database/models.py) |
| Analysis | Demonstration rules and Random Forest inference | [symptom_analyzer.py](backend/services/symptom_analyzer.py) · [predict.py](backend/services/predict.py) |

### Connecting the frontend to the team application

The default application renders `<SymptomAnalysis />`. A parent can enable confirmation by providing an asynchronous callback.

```jsx
<SymptomAnalysis onSubmit={submitSelectedSymptoms} />
```

After confirmation, the callback receives lowercase catalogue names such as `["fever", "fatigue"]`. The parent supplies the remaining patient fields and bearer token. It should return `{ ok: true }` only after the server confirms the save. The dialog blocks repeated confirmation while a request is pending. An exception or missing acknowledgement keeps the selection available for retry.

Two details matter during integration.

1. The save endpoint returns `patient_id` and a message. Adapt that response to the callback contract and reuse the existing save workflow to avoid duplicate records.
2. The API currently allows browser origins on port `5173`. To connect the standalone development server, add its actual origin, typically `http://localhost:3000`, to the approved CORS origins in [backend/main.py](backend/main.py).

See the [Module 2 implementation notes](docs/SYMPTOM_SELECTION.md) for additional integration details.

## Testing

Run these commands from `frontend/` after installing dependencies.

```bash
CI=true npx react-scripts test --watchAll=false --runInBand
npm run build
```

The build writes production files to `frontend/build/`. The two frontend suites contain **14 tests**.

| Suite | Tests | Coverage |
| --- | ---: | --- |
| [Search and selection](frontend/src/components/symptomSearch.test.js) | 10 | Aliases, spelling variations, empty results, explicit selection, filters and undo |
| [Review workflow](frontend/src/components/symptomReview.test.js) | 4 | Preview, cancel, confirmation, duplicate clicks, missing acknowledgement and network failure |

The review tests simulate native dialog methods and use a mock callback. For a browser check, try the demo at 375 px and 1440 px, switch themes, navigate by keyboard and scroll to the last card above the fixed Review bar. API and database behavior require separate testing.

## Backend setup

<details>
<summary>Optional local setup for FastAPI and PostgreSQL</summary>

Use a separate terminal at the repository root. The following macOS/Linux setup assumes Python 3.10 or newer and a running PostgreSQL instance with a dedicated development database. This branch does not pin Python dependencies. The commands below reflect the imports in the source and may require version adjustments for the saved model.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install fastapi uvicorn sqlalchemy psycopg2-binary python-dotenv \
  'pydantic[email]>=2' 'pwdlib[argon2]' PyJWT pandas scikit-learn joblib
```

Create `backend/.env` locally and replace both placeholders. Keep the file out of Git.

```dotenv
DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@localhost:5432/medassist
SECRET_KEY=REPLACE_WITH_A_RANDOM_LOCAL_SECRET
```

Generate a local secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Run the following commands from the repository root so the prediction service can find the model file. Only load model files from a trusted source.

```bash
python -m backend.database.create_tables
python -m uvicorn backend.main:app --reload
```

Open [API docs](http://127.0.0.1:8000/docs) or [health check](http://127.0.0.1:8000/health). The health route returns a static status and does not verify a database write.

</details>

## API reference

| Method and route | Purpose | Bearer token |
| --- | --- | --- |
| `GET /`, `GET /health` | Service information and status | No |
| `POST /auth/register`, `POST /auth/login` | Create an account or obtain an access token | No |
| `POST /auth/logout` | Revoke the current token | Yes |
| `POST /symptoms` | Save a symptom record | Yes |
| `GET /patients` | List the signed-in user's records | Yes |
| `GET`, `PUT`, `DELETE` on `/patients/{patient_id}` | Read, update or delete one record | Yes |
| `POST /analyze-symptoms` | Evaluate example symptom combinations | No |
| `POST /predict` | Return the model's binary outcome label | No |

For example, this request uses fictional data and exercises the rules without saving a record.

```bash
curl -X POST http://127.0.0.1:8000/analyze-symptoms \
  -H 'Content-Type: application/json' \
  -d '{"age":24,"symptoms":["fever","headache"],"duration_days":2}'
```

The response includes `analysis.possible_conditions` and an educational notice. The shared request schema requires an age from 0 to 120, at least one symptom and a duration from 1 to 365 days. The prediction route also checks gender, blood pressure and cholesterol values.

## Model and data

The [training script](backend/services/train_model.py) uses the [cleaned dataset](dataset/cleaned_disease_dataset.csv) with 300 records, including 157 positive and 143 negative outcome labels. It one-hot encodes categorical inputs, uses a stratified 80/20 split and trains a 100-tree Random Forest with random seed 42.

| Model input | Mapping |
| --- | --- |
| Symptom flags | Fever, Cough, Fatigue and Difficulty Breathing |
| Other fields | Age, Gender, Blood Pressure and Cholesterol Level |
| Target | The dataset's `Outcome Variable`, encoded as Positive or Negative |

**The catalogue and the model have different coverage.** The UI offers 25 choices. Only four set model flags. For example, `shortness of breath` and `difficulty breathing` are separate catalogue entries, and only the latter sets the model's Difficulty Breathing flag. The output does not identify a disease.

The training script writes to `ml_models/random_forest_model.pkl`. Running it replaces the local model artifact. Training is unnecessary for the frontend demo.

## Contributors

**Team 5** maintains the shared MediAssist AI project. [Prateek Kumar](https://github.com/prateek-87) developed the **Module 2 symptom selection frontend** on this branch, including the searchable catalogue, selection and undo interactions, responsive layout, review dialog, frontend tests and module documentation.

[Team repository](https://github.com/springboardmentor4132x/Med-Assist--Team5) · [Frontend branch](https://github.com/springboardmentor4132x/Med-Assist--Team5/tree/feature/Prateek-Kumar-Symptom-Selection%28Frontend%29)
