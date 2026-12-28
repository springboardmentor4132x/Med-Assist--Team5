
const API_URL = "";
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


// Module 2: Analyze symptoms and integrate patient medical history
export const correlatePatientSymptoms = async (patientSymptomId, token) => {
  const response = await fetch(
    `${API_URL}/api/symptom-analysis/${patientSymptomId}/correlate`,
    {
      method: 'POST',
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


// Module 4: Create a risk assessment for a saved symptom record
export const createRiskAssessment = async (patientSymptomId, token) => {
  const response = await fetch(`${API_URL}/api/risk/assessment`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      patient_symptom_id: patientSymptomId,
    }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}

// Module 4: Get the logged-in patient's risk assessment history
export const getRiskAssessmentHistory = async (token) => {
  const response = await fetch(`${API_URL}/api/risk/history`, {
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


// Module 5: Generate healthcare, preventive care, and lifestyle recommendations
export const generateRecommendationBundle = async (patient, prediction, riskAssessment, token) => {
  const response = await fetch(`${API_URL}/api/recommendations/generate`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      patient,
      prediction,
      risk_assessment: riskAssessment,
    }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}

// Module 6: Create and save a patient health report
export const createHealthReport = async (reportData, token) => {
  const response = await fetch(`${API_URL}/api/health-reports/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(reportData),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}

// Module 6: Get the logged-in patient's saved health reports
export const getHealthReports = async (token) => {
  const response = await fetch(`${API_URL}/api/health-reports/`, {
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

// Module 6: Get one saved health report
export const getHealthReport = async (reportId, token) => {
  const response = await fetch(
    `${API_URL}/api/health-reports/${reportId}`,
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

// Module 6: Download a saved health report as PDF
export const downloadHealthReport = async (reportId, token) => {
  const response = await fetch(
    `${API_URL}/api/health-reports/${reportId}/download`,
    {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  )

  if (!response.ok) {
    let message = 'Unable to download health report'

    try {
      const data = await response.json()
      message = formatApiError(data.detail)
    } catch {
      // Keep the default download error message.
    }

    throw new Error(message)
  }

  return response.blob()
}

// Automatically assign the logged-in patient to a matching specialist.
export const requestAutomaticDoctorAssignment = async (
  patientSymptomId,
  disease,
  category,
  token
) => {
  const response = await fetch(`${API_URL}/patient/assignments/automatic`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      patient_symptom_id: patientSymptomId,
      disease,
      category,
    }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}
// Module 1: Get the logged-in patient's profile
export const getMyProfile = async (token) => {
  const response = await fetch(`${API_URL}/profile/me`, {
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

// Module 1: Update the logged-in patient's profile
export const updateMyProfile = async (profileData, token) => {
  const response = await fetch(`${API_URL}/profile/me`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(profileData),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(formatApiError(data.detail))
  }

  return data
}