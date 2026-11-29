
const API_URL = "http://127.0.0.1:8000";
// Convert backend validation errors into readable messages
const formatApiError = (detail) => {
  if (typeof detail === 'string') {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail
      .map((item) => item.msg || 'Invalid input')
      .join(' ');
  }

  return 'Something went wrong. Please try again.';
};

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
  throw new Error(formatApiError(data.detail));
}

    return data;


  } catch (error) {
    console.error("Prediction API Error:", error);
    throw error;
  }
};


export const predictExpandedDiseases = async (patientData, token) => {
  const response = await fetch(`${API_URL}/predict-diseases`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(patientData),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}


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
  throw new Error(formatApiError(data.detail));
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

// Get patients assigned to the logged-in doctor
export const getAssignedDoctorPatients = async (token) => {
  const response = await fetch(`${API_URL}/doctor/patients`, {
    method: 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}

// Get details of one assigned patient
export const getAssignedPatientDetails = async (token, patientId) => {
  const response = await fetch(
    `${API_URL}/doctor/patients/${patientId}`,
    {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}

// Module 4: Emergency Case Identification APIs
export const identifyEmergencySymptoms = async (
  symptoms,
  token = null,
  patientSymptomId = null
) => {
  const headers = {
    'Content-Type': 'application/json',
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const payload = { symptoms }
  if (patientSymptomId !== null && patientSymptomId !== undefined) {
    payload.patient_symptom_id = patientSymptomId
  }

  const response = await fetch(`${API_URL}/api/emergency/identify`, {
    method: 'POST',
    headers,
    body: JSON.stringify(payload),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}

export const getEmergencyRules = async () => {
  const response = await fetch(`${API_URL}/api/emergency/rules`, {
    method: 'GET',
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}

export const getEmergencyHistory = async (token) => {
  const response = await fetch(`${API_URL}/api/emergency/history?limit=5`, {
    method: 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}

// Module 5 (Component 2): Preventive Care Suggestions APIs
export const generatePreventiveCare = async (payload, token) => {
  const response = await fetch(`${API_URL}/api/preventive-care/generate`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}

export const getPreventiveCareByAssessment = async (assessmentId, token) => {
  const response = await fetch(
    `${API_URL}/api/preventive-care/${assessmentId}`,
    {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}
