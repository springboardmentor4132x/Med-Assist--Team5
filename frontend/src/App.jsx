
import { useState } from 'react'

import {
  predictExpandedDiseases,
  getPatients,
  savePatient,
  logoutUser,
  createRiskAssessment,
  generateRecommendationBundle,
  createHealthReport,
  requestAutomaticDoctorAssignment,
  correlatePatientSymptoms
} from './services/api'

import './App.css'

import Auth from './components/Auth'
import PatientResults from './components/PatientResults'
import PatientReportHistory from './components/PatientReportHistory'
import PatientProfile from './components/PatientProfile'
import AdminDashboard from './pages/AdminDashboard'
import DoctorDashboard from './pages/DoctorDashboard'
import ClinicDashboard from './pages/ClinicDashboard'


function App() {
  // --------------------------------------------------
  // 1. APPLICATION STATE
  // --------------------------------------------------

  const [user, setUser] = useState(null)
  const [token, setToken] = useState(null)
  const [adminPage, setAdminPage] = useState('Dashboard')

  const [form, setForm] = useState({
    age: '',
    gender: '',
    symptoms: [],
    duration_days: '1',
    blood_pressure: 'Normal',
    cholesterol_level: 'Normal',
    additional_notes: ''
  })

  // Module 2 symptom search state
  const [symptomSearch, setSymptomSearch] = useState('')

  const [prediction, setPrediction] = useState(null)
  const [predictionError, setPredictionError] = useState('')
  const [doctorAssignment, setDoctorAssignment] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [patients, setPatients] = useState([])

  const [riskAssessment, setRiskAssessment] = useState(null)
  const [riskAssessmentError, setRiskAssessmentError] = useState('')
  // Module 2 - Symptom Correlation and Medical History
  const [symptomCorrelation, setSymptomCorrelation] = useState(null)
  const [symptomCorrelationError, setSymptomCorrelationError] = useState('')

  const [module5Recommendations, setModule5Recommendations] = useState(null)
  const [module5Error, setModule5Error] = useState('')

  const [healthReport, setHealthReport] = useState(null)
  const [healthReportError, setHealthReportError] = useState('')

  const [submittedPatient, setSubmittedPatient] = useState(null)

  const [showPatientResults, setShowPatientResults] = useState(false)
  const [showReportHistory, setShowReportHistory] = useState(false)
  const [showProfile, setShowProfile] = useState(false)


  // --------------------------------------------------
  // 2. SUPPORTED SYMPTOMS
  // --------------------------------------------------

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

  // Filter symptoms without changing the selected symptoms.
  const filteredSymptomOptions = symptomOptions.filter((symptom) =>
    symptom.toLowerCase().includes(symptomSearch.trim().toLowerCase())
  )


  // --------------------------------------------------
  // 3. FRONTEND SYMPTOM VALIDATION
  // --------------------------------------------------

  const validateSymptoms = (symptoms) => {
    if (!Array.isArray(symptoms) || symptoms.length === 0) {
      return 'Please select at least one symptom.'
    }

    const normalizedSymptoms = symptoms.map((symptom) =>
      typeof symptom === 'string'
        ? symptom.trim().toLowerCase()
        : ''
    )

    if (normalizedSymptoms.some((symptom) => !symptom)) {
      return 'Symptom names cannot be blank.'
    }

    if (new Set(normalizedSymptoms).size !== normalizedSymptoms.length) {
      return 'Duplicate symptoms are not allowed.'
    }

    const unsupportedSymptoms = normalizedSymptoms.filter(
      (symptom) => !symptomOptions.includes(symptom)
    )

    if (unsupportedSymptoms.length > 0) {
      return `Unsupported symptoms: ${unsupportedSymptoms.join(', ')}`
    }

    return null
  }


  // --------------------------------------------------
  // 4. LOGOUT
  // --------------------------------------------------

  const handleLogout = async () => {
    try {
      if (token) {
        await logoutUser(token)
      }
    } catch (logoutError) {
      console.error('Logout API Error:', logoutError)
    } finally {
      setUser(null)
      setToken(null)
      setPatients([])
      setPrediction(null)
      setPredictionError('')
      setError('')
      setRiskAssessment(null)
      setDoctorAssignment(null)
      setRiskAssessmentError('')
      setSymptomCorrelation(null)
      setSymptomCorrelationError('')
      setModule5Recommendations(null)
      setModule5Error('')
      setHealthReport(null)
      setHealthReportError('')
      setSubmittedPatient(null)
      setShowPatientResults(false)
      setShowReportHistory(false)
      setShowProfile(false)
      setLoading(false)
      setSymptomSearch('')
    }
  }


  // --------------------------------------------------
  // 5. FORM HANDLERS
  // --------------------------------------------------

  const handleChange = (e) => {
    const { name, value } = e.target

    setForm((previous) => ({
      ...previous,
      [name]: value
    }))
  }


  // Add or remove a symptom without affecting other selections.
  const handleSymptomChange = (symptom) => {
    setForm((previous) => ({
      ...previous,
      symptoms: previous.symptoms.includes(symptom)
        ? previous.symptoms.filter((item) => item !== symptom)
        : [...previous.symptoms, symptom]
    }))
  }


  // --------------------------------------------------
  // 6. COMPLETE PATIENT SUBMISSION WORKFLOW
  // --------------------------------------------------

  const handleSubmit = async (e) => {
    e.preventDefault()

    setPrediction(null)
    setPredictionError('')
    setError('')

    setRiskAssessment(null)
    setRiskAssessmentError('')
        setSymptomCorrelation(null)
    setSymptomCorrelationError('')

    setModule5Recommendations(null)
    setModule5Error('')

    setHealthReport(null)
    setHealthReportError('')

    setDoctorAssignment(null)
    setSubmittedPatient(null)
    setShowPatientResults(false)

    // Validate age.
    const age = Number(form.age)

    if (!Number.isInteger(age) || age < 0 || age > 120) {
      setError('Please enter a valid age between 0 and 120.')
      return
    }

    // Validate duration.
    const duration = Number(form.duration_days)

    if (!Number.isInteger(duration) || duration < 1 || duration > 365) {
      setError('Please enter a valid symptom duration between 1 and 365 days.')
      return
    }

    // Validate selected symptoms.
    const validationError = validateSymptoms(form.symptoms)

    if (validationError) {
      setError(validationError)
      return
    }

    // Prepare patient data.
    const patientData = {
      age,
      gender: form.gender,
      symptoms: form.symptoms.map((symptom) =>
        symptom.trim().toLowerCase()
      ),
      duration_days: duration,
      blood_pressure: form.blood_pressure,
      cholesterol_level: form.cholesterol_level,
      additional_notes: form.additional_notes
    }

    try {
      setLoading(true)

      // ------------------------------------------------
      // STEP 1: SAVE PATIENT SYMPTOMS
      // ------------------------------------------------

      const savedPatient = await savePatient(patientData, token)

      if (!savedPatient?.patient_id) {
        throw new Error(
          'Patient information was not saved correctly. Patient record ID is missing.'
        )
      }

      setSubmittedPatient({
        ...patientData,
        patient_id: savedPatient.patient_id
      })

      console.log(
        'Patient symptoms saved successfully:',
        savedPatient
      )


      // ------------------------------------------------
      // STEP 2: MODULE 4 - RISK ASSESSMENT
      // ------------------------------------------------

      let riskResult = null

      try {
        const assessment = await createRiskAssessment(
          savedPatient.patient_id,
          token
        )

        riskResult = assessment
        setRiskAssessment(assessment)

        console.log(
          'Module 4 Risk Assessment:',
          assessment
        )
      } catch (riskError) {
        console.error(
          'Module 4 Risk Assessment Error:',
          riskError
        )

        setRiskAssessmentError(
          riskError.message ||
          'Risk assessment could not be completed.'
        )
      }

// ------------------------------------------------
// STEP 3: MODULE 2 - SYMPTOM CORRELATION
// ------------------------------------------------

try {
  const correlationResult = await correlatePatientSymptoms(
    savedPatient.patient_id,
    token
  )

  setSymptomCorrelation(correlationResult)

  console.log(
    'Module 2 Symptom Correlation:',
    correlationResult
  )

  console.log(
    'Module 2 Medical History:',
    correlationResult?.medical_history
  )

  console.log(
    'Module 2 Dataset Information:',
    correlationResult?.correlation_analysis?.dataset
  )

} catch (correlationError) {
  console.error(
    'Module 2 Symptom Correlation Error:',
    correlationError
  )

  setSymptomCorrelationError(
    correlationError.message ||
    'Symptom correlation analysis could not be completed.'
  )
}
// ------------------------------------------------
// STEP 4: MODULE 3 - DISEASE PREDICTION
// ------------------------------------------------

let predictionResult = null

try {
  predictionResult = await predictExpandedDiseases(
    patientData,
    token
  )

  setPrediction(predictionResult)

  console.log(
    'Module 3 Disease Prediction:',
    predictionResult
  )

} catch (predictionFailure) {
  console.error(
    'Module 3 Disease Prediction Error:',
    predictionFailure
  )

  setPredictionError(
    predictionFailure.message ||
    'Disease prediction could not be completed.'
  )
}

const predictionPayload = predictionResult || {
  status: 'prediction_unavailable',
  message:
    'Module 3 disease prediction could not be completed. No disease prediction is available.',
  prediction_outcome: 'unavailable',
  confidence_tier: 'unavailable',
  top_predictions: []
}

      // ------------------------------------------------
      // STEP 5: AUTOMATIC DOCTOR ASSIGNMENT
      // ------------------------------------------------

      let assignmentResult = null

      const predictedData =
        predictionResult?.prediction_result || predictionResult

      const predictedDisease =
        predictedData?.prediction ||
        predictedData?.predicted_disease ||
        predictedData?.primary_prediction?.disease

      const predictedCategory =
        predictedData?.category ||
        predictedData?.primary_prediction?.category

      if (!riskResult) {
        assignmentResult = {
          status: 'risk_assessment_required',
          message:
            'Risk assessment could not be completed. Specialist assignment is pending.',
          assignment: null
        }
      } else if (predictedDisease && predictedCategory) {
        try {
          assignmentResult = await requestAutomaticDoctorAssignment(
            savedPatient.patient_id,
            predictedDisease,
            predictedCategory,
            token
          )

          console.log(
            'Automatic Doctor Assignment:',
            assignmentResult
          )
        } catch (assignmentError) {
          console.error(
            'Automatic Doctor Assignment Error:',
            assignmentError
          )

          assignmentResult = {
            status: 'assignment_error',
            message:
              assignmentError.message ||
              'Automatic specialist assignment could not be completed.',
            assignment: null
          }
        }
      } else {
        assignmentResult = {
          status: 'prediction_unavailable',
          message:
            'A disease category was not available, so a specialist could not be selected.',
          assignment: null
        }
      }

      setDoctorAssignment(assignmentResult)


      // ------------------------------------------------
      // STEP 6: MODULE 5 - RECOMMENDATIONS
      // ------------------------------------------------

      let recommendationResult = null

      try {
        recommendationResult = await generateRecommendationBundle(
          {
            ...patientData,
            assessment_id: savedPatient.patient_id
          },
          predictionPayload,
          riskResult,
          token
        )

        setModule5Recommendations(recommendationResult)

        console.log(
          'Module 5 Recommendations:',
          recommendationResult
        )
      } catch (recommendationError) {
        console.error(
          'Module 5 Recommendation Error:',
          recommendationError
        )

        setModule5Error(
          recommendationError.message ||
          'Module 5 recommendations could not be generated.'
        )
      }


      // ------------------------------------------------
      // STEP 7: MODULE 6 - HEALTH REPORT
      // ------------------------------------------------

      try {
        const reportResult = await createHealthReport(
          {
            patient_symptom_id: savedPatient.patient_id,
           prediction: predictionPayload,
            risk_assessment: riskResult,
            recommendations: recommendationResult
          },
          token
        )

        setHealthReport(reportResult)

        console.log(
          'Module 6 Health Report:',
          reportResult
        )
      } catch (reportError) {
        console.error(
          'Module 6 Health Report Error:',
          reportError
        )

        setHealthReportError(
          reportError.message ||
          'Health report could not be saved.'
        )
      }


      // ------------------------------------------------
      // STEP 8: REFRESH PATIENT RECORDS
      // ------------------------------------------------

      try {
        const data = await getPatients(token)
        setPatients(data.patients || [])
      } catch (historyError) {
        console.error(
          'Patient History Refresh Error:',
          historyError
        )
      }

      setShowPatientResults(true)

    } catch (err) {
      console.error(
        'Patient Submission Error:',
        err
      )

      setError(
        err.message ||
        'Unable to process your information. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }


  // --------------------------------------------------
  // 7. AUTHENTICATION PAGE
  // --------------------------------------------------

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
              console.error(
                'Error loading patient records:',
                err.message
              )
            }
          }
        }}
      />
    )
  }


  // --------------------------------------------------
  // 8. ADMIN DASHBOARD
  // --------------------------------------------------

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


  // --------------------------------------------------
  // 9. DOCTOR DASHBOARD
  // --------------------------------------------------

  if (user.role?.toLowerCase() === 'doctor') {
    return (
      <DoctorDashboard
        user={user}
        token={token}
        onLogout={handleLogout}
      />
    )
  }


  // --------------------------------------------------
  // 10. CLINIC DASHBOARD
  // --------------------------------------------------

  if (user.role?.toLowerCase() === 'clinic') {
    return (
      <ClinicDashboard
        user={user}
        token={token}
        onLogout={handleLogout}
      />
    )
  }


  // --------------------------------------------------
  // 11. PATIENT PROFILE
  // --------------------------------------------------

  if (showProfile) {
    return (
      <PatientProfile
        token={token}
        onBack={() => setShowProfile(false)}
        onLogout={handleLogout}
      />
    )
  }


  // --------------------------------------------------
  // 12. PATIENT HEALTH REPORT HISTORY
  // --------------------------------------------------

  if (showReportHistory) {
    return (
      <PatientReportHistory
        token={token}
        onBack={() => setShowReportHistory(false)}
        onLogout={handleLogout}
      />
    )
  }


  // --------------------------------------------------
  // 13. PATIENT RESULTS PAGE
  // --------------------------------------------------

  if (showPatientResults && submittedPatient) {
    return (
      <PatientResults
        patient={submittedPatient}
        prediction={prediction}
         predictionError={predictionError}



         symptomCorrelation={symptomCorrelation}
  symptomCorrelationError={symptomCorrelationError}

        riskAssessment={riskAssessment}
        doctorAssignment={doctorAssignment}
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
          setPredictionError('')
          setRiskAssessment(null)
          setSymptomCorrelation(null)
          setSymptomCorrelationError('')
          setDoctorAssignment(null)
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


  // --------------------------------------------------
  // 14. MAIN PATIENT DASHBOARD
  // --------------------------------------------------

  return (
    <div className="app-container">

      <header className="navbar">

        <div className="brand">
          <span className="brand-icon">✓</span>

          <div>
            <h2>MedAssist AI</h2>
            <p>Intelligent Healthcare Assistant</p>
          </div>
        </div>

        <div className="nav-status">

          <span className="status-dot"></span>
          System Online

          <button
            onClick={() => setShowProfile(true)}
            className="logout-button"
          >
            My Profile
          </button>

          <button
            onClick={() => setShowReportHistory(true)}
            className="logout-button"
          >
            Health Report History
          </button>

          <button
            onClick={handleLogout}
            className="logout-button"
          >
            Logout
          </button>

        </div>
      </header>


      <main className="main-content">

        {/* Welcome Section */}

        <section className="welcome-section">

          <div>
            <p className="eyebrow">
              AI POWERED HEALTHCARE
            </p>

            <h1>
              Your Health, <span>Our Priority.</span>
            </h1>

            <p className="welcome-description">
              Enter patient information and symptoms to receive
              an AI-generated prediction from our demonstration model.
            </p>
          </div>

          <div className="welcome-icon">
            🏥
          </div>

        </section>


        {/* Patient Form and Information */}

        <section className="dashboard-grid">

          <div className="form-card">

            <div className="card-heading">

              <div>
                <h2>Patient Information</h2>
                <p>Enter the details below</p>
              </div>

              <span className="card-icon">
                👤
              </span>

            </div>


            <form onSubmit={handleSubmit}>

              {/* Age and Gender */}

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
                    <option value="">
                      Select gender
                    </option>

                    <option value="Female">
                      Female
                    </option>

                    <option value="Male">
                      Male
                    </option>

                  </select>

                </div>

              </div>


              {/* Module 2 - Symptom Selection and Search */}

              <div className="form-group">

                <label>Symptoms</label>

                <p className="field-hint">
                  Search and select all applicable symptoms
                </p>

                {/* Symptom Search */}

                <input
                  type="text"
                  name="symptom_search"
                  placeholder="Search symptoms..."
                  aria-label="Search symptoms"
                  value={symptomSearch}
                  onChange={(e) => setSymptomSearch(e.target.value)}
                />

                {/* Existing Selected Symptoms */}

                {form.symptoms.length > 0 && (
                  <p className="field-hint">
                    Selected symptoms ({form.symptoms.length}):{' '}
                    {form.symptoms.join(', ')}
                  </p>
                )}

                {/* Filtered Symptom Checkboxes */}

                <div className="symptom-grid">

                  {filteredSymptomOptions.length > 0 ? (

                    filteredSymptomOptions.map((symptom) => (
                      <label
                        className="symptom-option"
                        key={symptom}
                      >

                        <input
                          type="checkbox"
                          checked={form.symptoms.includes(symptom)}
                          onChange={() => handleSymptomChange(symptom)}
                        />

                        <span>
                          {symptom.charAt(0).toUpperCase() +
                            symptom.slice(1)}
                        </span>

                      </label>
                    ))

                  ) : (

                    <p className="field-hint">
                      No matching symptoms found.
                    </p>

                  )}

                </div>

              </div>


              {/* Duration */}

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


              {/* Blood Pressure and Cholesterol */}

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


              {/* Additional Notes */}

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


              {/* Submit */}

              <button
                type="submit"
                className="submit-button"
                disabled={loading}
              >
                {loading
                  ? 'Processing...'
                  : 'Generate Prediction →'}
              </button>

            </form>

          </div>


          {/* Information Column */}

          <aside className="info-column">

            <div className="info-card">

              <span className="info-icon">
                🤖
              </span>

              <h3>AI-Powered Analysis</h3>

              <p>
                The machine learning model processes the submitted
                patient features to generate a prediction.
              </p>

            </div>


            <div className="info-card">

              <span className="info-icon">
                🔒
              </span>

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


        {/* Loading Message */}

        {loading && (
          <div className="result-card">

            <h2>Processing your information...</h2>

            <p>
              Please wait while the assessment and model workflow
              is being completed.
            </p>

          </div>
        )}


        {/* Error Message */}

        {error && (
          <div className="result-card">

            <h2>Something went wrong</h2>

            <p>{error}</p>

          </div>
        )}


        {/* Patient Records */}

        <section className="result-card">

          <h2>My Patient Records</h2>

          {patients.length === 0 ? (
            <p>No patient records available yet.</p>
          ) : (

            patients.map((patient) => (
              <div
                key={patient.id}
                className="patient-record"
              >

                <h3>
                  Patient Record #{patient.id}
                </h3>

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
                  <strong>Duration:</strong>{' '}
                  {patient.duration_days} days
                </p>

                <p>
                  <strong>Blood Pressure:</strong>{' '}
                  {patient.blood_pressure || 'Not available'}
                </p>

                <p>
                  <strong>Cholesterol:</strong>{' '}
                  {patient.cholesterol_level || 'Not available'}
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


        {/* Disease Prediction Results */}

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
                <div
                  key={index}
                  className="prediction-item"
                >

                  <h4>
                    {index + 1}. {item.disease}
                  </h4>

                  <p>
                    <strong>Model score:</strong>{' '}
                    {item.probability_percent}
                  </p>

                  {item.category && (
                    <p>
                      <strong>Category:</strong>{' '}
                      {item.category}
                    </p>
                  )}

                  {item.clinical_reason && (
                    <p>
                      <strong>Reason:</strong>{' '}
                      {item.clinical_reason}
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


        {/* Module 4 - Risk Assessment */}

        {(riskAssessment || riskAssessmentError) && (
          <div className="result-card">

            <h2>Module 4 - Risk Assessment</h2>

            {riskAssessmentError && (
              <p className="medical-notice">
                Risk assessment could not be completed:{' '}
                {riskAssessmentError}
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
                  {riskAssessment.emergency_detected
                    ? 'Yes - warning detected'
                    : 'No warning matched'}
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
  <strong>Risk Score:</strong>{' '}
  {riskAssessment.risk_score != null
    ? `${riskAssessment.risk_score}/100`
    : 'Not calculated'}
</p>

<p>
  <strong>Risk Category:</strong>{' '}
  {riskAssessment.risk_category || 'Not calculated'}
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


        {/* Footer */}

        <footer>
          © 2026 MedAssist AI | Educational Healthcare Project
        </footer>

      </main>

    </div>
  )
}

export default App
