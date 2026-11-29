import { useEffect, useState } from 'react'
import {
  getEmergencyHistory,
  getEmergencyRules,
  identifyEmergencySymptoms
} from '../../../../frontend/src/services/api'
import EmergencyAlertBanner from './EmergencyAlertBanner'
import './EmergencyCheck.css'

const CORE_EMERGENCY_OPTIONS = [
  'Severe chest pain',
  'Severe difficulty breathing',
  'Loss of consciousness',
  'Sudden facial drooping',
  'Sudden difficulty speaking',
  'Severe uncontrolled bleeding'
]

const GENERAL_SYMPTOM_OPTIONS = [
  'Fever',
  'Cough',
  'Fatigue',
  'Mild headache only'
]

export default function EmergencyCheck({ token }) {
  const [selectedSymptoms, setSelectedSymptoms] = useState([])
  const [customInput, setCustomInput] = useState('')
  const [result, setResult] = useState(null)
  const [validationError, setValidationError] = useState('')
  const [loading, setLoading] = useState(false)
  const [rules, setRules] = useState([])
  const [rulesOpen, setRulesOpen] = useState(false)
  const [history, setHistory] = useState([])

  useEffect(() => {
    let active = true

    const loadReferenceData = async () => {
      try {
        const rulesData = await getEmergencyRules()
        if (active && Array.isArray(rulesData.rules)) {
          setRules(rulesData.rules)
        }
      } catch (err) {
        console.error('Unable to load emergency rules:', err.message)
      }

      if (token) {
        try {
          const historyData = await getEmergencyHistory(token)
          if (active && Array.isArray(historyData)) {
            setHistory(historyData)
          }
        } catch (err) {
          console.error('Unable to load emergency history:', err.message)
        }
      }
    }

    loadReferenceData()
    return () => {
      active = false
    }
  }, [token])

  const toggleSymptom = (label) => {
    setValidationError('')
    setSelectedSymptoms((prev) =>
      prev.includes(label)
        ? prev.filter((item) => item !== label)
        : [...prev, label]
    )
  }

  const handleAddCustomSymptoms = () => {
    setValidationError('')
    const parts = customInput
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean)

    if (parts.length === 0) {
      setValidationError('Please enter a symptom description before adding.')
      return
    }

    setSelectedSymptoms((prev) => {
      const existingLower = new Set(prev.map((s) => s.toLowerCase()))
      const next = [...prev]
      parts.forEach((part) => {
        if (!existingLower.has(part.toLowerCase())) {
          existingLower.add(part.toLowerCase())
          next.push(part)
        }
      })
      return next
    })
    setCustomInput('')
  }

  const handleCustomKeyDown = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault()
      handleAddCustomSymptoms()
    }
  }

  const handleClear = () => {
    setSelectedSymptoms([])
    setCustomInput('')
    setResult(null)
    setValidationError('')
  }

  const handleCheckEmergency = async (e) => {
    e.preventDefault()
    setValidationError('')
    setResult(null)

    const pendingParts = customInput
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean)

    const combined = [...selectedSymptoms]
    const seen = new Set(combined.map((s) => s.toLowerCase()))
    pendingParts.forEach((part) => {
      if (!seen.has(part.toLowerCase())) {
        seen.add(part.toLowerCase())
        combined.push(part)
      }
    })

    if (combined.length === 0) {
      setValidationError(
        'Please select or enter at least one symptom before running emergency identification.'
      )
      return
    }

    try {
      setLoading(true)
      const data = await identifyEmergencySymptoms(combined, token)
      setResult(data)
      if (pendingParts.length > 0) {
        setSelectedSymptoms(combined)
        setCustomInput('')
      }

      if (token) {
        try {
          const updatedHistory = await getEmergencyHistory(token)
          if (Array.isArray(updatedHistory)) {
            setHistory(updatedHistory)
          }
        } catch (histErr) {
          console.error('History refresh failed:', histErr.message)
        }
      }
    } catch (err) {
      setValidationError(err.message || 'Unable to check emergency symptoms.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="main-content">
      <section className="welcome-section emergency-hero">
        <div>
          <p className="eyebrow">MODULE 4 • EMERGENCY CASE IDENTIFICATION</p>
          <h1>
            Urgent Symptom <span>Safety Screening.</span>
          </h1>
          <p className="welcome-description">
            Checks reported symptoms immediately against documented
            life-threatening emergency warning rules—independently of machine
            learning predictions. If you are experiencing a medical emergency,
            contact local emergency services immediately.
          </p>
        </div>

        <div className="welcome-icon" aria-hidden="true">
          🚑
        </div>
      </section>

      {result && <EmergencyAlertBanner result={result} />}

      <section className="dashboard-grid">
        <div className="form-card">
          <div className="card-heading">
            <div>
              <h2>Emergency Symptom Check</h2>
              <p>
                Select warning signs or enter custom symptoms to screen for
                immediate emergency indicators
              </p>
            </div>
            <span className="card-icon" aria-hidden="true">
              🚨
            </span>
          </div>

          <form onSubmit={handleCheckEmergency} noValidate>
            <div className="form-group">
              <label>Critical Warning Symptoms</label>
              <p className="field-hint">
                Select any urgent symptoms currently being experienced
              </p>
              <div className="symptom-grid">
                {CORE_EMERGENCY_OPTIONS.map((symptom) => (
                  <label
                    className={`symptom-option emergency-option ${
                      selectedSymptoms.includes(symptom) ? 'option-selected' : ''
                    }`}
                    key={symptom}
                  >
                    <input
                      type="checkbox"
                      checked={selectedSymptoms.includes(symptom)}
                      onChange={() => toggleSymptom(symptom)}
                    />
                    <span>{symptom}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label>Other Common Symptoms</label>
              <p className="field-hint">
                Optional non-emergency symptoms for screening comparison
              </p>
              <div className="symptom-grid">
                {GENERAL_SYMPTOM_OPTIONS.map((symptom) => (
                  <label
                    className={`symptom-option ${
                      selectedSymptoms.includes(symptom) ? 'option-selected' : ''
                    }`}
                    key={symptom}
                  >
                    <input
                      type="checkbox"
                      checked={selectedSymptoms.includes(symptom)}
                      onChange={() => toggleSymptom(symptom)}
                    />
                    <span>{symptom}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="custom-emergency-symptom">
                Custom Symptom Description
              </label>
              <p className="field-hint">
                Type one or more symptoms separated by commas (e.g., &ldquo;slurred
                speech, chest tightness&rdquo;)
              </p>
              <div className="custom-symptom-row">
                <input
                  id="custom-emergency-symptom"
                  type="text"
                  value={customInput}
                  onChange={(e) => {
                    setCustomInput(e.target.value)
                    if (validationError) setValidationError('')
                  }}
                  onKeyDown={handleCustomKeyDown}
                  placeholder="Enter a symptom..."
                  maxLength={200}
                />
                <button
                  type="button"
                  className="add-symptom-btn"
                  onClick={handleAddCustomSymptoms}
                >
                  + Add
                </button>
              </div>
            </div>

            {selectedSymptoms.length > 0 && (
              <div className="form-group">
                <label>Selected Symptoms ({selectedSymptoms.length})</label>
                <div className="emergency-chip-list">
                  {selectedSymptoms.map((symptom) => (
                    <span key={symptom} className="emergency-chip chip-selected">
                      {symptom}
                      <button
                        type="button"
                        className="chip-remove-btn"
                        aria-label={`Remove ${symptom}`}
                        onClick={() => toggleSymptom(symptom)}
                      >
                        ×
                      </button>
                    </span>
                  ))}
                </div>
              </div>
            )}

            {validationError && (
              <div className="emergency-validation-error" role="alert">
                {validationError}
              </div>
            )}

            <div className="emergency-form-actions">
              <button
                type="submit"
                className="submit-button"
                disabled={loading}
              >
                {loading
                  ? 'Evaluating Emergency Rules...'
                  : 'Check for Emergency Symptoms →'}
              </button>
              <button
                type="button"
                className="clear-emergency-btn"
                onClick={handleClear}
                disabled={loading}
              >
                Clear
              </button>
            </div>
          </form>
        </div>

        <aside className="info-column">
          <div className="emergency-urgent-sidebar-card">
            <h3>🚨 Do Not Delay Urgent Care</h3>
            <p>
              If you or someone nearby has severe chest pain, trouble breathing,
              unresponsiveness, stroke signs, or uncontrolled bleeding, call
              emergency services immediately rather than waiting for online tools.
            </p>
          </div>

          <div className="info-card">
            <span className="info-icon" aria-hidden="true">
              📋
            </span>
            <h3>Rule-Based Safety Screening</h3>
            <p>
              Emergency Case Identification checks symptoms deterministically
              against clinically reviewed warning rules before any ML prediction
              runs. It does not generate risk scores or diagnoses.
            </p>
            <button
              type="button"
              className="rules-toggle-btn"
              onClick={() => setRulesOpen((prev) => !prev)}
            >
              {rulesOpen
                ? 'Hide Documented Rules'
                : `View Documented Rules (${rules.length || 12})`}
            </button>

            {rulesOpen && rules.length > 0 && (
              <ul className="documented-rules-list">
                {rules.map((rule) => (
                  <li key={rule.rule_id}>
                    <strong>{rule.warning_symptom}</strong>{' '}
                    <span className="rule-code">({rule.rule_id})</span>
                    <p>{rule.clinical_rationale}</p>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {history.length > 0 && (
            <div className="info-card">
              <h3>🕒 Recent Checks</h3>
              <ul className="emergency-history-list">
                {history.map((item) => (
                  <li key={item.assessment_id} className="history-item">
                    <div className="history-item-top">
                      <span
                        className={`history-pill ${
                          item.emergency_detected
                            ? 'history-urgent'
                            : 'history-none'
                        }`}
                      >
                        {item.emergency_level}
                      </span>
                      <span className="history-time">
                        #{item.assessment_id} •{' '}
                        {new Date(item.assessed_at).toLocaleString()}
                      </span>
                    </div>
                    <p className="history-symptoms">
                      {item.submitted_symptoms.join(', ')}
                    </p>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="notice-card">
            <h3>⚠️ Medical Disclaimer</h3>
            <p>
              MedAssist AI does not provide confirmed medical diagnoses, prescribe
              medications, or guarantee safety when no emergency rule matches.
              Always consult a qualified healthcare professional.
            </p>
          </div>
        </aside>
      </section>
    </main>
  )
}
