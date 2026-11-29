
const API_URL = "http://127.0.0.1:8000";

export const predictPatient = async (patientData) => {
  try {
    const response = await fetch(`${API_URL}/predict`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(patientData),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Prediction failed");
    }

    return data;

  } catch (error) {
    console.error("Prediction API Error:", error);
    throw error;
  }
};
export const getPatients = async (token) => {
  const response = await fetch(
    `${API_URL}/patients`,
    {
      method: 'GET',
      headers: {
        'Authorization': `Bearer ${token}`
      }
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to fetch patients')
  }

  return data
}
export const savePatient = async (patientData, token) => {
  const response = await fetch(`${API_URL}/symptoms`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    },
    body: JSON.stringify(patientData)
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to save patient')
  }

  return data
}

export const logoutUser = async (token) => {
  const response = await fetch(`${API_URL}/auth/logout`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`
    }
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Logout failed')
  }

  return data
}

const extractFastApiError = (data, fallbackMessage) => {
  if (!data) return fallbackMessage
  if (typeof data.detail === 'string') return data.detail
  if (Array.isArray(data.detail)) {
    const messages = data.detail.map((item) => item.msg || JSON.stringify(item))
    return messages.join(' ')
  }
  return fallbackMessage
}

export const identifyEmergencySymptoms = async (
  symptoms,
  token = null,
  patientSymptomId = null
) => {
  const headers = {
    'Content-Type': 'application/json'
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const payload = { symptoms }
  if (patientSymptomId !== null && patientSymptomId !== undefined) {
    payload.patient_symptom_id = patientSymptomId
  }

  const response = await fetch(`${API_URL}/api/emergency/identify`, {
    method: 'POST',
    headers,
    body: JSON.stringify(payload)
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(
      extractFastApiError(data, 'Failed to evaluate emergency symptoms.')
    )
  }

  return data
}

export const getEmergencyRules = async () => {
  const response = await fetch(`${API_URL}/api/emergency/rules`, {
    method: 'GET'
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(
      extractFastApiError(data, 'Failed to load documented emergency rules.')
    )
  }

  return data
}

export const getEmergencyHistory = async (token) => {
  const response = await fetch(`${API_URL}/api/emergency/history?limit=5`, {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`
    }
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(
      extractFastApiError(data, 'Failed to load emergency screening history.')
    )
  }

  return data
}
