
import { useEffect, useState } from 'react'
import {
  getHealthReports,
  getHealthReport,
  downloadHealthReport,
} from '../services/api'
import './PatientReportHistory.css'

function PatientReportHistory({ token, onBack, onLogout }) {
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selectedReport, setSelectedReport] = useState(null)
  const [loadingReport, setLoadingReport] = useState(false)
  const [downloadingId, setDownloadingId] = useState(null)

  // Load the patient's saved reports.
  useEffect(() => {
    let cancelled = false

    const fetchReports = async () => {
      try {
        setLoading(true)
        setError('')

        const data = await getHealthReports(token)

        if (!cancelled) {
          setReports(data.reports || [])
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || 'Unable to load report history.')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    fetchReports()

    return () => {
      cancelled = true
    }
  }, [token])

  // Open a selected report.
  const handleView = async (reportId) => {
    try {
      setLoadingReport(true)
      setError('')

      const data = await getHealthReport(reportId, token)
      setSelectedReport(data)
    } catch (err) {
      setError(err.message || 'Unable to open report.')
    } finally {
      setLoadingReport(false)
    }
  }

  // Download the selected report as PDF.
  const handleDownload = async (reportId) => {
    try {
      setDownloadingId(reportId)
      setError('')

      const blob = await downloadHealthReport(reportId, token)
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')

      link.href = url
      link.download = `MedAssist_Health_Report_${reportId}.pdf`

      document.body.appendChild(link)
      link.click()
      link.remove()

      window.URL.revokeObjectURL(url)
    } catch (err) {
      setError(err.message || 'Unable to download report.')
    } finally {
      setDownloadingId(null)
    }
  }

  // Format the report creation date.
  const formatDate = (value) => {
    if (!value) return 'Date unavailable'

    const date = new Date(value)

    return Number.isNaN(date.getTime())
      ? 'Date unavailable'
      : date.toLocaleString()
  }

  return (
    <main className="report-history-page">
      <header className="report-history-header">
        <div>
          <p className="report-history-eyebrow">MEDASSIST AI</p>
          <h1>Health Report History</h1>
          <p>
            View and download your previously saved health reports.
          </p>
        </div>

        <div className="report-history-actions">
          <button onClick={onBack}>
            Back to Dashboard
          </button>

          <button onClick={onLogout}>
            Logout
          </button>
        </div>
      </header>

      {error && (
        <div className="report-history-error" role="alert">
          {error}
        </div>
      )}

      {loading ? (
        <p className="report-history-message">
          Loading your reports...
        </p>
      ) : (
        <section className="report-history-card">
          <div className="report-history-card-heading">
            <h2>Your Saved Reports</h2>
            <span>{reports.length} report(s)</span>
          </div>

          {reports.length === 0 ? (
            <p className="report-history-message">
              No health reports are available yet.
            </p>
          ) : (
            <div className="report-history-list">
              {reports.map((report) => (
                <article
                  className="report-history-item"
                  key={report.report_id}
                >
                  <div>
                    <h3>
                      {report.report_title || 'Patient Health Report'}
                    </h3>

                    <p>Report ID: {report.report_id}</p>

                    <p>
                      Patient Record: {report.patient_symptom_id}
                    </p>

                    <p>
                      Created: {formatDate(report.created_at)}
                    </p>
                  </div>

                  <div className="report-history-item-actions">
                    <button
                      onClick={() => handleView(report.report_id)}
                      disabled={loadingReport}
                    >
                      View Report
                    </button>

                    <button
                      onClick={() => handleDownload(report.report_id)}
                      disabled={downloadingId === report.report_id}
                    >
                      {downloadingId === report.report_id
                        ? 'Downloading...'
                        : 'Download PDF'}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      )}

      {loadingReport && (
        <p className="report-history-message">
          Opening report...
        </p>
      )}

      {selectedReport && (
        <section className="report-history-detail">
          <div className="report-history-card-heading">
            <h2>
              {selectedReport.report_title || 'Patient Health Report'}
            </h2>

            <button onClick={() => setSelectedReport(null)}>
              Close
            </button>
          </div>

          <p>Report ID: {selectedReport.report_id}</p>

          <p>
            Created: {formatDate(selectedReport.created_at)}
          </p>

          <h3>Patient Information</h3>
          <pre>
            {JSON.stringify(
              selectedReport.report_data?.patient || {},
              null,
              2
            )}
          </pre>

          <h3>Disease Prediction</h3>
          <pre>
            {JSON.stringify(
              selectedReport.report_data?.prediction || {},
              null,
              2
            )}
          </pre>

          <h3>Risk Assessment</h3>
          <pre>
            {JSON.stringify(
              selectedReport.report_data?.risk_assessment || {},
              null,
              2
            )}
          </pre>

          <h3>Recommendations</h3>
          <pre>
            {JSON.stringify(
              selectedReport.report_data?.recommendations || {},
              null,
              2
            )}
          </pre>

          <p className="report-history-disclaimer">
            Educational demonstration only. This report is not a
            medical diagnosis or a substitute for professional
            medical care. Do not delay urgent medical care.
          </p>
        </section>
      )}
    </main>
  )
}

export default PatientReportHistory
