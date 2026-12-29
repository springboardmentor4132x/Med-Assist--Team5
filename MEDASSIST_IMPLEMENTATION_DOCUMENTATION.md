# MedAssist AI — Implementation Documentation



## 1. Project Overview



**Project Title:** AI-Powered Medical Symptom Analysis and Disease Prediction Intelligence Platform



MedAssist AI is a web-based healthcare decision-support application designed to collect patient symptoms, analyze potential health conditions, assess risk, identify emergency indicators, provide healthcare recommendations, and generate downloadable health reports.



The application supports separate patient, doctor, clinic, and administrator workflows.



**Important:** MedAssist AI is an educational decision-support project. It does not replace professional medical diagnosis, clinical examination, or emergency medical services.



## 2. Technology Stack



| Layer | Technologies |

|---|---|

| Frontend | React 19.3.1, Vite 8.3.6, JavaScript, CSS |

| Charts | Chart.js 4.6.3, react-chartjs-2 |

| Backend | Python, FastAPI 0.162.0 |

| Database | PostgreSQL, SQLAlchemy 2.1.8 |

| Authentication | JWT, password hashing, role-based access |

| Machine Learning | scikit-learn, pandas, NumPy, joblib |

| PDF Reports | ReportLab |

| Deployment | Docker, Docker Compose |



## 3. System Architecture



The application follows a frontend-backend-database architecture.



1\. The React frontend provides interfaces for patients, doctors, clinics, and administrators.

2\. The FastAPI backend exposes REST API endpoints for authentication, patient processing, prediction, risk assessment, recommendations, and reporting.

3\. SQLAlchemy connects the backend to PostgreSQL.

4\. The machine-learning services process symptom and patient information.

5\. Docker Compose provides separate backend and frontend containers.



### Main Project Directories



\- `backend/` — Main FastAPI application, database models, API routes, services, and tests.

\- `frontend/` — React application, pages, components, styles, and API services.

\- `module4/` — Emergency identification and risk assessment implementations.

\- `module5/` — Preventive-care recommendation implementation.

\- `ml\_models/` — Trained model files and model evaluation artifacts.

\- `dataset/` — Dataset resources and documentation.

\- `docker-compose.yml` — Container configuration.



## 4. Functional Module Implementation



### Module 1 — User Authentication and Role Management



Implemented functionality includes:



\- User registration and login.

\- JWT-based authentication.

\- Logout and token revocation.

\- Role-based access for patients, doctors, clinics, and administrators.

\- User profile management.

\- Administrative user and role management.



Main implementation locations:



\- `backend/routes/auth.py`

\- `backend/services/security.py`

\- `backend/app/api/endpoints/profile.py`

\- `backend/database/models.py`

\- `backend/routes/admin.py`



### Module 2 — Symptom Analysis and Medical History Correlation



The application collects patient symptoms and processes symptom information through the symptom-analysis service.



Implemented functionality includes:



\- Patient symptom submission.

\- Symptom analysis and correlation.

\- Medical-history-related correlation information.

\- Dataset-based symptom feature processing.

\- Integration with the patient assessment workflow.



Main implementation locations:



\- `backend/services/symptom\_analyzer.py`

\- `backend/services/symptom\_correlation.py`

\- `backend/routes/symptom\_analysis.py`



The expanded symptom-disease dataset used in the project contains 1,320 records and 24 symptom features.



### Module 3 — Machine Learning Disease Prediction



The expanded disease prediction service analyzes patient symptoms and available patient information to produce potential disease predictions.



Implemented functionality includes:



\- Symptom feature processing.

\- Disease prediction using the expanded machine-learning model.

\- Multiple prediction results.

\- Prediction explanations and supporting knowledge information.

\- Integration with the patient results interface.



Main implementation locations:



\- `backend/services/expanded\_predict.py`

\- `backend/services/expanded\_disease\_knowledge.py`

\- `ml\_models/expanded\_disease\_model.pkl`

\- `frontend/src/components/PatientResults.jsx`



#### Model Evaluation



A separate evaluation experiment was conducted using the expanded symptom-disease dataset.



The evaluation used a stratified 80/20 split, with 1,056 training records and 264 test records.



| Metric | Evaluation Result |

|---|---:|

| Top-1 Accuracy | 77.27% |

| Top-3 Accuracy | 94.32% |

| Top-5 Accuracy | 97.35% |

| Macro Precision | 78.68% |

| Macro Recall | 77.27% |

| Macro F1-score | 76.54% |



The evaluation experiment used a separate evaluation model. These metrics must not be interpreted as verified performance measurements of the active application model.



The dataset-based evaluation is not equivalent to clinical validation. Prediction scores must not be interpreted as calibrated medical probabilities.



Evaluation artifacts include:



\- `MODULE3\_MODEL\_EVALUATION.md`

\- `ml\_models/expanded\_disease\_evaluation\_report.json`

\- `ml\_models/expanded\_disease\_confusion\_matrix.csv`

\- `backend/services/evaluate\_expanded\_model.py`



### Module 4 — Emergency Case Identification and Risk Assessment



This module evaluates patient information to identify emergency indicators and assess risk.



Implemented functionality includes:



\- Emergency rule identification.

\- Severity assessment.

\- Risk scoring and categorization.

\- Emergency-priority handling.

\- Integration with patient results and doctor assignment.



Main implementation locations:



\- `module4/emergency\_case\_identification/`

\- `module4/risk\_assessment\_integration/`

\- `backend/services/severity\_evaluator.py`

