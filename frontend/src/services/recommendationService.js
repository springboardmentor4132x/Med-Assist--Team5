const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

const formatApiError = (detail) => {
  if (typeof detail === 'string') {
    return detail
  }

  if (Array.isArray(detail)) {
    return detail
      .map((item) => item?.msg || 'Invalid input')
      .join(' ')
  }

  return 'Unable to process recommendation request. Please try again.'
}

const buildAuthHeaders = (token, hasJsonBody = false) => {
  const headers = {
    Authorization: `Bearer ${token}`,
  }
  if (hasJsonBody) {
    headers['Content-Type'] = 'application/json'
  }
  return headers
}

/**
 * Generate treatment recommendations using Module 3 and Module 4 assessment data.
 */
export const generateTreatmentRecommendations = async (
  { assessmentId, patientSymptomId, riskAssessmentId, patient, prediction, riskAssessment },
  token
) => {
  const payload = {}
  if (assessmentId != null) payload.assessment_id = Number(assessmentId)
  if (patientSymptomId != null) payload.patient_symptom_id = Number(patientSymptomId)
  if (riskAssessmentId != null) payload.risk_assessment_id = Number(riskAssessmentId)
  if (patient != null) payload.patient = patient
  if (prediction != null) payload.prediction = prediction
  if (riskAssessment != null) payload.risk_assessment = riskAssessment

  const response = await fetch(`${API_URL}/recommendations/generate`, {
    method: 'POST',
    headers: buildAuthHeaders(token, true),
    body: JSON.stringify(payload),
  })

  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }
  return data
}

/**
 * Retrieve stored treatment recommendations for a specific assessment ID.
 */
export const getRecommendationsByAssessment = async (assessmentId, token) => {
  const response = await fetch(`${API_URL}/recommendations/${assessmentId}`, {
    method: 'GET',
    headers: buildAuthHeaders(token),
  })

  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }
  return data
}

/**
 * Retrieve the authenticated user's recommendation history.
 */
export const getRecommendationHistory = async (token, limit = 50) => {
  const response = await fetch(`${API_URL}/recommendations/history?limit=${limit}`, {
    method: 'GET',
    headers: buildAuthHeaders(token),
  })

  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }
  return data
}
