import { useState } from 'react'
import { predictExpandedDiseases, getPatients, savePatient, logoutUser, createRiskAssessment, generateRecommendationBundle, createHealthReport } from './services/api'
import './App.css'
import Auth from './components/Auth'
import PatientResults from './components/PatientResults'
import AdminDashboard from './pages/AdminDashboard'
import DoctorDashboard from './pages/DoctorDashboard'
import ClinicDashboard from './pages/ClinicDashboard'

function App() {
const [user, setUser] = useState(null)
const [token, setToken] = useState(null)
const [adminPage, setAdminPage] = useState('Dashboard')

const handleLogout = async () => {
  try {
    if (token) {
      await logoutUser(token)
    }
  } catch (error) {
    console.error('Logout API Error:', error)
  } finally {
    setUser(null)
    setToken(null)
    setPatients([])
    setPrediction(null)
    setError('')
    setRiskAssessment(null)
    setRiskAssessmentError('')
    setSubmittedPatient(null)
    setShowPatientResults(false)
  }
}

  const [form, setForm] = useState({
    age: '',
    gender: '',
    symptoms: [],
    duration_days: '1',
    blood_pressure: 'Normal',
    cholesterol_level: 'Normal',
    additional_notes: ''
  })
const [prediction, setPrediction] = useState(null)
const [loading, setLoading] = useState(false)
const [error, setError] = useState('')
const [patients, setPatients] = useState([])
const [riskAssessment, setRiskAssessment] = useState(null)
const [riskAssessmentError, setRiskAssessmentError] = useState('')
const [module5Recommendations, setModule5Recommendations] = useState(null)
const [module5Error, setModule5Error] = useState('')
const [healthReport, setHealthReport] = useState(null)
const [healthReportError, setHealthReportError] = useState('')
const [submittedPatient, setSubmittedPatient] = useState(null)
const [showPatientResults, setShowPatientResults] = useState(false)


const symptomOptions = [
  'fever',
  'headache',
  'cough',
  'fatigue',
  'nausea',
  'vomiting',
  'dizziness',
  'chest pain',
  'stomach pain',
  'joint pain',
  'skin rash',
  'weakness',
  'chills',
  'sore throat',
  'runny nose',
  'shortness of breath',
  'back pain',
  'muscle pain',
  'sweating',
  'loss of appetite',
  'blurred vision',
  'swelling',
  'insomnia',
  'anxiety',
  'difficulty breathing'
]
  const validateSymptoms = (symptoms) => {
  if (!Array.isArray(symptoms) || symptoms.length === 0) {
    return 'Please select at least one symptom.';
  }

  const normalizedSymptoms = symptoms.map(
    (symptom) => symptom.trim().toLowerCase()
  );

  if (normalizedSymptoms.some((symptom) => !symptom)) {
    return 'Symptom names cannot be blank.';
  }

  if (new Set(normalizedSymptoms).size !== normalizedSymptoms.length) {
    return 'Duplicate symptoms are not allowed.';
  }

  const unsupportedSymptoms = normalizedSymptoms.filter(
    (symptom) => !symptomOptions.includes(symptom)
  );

  if (unsupportedSymptoms.length > 0) {
    return `Unsupported symptoms: ${unsupportedSymptoms.join(', ')}`;
  }

  return null;
};

  const handleChange = (e) => {
    const { name, value } = e.target

    setForm({
      ...form,
      [name]: value
    })
  }

  const handleSymptomChange = (symptom) => {
    setForm((previous) => ({
      ...previous,
      symptoms: previous.symptoms.includes(symptom)
        ? previous.symptoms.filter((item) => item !== symptom)
        : [...previous.symptoms, symptom]
    }))
  }

 const handleSubmit = async (e) => {
  e.preventDefault()

  setPrediction(null)
  setError('')
  setRiskAssessment(null)
  setRiskAssessmentError('')
  setModule5Recommendations(null)
  setModule5Error('')
  setHealthReport(null)
  setHealthReportError('')
    setSubmittedPatient(null)
    setShowPatientResults(false)
const validationError = validateSymptoms(form.symptoms);

if (validationError) {
  setError(validationError);
  return;
}

  const patientData = {
    age: Number(form.age),
    gender: form.gender,
    symptoms: form.symptoms,
    duration_days: Number(form.duration_days),
    blood_pressure: form.blood_pressure,
    cholesterol_level: form.cholesterol_level,
    additional_notes: form.additional_notes
  }
try {
  setLoading(true)

  // Save patient details and get the saved symptom record ID
  const savedPatient = await savePatient(patientData, token)
  setSubmittedPatient({ ...patientData, patient_id: savedPatient.patient_id })

  // Create Module 4 risk assessment for the saved symptom record
  let riskResult = null
  if (savedPatient?.patient_id) {
    try {
      const assessment = await createRiskAssessment(savedPatient.patient_id, token)
      riskResult = assessment
      setRiskAssessment(assessment)
    } catch (riskError) {
      console.error('Risk Assessment Error:', riskError.message)
      setRiskAssessmentError(riskError.message || 'Risk assessment could not be completed.')
    }
  } else {
    setRiskAssessmentError('The saved symptom record ID was not returned by the server.')
  }

  // Get disease prediction
   const predictionResult = await predictExpandedDiseases(patientData, token)
   setPrediction(predictionResult)

   // Generate the three Module 5 recommendation components.
   let recommendationResult = null
   try {
     recommendationResult = await generateRecommendationBundle(
       { ...patientData, assessment_id: savedPatient?.patient_id },
       predictionResult,
       riskResult,
       token
     )
     setModule5Recommendations(recommendationResult)
   } catch (recommendationError) {
     console.error('Module 5 Recommendation Error:', recommendationError)
     setModule5Error(
       recommendationError.message || 'Module 5 recommendations could not be generated.'
     )
   }

   // Module 6: Save the combined health report.
   if (savedPatient?.patient_id) {
     try {
       const reportResult = await createHealthReport(
         {
           patient_symptom_id: savedPatient.patient_id,
           prediction: predictionResult,
           risk_assessment: riskResult,
           recommendations: recommendationResult
         },
         token
       )
       setHealthReport(reportResult)
     } catch (reportError) {
       console.error('Health Report Error:', reportError)
       setHealthReportError(
         reportError.message || 'Health report could not be saved.'
       )
     }
   }

   setShowPatientResults(true)

  // Refresh patient records
const data = await getPatients(token)
setPatients(data.patients || [])
} catch (err) {
  console.error('Symptom Validation Error:', err.message);
  setError(err.message || 'Please check your symptom details.');
} finally {
  setLoading(false);
}

 }
 if (!user) {
  return (
    <Auth
      onLogin={async (result) => {
        setUser(result.user)
        setToken(result.access_token)

        if (result.user.role?.toLowerCase() === 'patient') {
          try {
            const data = await getPatients(result.access_token)
            setPatients(data.patients || [])
          } catch (err) {
            console.error('Error loading patients:', err.message)
          }
        }
      }}
    />
  )
}
if (user.role?.toLowerCase() === 'admin') {
  return (
    <AdminDashboard
      user={user}
      token={token}
      onLogout={handleLogout}
      activePage={adminPage}
      onNavigate={setAdminPage}
    />
  )
}
if (user.role?.toLowerCase() === 'doctor') {
  return (
    <DoctorDashboard
      user={user}
      token={token}
      onLogout={handleLogout}
    />
  )
}
if (user.role?.toLowerCase() === 'clinic') {
  return (
    <ClinicDashboard
      user={user}
      token={token}
      onLogout={handleLogout}
    />
  )
}
if (showPatientResults && prediction) {
  return (
    <PatientResults
      patient={submittedPatient}
      prediction={prediction}
      riskAssessment={riskAssessment}
      riskAssessmentError={riskAssessmentError}
      recommendations={module5Recommendations}
      recommendationsError={module5Error}
      healthReport={healthReport}
      healthReportError={healthReportError}
      token={token}
      onLogout={handleLogout}
      onBack={() => {
        setShowPatientResults(false)
        setPrediction(null)
        setRiskAssessment(null)
        setRiskAssessmentError('')
        setModule5Recommendations(null)
        setModule5Error('')
  setHealthReport(null)
  setHealthReportError('')
        setSubmittedPatient(null)
      }}
    />
  )
}

  return (
    <div className="app-container">

      <header className="navbar">
        <div className="brand">
          <span className="brand-icon">âœš</span>
          <div>
            <h2>MedAssist AI</h2>
            <p>Intelligent Healthcare Assistant</p>
          </div>
        </div>

        <div className="nav-status">
          <span className="status-dot"></span>
          System Online
           <button onClick={handleLogout} className="logout-button">
    Logout
  </button>
        </div>
      </header>

      <main className="main-content">

        <section className="welcome-section">
          <div>
            <p className="eyebrow">AI POWERED HEALTHCARE</p>
            <h1>Your Health, <span>Our Priority.</span></h1>
            <p className="welcome-description">
              Enter patient information and symptoms to receive
              an AI-generated prediction from our demonstration model.
            </p>
          </div>

          <div className="welcome-icon">ðŸ©º</div>
        </section>

        <section className="dashboard-grid">

          <div className="form-card">
            <div className="card-heading">
              <div>
                <h2>Patient Information</h2>
                <p>Enter the details below</p>
              </div>
              <span className="card-icon">ðŸ‘¤</span>
            </div>

            <form onSubmit={handleSubmit}>

              <div className="form-row">
                <div className="form-group">
                  <label>Patient Age</label>
                  <input
                    type="number"
                    name="age"
                    placeholder="Enter age"
                    min="0"
                    max="120"
                    value={form.age}
                    onChange={handleChange}
                    required
                  />
                </div>

                <div className="form-group">
                  <label>Gender</label>
                  <select
                    name="gender"
                    value={form.gender}
                    onChange={handleChange}
                    required
                  >
                    <option value="">Select gender</option>
                    <option value="Female">Female</option>
                    <option value="Male">Male</option>
                  </select>
                </div>
              </div>

              <div className="form-group">
                <label>Symptoms</label>
                <p className="field-hint">Select all applicable symptoms</p>

                <div className="symptom-grid">
                  {symptomOptions.map((symptom) => (
                    <label className="symptom-option" key={symptom}>
                      <input
                        type="checkbox"
                        checked={form.symptoms.includes(symptom)}
                        onChange={() => handleSymptomChange(symptom)}
                      />
                      <span>
                        {symptom.charAt(0).toUpperCase() + symptom.slice(1)}
                      </span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="form-group">
                <label>Symptom Duration (Days)</label>
                <input
                  type="number"
                  name="duration_days"
                  min="1"
                  max="365"
                  value={form.duration_days}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>Blood Pressure</label>
                  <select
                    name="blood_pressure"
                    value={form.blood_pressure}
                    onChange={handleChange}
                  >
                    <option>Normal</option>
                    <option>Low</option>
                    <option>High</option>
                  </select>
                </div>

                <div className="form-group">
                  <label>Cholesterol</label>
                  <select
                    name="cholesterol_level"
                    value={form.cholesterol_level}
                    onChange={handleChange}
                  >
                    <option>Normal</option>
                    <option>Low</option>
                    <option>High</option>
                  </select>
                </div>
              </div>

              <div className="form-group">
                <label>Additional Notes</label>
                <textarea
                  name="additional_notes"
                  placeholder="Enter any additional information..."
                  value={form.additional_notes}
                  onChange={handleChange}
                  maxLength="500"
                  rows="3"
                />
              </div>

              <button type="submit" className="submit-button">
                Generate Prediction â†’
              </button>

            </form>
          </div>

          <aside className="info-column">

            <div className="info-card">
              <span className="info-icon">ðŸ¤–</span>
              <h3>AI-Powered Analysis</h3>
              <p>
                The machine learning model processes the submitted
                patient features to generate a prediction.
              </p>
            </div>

            <div className="info-card">
              <span className="info-icon">ðŸ”’</span>
              <h3>Patient Information</h3>
              <p>
                Enter accurate information. Avoid including
                unnecessary personal identifiers.
              </p>
            </div>

            <div className="notice-card">
              <h3>Medical Disclaimer</h3>
              <p>
                MedAssist AI is an educational demonstration.
                Predictions are not medical diagnoses or treatment
                recommendations. Always consult a qualified healthcare
                professional.
              </p>
            </div>

          </aside>

        </section>
        {loading && (
          <div className="result-card">
            <h2>Processing your information...</h2>
            <p>Please wait while the model generates a prediction.</p>
          </div>
        )}

        {error && (
          <div className="result-card">
            <h2>Something went wrong</h2>
            <p>{error}</p>
          </div>
        )}
<section className="result-card">
  <h2>My Patient Records</h2>

  {patients.length === 0 ? (
    <p>No patient records available yet.</p>
  ) : (
    patients.map((patient) => (
      <div key={patient.id} className="patient-record">

        <h3>Patient Record #{patient.id}</h3>

        <p>
          <strong>Age:</strong> {patient.age}
        </p>

        <p>
          <strong>Gender:</strong> {patient.gender}
        </p>

        <p>
          <strong>Symptoms:</strong>{' '}
          {Array.isArray(patient.symptoms)
            ? patient.symptoms.join(', ')
            : patient.symptoms}
        </p>

       <p>
  <strong>Duration:</strong> {patient.duration_days} days
</p>

<p>
  <strong>Blood Pressure:</strong> {patient.blood_pressure || 'Not available'}
</p>

<p>
  <strong>Cholesterol:</strong> {patient.cholesterol_level || 'Not available'}
</p>

<p>
  <strong>Additional Notes:</strong>{' '}
  {patient.additional_notes || 'No additional notes'}
</p>

        <hr />

      </div>
    ))
  )}
</section>



{prediction && (
  <div className="result-card">
    <h2>Disease Prediction Results</h2>

    <p>
      <strong>Primary Prediction:</strong>{' '}
      {prediction.prediction_result?.prediction}
    </p>

    <h3>Top 3 Possible Matches</h3>

    {prediction.prediction_result?.top_predictions?.map(
      (item, index) => (
        <div key={index} className="prediction-item">
          <h4>
            {index + 1}. {item.disease}
          </h4>

          <p>
            <strong>Model score:</strong>{' '}
            {item.probability_percent}
          </p>

          {item.category && (
            <p>
              <strong>Category:</strong> {item.category}
            </p>
          )}

          {item.clinical_reason && (
            <p>
              <strong>Reason:</strong> {item.clinical_reason}
            </p>
          )}

          {item.matched_symptoms?.length > 0 && (
            <p>
              <strong>Matched symptoms:</strong>{' '}
              {item.matched_symptoms.join(', ')}
            </p>
          )}
        </div>
      )
    )}

    {prediction.prediction_result?.recommended_action && (
      <p>
        <strong>Recommended action:</strong>{' '}
        {prediction.prediction_result.recommended_action}
      </p>
    )}

    {prediction.notice && (
      <p className="medical-notice">
        {prediction.notice}
      </p>
    )}
  </div>
)}


{(riskAssessment || riskAssessmentError) && (
  <div className="result-card">
    <h2>Module 4 - Risk Assessment</h2>

    {riskAssessmentError && (
      <p className="medical-notice">
        Risk assessment could not be completed: {riskAssessmentError}
      </p>
    )}

    {riskAssessment && (
      <>
        <p>
          <strong>Severity Level:</strong>{' '}
          {riskAssessment.severity_level || 'Not available'}
        </p>

        <p>
          <strong>Symptom Count:</strong>{' '}
          {riskAssessment.symptom_count ?? 'Not available'}
        </p>

        <p>
          <strong>Duration:</strong>{' '}
          {riskAssessment.duration_days ?? 'Not available'} days
        </p>

        <p>
          <strong>Emergency Warning Detected:</strong>{' '}
          {riskAssessment.emergency_detected ? 'Yes - warning detected' : 'No warning matched'}
        </p>

        {riskAssessment.emergency_level && (
          <p>
            <strong>Emergency Level:</strong>{' '}
            {riskAssessment.emergency_level}
          </p>
        )}

        {riskAssessment.matched_symptoms?.length > 0 && (
          <p>
            <strong>Matched Warning Symptoms:</strong>{' '}
            {riskAssessment.matched_symptoms.join(', ')}
          </p>
        )}

        {riskAssessment.emergency_message && (
          <p className="medical-notice">
            {riskAssessment.emergency_message}
          </p>
        )}

        <p>
          <strong>Risk Score and Risk Category:</strong>{' '}
          Pending integration
        </p>

        {riskAssessment.assessment_notice && (
          <p className="medical-notice">
            {riskAssessment.assessment_notice}
          </p>
        )}
      </>
    )}
  </div>
)}
        <footer>
          Â© 2026 MedAssist AI | Educational Healthcare Project
        </footer>

      </main>
    </div>
  )
}

export default App