\- `backend/main.py`



The application displays emergency warnings when configured emergency rules identify concerning symptom combinations.



Emergency warnings should never be treated as a substitute for immediate professional medical care.



### Module 5 — Healthcare Recommendations and Preventive Care



This module provides educational healthcare, preventive-care, and lifestyle recommendations.



Implemented functionality includes:



\- Recommendation generation.

\- Preventive-care knowledge-base integration.

\- Lifestyle advice generation.

\- Emergency-priority handling.

\- Integration with the patient assessment workflow.



Main implementation locations:



\- `backend/routes/recommendations.py`

\- `backend/app/modules/recommendation/lifestyle\_advice/`

\- `module5/preventive\_care\_suggestions/`



Recommendations are educational and do not constitute prescriptions or individualized medical treatment.



### Module 6 — Health Report Generation and Management



The application generates downloadable PDF health reports containing relevant patient assessment information.



Implemented functionality includes:



\- Health report creation.

\- Report retrieval.

\- PDF generation and download.

\- Patient report history.

\- Access-controlled report retrieval.



Main implementation locations:



\- `backend/routes/health\_reports.py`

\- `backend/database/models.py`

\- `frontend/src/components/PatientReportHistory.jsx`

\- `frontend/src/components/PatientResults.jsx`



### Module 7 — Administrative Dashboard and Analytics



The administrative interface provides user-management and application analytics functionality.



Implemented analytics endpoints include:



\- Dashboard summary.

\- Disease distribution.

\- Symptom trends.

\- Healthcare insights.

\- System performance.



Main implementation locations:



\- `backend/routes/admin.py`

\- `backend/services/performance\_monitor.py`

\- `frontend/src/components/AdminAnalytics.jsx`

\- `frontend/src/pages/AdminDashboard.jsx`



The analytics interface includes summary information and date-based filtering.



## 5. Database Design



The primary SQLAlchemy database models include:



\- `User`

\- `PatientSymptom`

\- `RevokedToken`

\- `DoctorPatientAssignment`

\- `ClinicalRecordDoctorAssignment`

\- `ClinicDoctorAssignment`

\- `EmergencyAssessment`

\- `RiskAssessment`

\- `RecommendationKnowledgeBase`

\- `PreventiveCareRecord`

\- `HealthReport`



PostgreSQL stores application records and supports the authentication, assessment, assignment, recommendation, and reporting workflows.



Database setup and migration scripts are maintained in `backend/database/`.



## 6. Main Patient Workflow



The patient assessment workflow in the React application follows this general sequence:



1\. Patient enters the required information and selects symptoms.

2\. The application validates the submitted information.

3\. Patient information is saved.

4\. Risk assessment is performed.

5\. Symptom correlation is processed.

6\. Disease prediction is generated.

7\. Automatic doctor assignment is attempted.

8\. Healthcare and preventive-care recommendations are generated.

9\. A health report is created.

10\. Results are displayed to the patient.



The application also provides patient profile and health-report history interfaces.



## 7. Testing and Verification



The following project verification results have been recorded:



| Verification | Result |

|---|---|

| Backend automated test suite | 152 tests passed |

| Frontend production build | Successful |

| Module 4 focused tests | 35 tests passed |

| Expanded model evaluation artifacts | Generated and cross-checked |

| PDF report content verification | Successful |

| Git whitespace checks | Passed |



The backend test suite also produced non-fatal warnings, including a SQLAlchemy datetime deprecation warning.



These results represent the recorded local verification state. They do not establish production-scale reliability, clinical validity, or successful deployment to a public cloud environment.



## 8. Docker Deployment Configuration



Docker Compose defines two application services:



**Backend**

\- Builds using `backend/Dockerfile`.

\- Exposes port `8000`.

\- Loads environment configuration from `backend/.env`.

\- Requires `DATABASE\_URL\_DOCKER` for the Docker database connection.



**Frontend**

\- Builds from the `frontend/` directory.

\- Exposes port `5173` on the host and port `80` inside the container.

\- Depends on the backend service.



The configured local application addresses are:



\- Frontend: `http://localhost:5173`

\- Backend: `http://localhost:8000`



The database must be available and correctly configured before the application can operate.



## 9. Security and Privacy Considerations



The application includes authentication, password hashing, token revocation, and role-based access controls.



Environment variables and database credentials must be configured securely. Secret values must not be committed to a public Git repository.



Patient information is sensitive and should be protected through appropriate authorization, access control, secure deployment, and data-handling practices.



## 10. Current Limitations and Future Improvements



The following areas require additional verification or improvement:



1\. Independent verification of the active prediction model's training provenance and reproducibility.

2\. Evaluation using appropriately sourced, representative clinical data and qualified clinical review.

3\. Calibration and validation of prediction scores before any clinical interpretation.

4\. Further evaluation of API response time, dashboard loading, and concurrent-user performance.

5\. Verification of deployment in the intended production hosting environment.

6\. Continued security, privacy, and usability testing.



The reported dataset evaluation metrics should not be presented as real-world clinical accuracy.



## 11. Conclusion



MedAssist AI integrates symptom analysis, machine-learning-based disease prediction, emergency identification, risk assessment, healthcare recommendations, PDF reporting, and administrative analytics in a role-based web application.



The implementation combines React, FastAPI, PostgreSQL, machine-learning services, and Docker-based deployment configuration.



The project demonstrates an integrated healthcare decision-support prototype. Further clinical validation, deployment verification, and performance testing are necessary before any real-world clinical use.
