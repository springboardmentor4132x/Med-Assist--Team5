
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

// Module 6: Patient Health Summary & History / Health Reports APIs
export const getHealthSummary = async (token) => {
  const response = await fetch(`${API_URL}/health-reports/summary`, {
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

export const getHealthReportsHistory = async (
  token,
  page = 1,
  pageSize = 10
) => {
  const response = await fetch(
    `${API_URL}/health-reports?page=${page}&page_size=${pageSize}`,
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

export const generateHealthReport = async (payload, token) => {
  const response = await fetch(`${API_URL}/health-reports/generate`, {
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

export const getHealthReportDetail = async (reportId, token) => {
  const response = await fetch(`${API_URL}/health-reports/${reportId}`, {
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

export const downloadHealthReportPdf = async (reportId, token) => {
  const response = await fetch(
    `${API_URL}/health-reports/${reportId}/download`,
    {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  )

  if (!response.ok) {
    let detail = 'Unable to download health report PDF.'
    try {
      const errData = await response.json()
      detail = formatApiError(errData.detail)
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail)
  }

  const blob = await response.blob()
  const objectUrl = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = `medassist_health_report_${reportId}.pdf`
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(objectUrl)
}
