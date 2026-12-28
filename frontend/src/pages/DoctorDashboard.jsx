
import { useEffect, useState } from 'react'
import {
  getAssignedDoctorPatients,
  getAssignedPatientDetails,
  downloadHealthReport,
} from '../services/api'
import './DoctorDashboard.css'

function DoctorDashboard({ user, token, onLogout }) {
  const [patients, setPatients] = useState([])
  const [selectedPatient, setSelectedPatient] = useState(null)
  const [loading, setLoading] = useState(true)
  const [detailsLoading, setDetailsLoading] = useState(false)
  const [downloadingReport, setDownloadingReport] = useState(null)
  const [error, setError] = useState('')
  const [downloadError, setDownloadError] = useState('')

  const loadPatients = async () => {
    try {
      setLoading(true)
      setError('')

      const data = await getAssignedDoctorPatients(token)
      setPatients(data.patients || [])
    } catch (err) {
      setError(err.message || 'Unable to load assigned patients.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let cancelled = false

    async function fetchPatients() {
      try {
        const data = await getAssignedDoctorPatients(token)

        if (!cancelled) {
          setPatients(data.patients || [])
          setError('')
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || 'Unable to load assigned patients.')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    fetchPatients()

    return () => {
      cancelled = true
    }
  }, [token])

  const viewPatient = async (patientId) => {
    try {
      setDetailsLoading(true)
      setError('')
      setDownloadError('')
      setSelectedPatient(null)

      const data = await getAssignedPatientDetails(token, patientId)
      setSelectedPatient(data)
    } catch (err) {
      setError(err.message || 'Unable to load patient details.')
    } finally {
      setDetailsLoading(false)
    }
  }

  const handleDownloadReport = async (reportId) => {
    try {
      setDownloadingReport(reportId)
      setDownloadError('')

      const blob = await downloadHealthReport(reportId, token)
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')

      link.href = url
      link.download = `health_report_${reportId}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()

      window.setTimeout(() => {
        window.URL.revokeObjectURL(url)
      }, 1000)
    } catch (err) {
      setDownloadError(err.message || 'Unable to download the health report.')
    } finally {
      setDownloadingReport(null)
    }
  }

  const getPredictionData = (record) => {
    const predictionData = record.prediction || {}
    return predictionData.prediction_result || predictionData
  }

  const getRiskData = (record) => record.risk_assessment || {}
  const getClinicalSummary = (records = []) => {
  return records.reduce(
    (summary, record) => {
      const risk = getRiskData(record)

      const emergencyDetails =
        risk.assessment_details?.emergency_assessment || {}

      const emergencyStatus = [
        risk.emergency_flag,
        risk.emergency_detected,
        emergencyDetails.emergency_detected,
      ].find(value => typeof value === 'boolean') ?? null

      const category = (
        risk.risk_category || ''
      ).toLowerCase()

      summary.total += 1

      if (emergencyStatus === true) {
        summary.emergency += 1
      }

      if (category === 'low') {
        summary.low += 1
      } else if (category === 'moderate') {
        summary.moderate += 1
      } else if (category === 'severe') {
        summary.severe += 1
      }

      return summary
    },
    {
      total: 0,
      emergency: 0,
      low: 0,
      moderate: 0,
      severe: 0,
    }
  )
}

  const formatConfidence = (item) => {
    const value =
      item?.confidence_tier ??
      item?.confidence ??
      item?.raw_model_probability

    if (typeof value === 'number') {
      const percentage = item?.raw_model_probability === value
        ? value * 100
        : value <= 1
          ? value * 100
          : value

      return `${percentage.toFixed(1)}%`
    }

    return value || 'Not available'
  }

  const formatSymptoms = (symptoms) => {
    if (Array.isArray(symptoms)) return symptoms.join(', ')
    if (typeof symptoms === 'string') return symptoms
    return 'Not provided'
  }

    const clinicalSummary = getClinicalSummary(
    selectedPatient?.clinical_records || []
  )

  return (
    <div className="doctor-dashboard">
      <header className="doctor-header">
        <div>
          <h1>MedAssist AI</h1>
          <p>Doctor Clinical Workspace</p>
        </div>

        <button className="doctor-logout" onClick={onLogout}>
          Logout
        </button>
      </header>

      <main className="doctor-main">
        <section className="doctor-welcome">
          <div>
            <h2>Welcome, Dr. {user?.full_name}</h2>
            <p>
              Manage your assigned patients and review their clinical records.
            </p>
          </div>

          <div className="patient-count">
            <strong>{patients.length}</strong>
            <span>Assigned Patients</span>
          </div>
        </section>

        {error && (
          <div className="doctor-error" role="alert">
            {error}
          </div>
        )}

        {downloadError && (
          <div className="doctor-error" role="alert">
            {downloadError}
          </div>
        )}

        <div className="doctor-content">
          <section className="assigned-patients">
            <div className="section-heading">
              <h2>My Assigned Patients</h2>
              <button onClick={loadPatients} disabled={loading}>
                {loading ? 'Loading...' : 'Refresh'}
              </button>
            </div>

            {loading ? (
              <p>Loading assigned patients...</p>
            ) : patients.length === 0 ? (
              <p>No patients have been assigned to you yet.</p>
            ) : (
              patients.map((patient) => (
                <button
                  className="patient-item"
                  key={patient.patient_id}
                  onClick={() => viewPatient(patient.patient_id)}
                >
                  <span>
                    <strong>{patient.full_name}</strong>
                    <small>{patient.email}</small>
                  </span>

                  <span className="record-count">
                    {patient.records_count} records
                  </span>
                </button>
              ))
            )}
          </section>

          <section className="patient-details">
            <h2>Patient Details</h2>

            {detailsLoading ? (
              <p>Loading patient details...</p>
            ) : !selectedPatient ? (
              <p>Select an assigned patient to view their details.</p>
            ) : (
              <>
                <div className="detail-card">
                  <h3>{selectedPatient.patient.full_name}</h3>
                  <p>{selectedPatient.patient.email}</p>
                </div>

                <h3>Patient Profile</h3>

                {selectedPatient.profile ? (
                  <div className="detail-card">
                    <p><strong>Age:</strong> {selectedPatient.profile.age ?? 'Not provided'}</p>
                    <p><strong>Gender:</strong> {selectedPatient.profile.gender || 'Not provided'}</p>
                    <p><strong>Contact:</strong> {selectedPatient.profile.contact_number || 'Not provided'}</p>
                    <p><strong>Address:</strong> {selectedPatient.profile.address || 'Not provided'}</p>
                    <p><strong>Blood Group:</strong> {selectedPatient.profile.blood_group || 'Not provided'}</p>
                    <p><strong>Emergency Contact:</strong> {selectedPatient.profile.emergency_contact || 'Not provided'}</p>
                  </div>
                ) : (
                  <p>Patient profile has not been completed.</p>
                )}
                <div className="clinical-summary-grid">
  <div className="clinical-summary-card">
    <span>Total Clinical Records</span>
    <strong>{clinicalSummary.total}</strong>
  </div>

  <div className="clinical-summary-card">
    <span>Emergency Indicators</span>
    <strong>{clinicalSummary.emergency}</strong>
  </div>

  <div className="clinical-summary-card">
    <span>Low Risk</span>
    <strong>{clinicalSummary.low}</strong>
  </div>

  <div className="clinical-summary-card">
    <span>Moderate Risk</span>
    <strong>{clinicalSummary.moderate}</strong>
  </div>

  <div className="clinical-summary-card">
    <span>Severe Risk</span>
    <strong>{clinicalSummary.severe}</strong>
  </div>
</div>

                <h3>Clinical Records ({selectedPatient.records_count})</h3>

                {(selectedPatient.clinical_records || []).length === 0 ? (
                  <p>No clinical records available.</p>
                ) : (
                  selectedPatient.clinical_records.map((record) => {
                    const prediction = getPredictionData(record)
                    const primary = prediction.primary_prediction || {}
                    const topPredictions = prediction.top_predictions || []
                    const risk = getRiskData(record)
                    const emergencyDetails =
                      risk.assessment_details?.emergency_assessment || {}

                    const emergencyStatus = [
  risk.emergency_flag,
  risk.emergency_detected,
  emergencyDetails.emergency_detected,
].find(value => typeof value === 'boolean') ?? null



                    const predictedDisease =
                      primary.disease ||
                      prediction.predicted_disease ||
                      prediction.prediction ||
                      'Not available'

                    const predictedCategory =
                      primary.category ||
                      prediction.category ||
                      'Not available'

                    return (
                      <div className="clinical-record" key={record.id}>
                        <div className="clinical-record-heading">
                          <h3>Clinical Record #{record.id}</h3>
                          <span>
                            {record.created_at
                              ? new Date(record.created_at).toLocaleString()
                              : 'Date unavailable'}
                          </span>
                        </div>

                        <div className="clinical-record-grid">
                          <p><strong>Age:</strong> {record.age ?? 'Not provided'}</p>
                          <p><strong>Gender:</strong> {record.gender || 'Not provided'}</p>
                          <p><strong>Symptoms:</strong> {formatSymptoms(record.symptoms)}</p>
                          <p><strong>Duration:</strong> {record.duration_days ?? 'Not provided'} days</p>
                          <p><strong>Blood Pressure:</strong> {record.blood_pressure || 'Not provided'}</p>
                          <p><strong>Cholesterol:</strong> {record.cholesterol_level || 'Not provided'}</p>
                        </div>

                        <p><strong>Notes:</strong> {record.additional_notes || 'None'}</p>

                        <div className="clinical-section">
                          <h4>Prediction Results</h4>
                          <p><strong>Primary predicted condition:</strong> {predictedDisease}</p>
                          <p><strong>Category:</strong> {predictedCategory}</p>
                          <p><strong>Confidence:</strong> {formatConfidence(primary)}</p>

                          {topPredictions.length > 0 && (
                            <div className="top-predictions">
                              <strong>Top predicted matches</strong>
                              <ol>
                                {topPredictions.slice(0, 3).map((item, index) => (
                                  <li key={`${record.id}-prediction-${index}`}>
                                    <span>{item.disease || 'Condition unavailable'}</span>
                                    <strong>{formatConfidence(item)}</strong>
                                  </li>
                                ))}
                              </ol>
                            </div>
                          )}

                          <p className="clinical-disclaimer">
                            These are experimental model predictions, not confirmed diagnoses.
                          </p>
                        </div>

                        <div className="clinical-section">
                          <h4>Risk Assessment</h4>
                          <p><strong>Severity:</strong> {risk.severity_level || 'Not available'}</p>
                          <p><strong>Risk Score:</strong> {risk.risk_score ?? 'Not available'}{risk.risk_score != null ? '/100' : ''}</p>
                          <p><strong>Risk Category:</strong> {risk.risk_category || 'Not available'}</p>
                          <p>
                            <strong>Emergency Status:</strong>{' '}
                               <span
                                    className={
                                     emergencyStatus === true
                                      ? 'emergency-status'
                                       : emergencyStatus === false
                                           ? 'normal-status'
                                           : ''
                                         }
                                               >
                         {emergencyStatus === true
                        ? 'Emergency indicators detected'
                         : emergencyStatus === false ? 'No emergency indicators detected' : 'Not assessed'}
                                      </span>
                          </p>
                        </div>

                        <div className="clinical-report-section">
                          <h4>Health Report</h4>

                          {record.health_report?.report_id ? (
                            <>
                              <p>
                                {record.health_report.report_title || 'Health report available'}
                              </p>
                              <button
                                type="button"
                                className="doctor-report-download"
                                onClick={() => handleDownloadReport(record.health_report.report_id)}
                                disabled={downloadingReport === record.health_report.report_id}
                              >
                                {downloadingReport === record.health_report.report_id
                                  ? 'Downloading...'
                                  : 'Download Health Report (PDF)'}
                              </button>
                            </>
                          ) : (
                            <p>No health report is available for this record.</p>
                          )}
                        </div>
                      </div>
                    )
                  })
                )}
              </>
            )}
          </section>
        </div>
      </main>
    </div>
  )
}

export default DoctorDashboard
