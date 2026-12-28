
import { useCallback, useEffect, useState } from 'react'
import { adminService } from '../services/adminService'

export default function AdminPatients({ token }) {
  const [patients, setPatients] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [search, setSearch] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [saving, setSaving] = useState(false)

  // Pagination
  const [page, setPage] = useState(1)
  const [totalPatients, setTotalPatients] = useState(0)
  const [totalPages, setTotalPages] = useState(1)

  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    password: '',
  })

  // Load patients with server-side search and pagination
  const loadPatients = useCallback(async (showLoading = false) => {
    try {
      if (showLoading) {
        setLoading(true)
      }

      setError('')

      const data = await adminService.getPatients(token, {
        page,
        limit: 10,
        search: search.trim(),
      })

      setPatients(data.items || [])
      setTotalPatients(data.total || 0)
      setTotalPages(data.total_pages || 1)
    } catch (err) {
      setError(err.message || 'Unable to load patients.')
    } finally {
      setLoading(false)
    }
  }, [token, page, search])

  // Automatically reload when page or search changes
  useEffect(() => {
    const timer = setTimeout(() => {
      loadPatients(true)
    }, 300)

    return () => clearTimeout(timer)
  }, [loadPatients])

  function handleInputChange(event) {
    const { name, value } = event.target

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }))
  }

  // Create patient
  async function handleAddPatient(event) {
    event.preventDefault()

    try {
      setSaving(true)
      setError('')
      setSuccess('')

      await adminService.createUser(token, {
        ...formData,
        role: 'patient',
      })

      setSuccess('Patient account created successfully!')

      setFormData({
        full_name: '',
        email: '',
        password: '',
      })

      setShowForm(false)

      // Show the newest patient on the first page
      setSearch('')
      setPage(1)

      // Reload after creation
      const data = await adminService.getPatients(token, {
        page: 1,
        limit: 10,
      })

      setPatients(data.items || [])
      setTotalPatients(data.total || 0)
      setTotalPages(data.total_pages || 1)
    } catch (err) {
      setError(err.message || 'Unable to create patient.')
    } finally {
      setSaving(false)
    }
  }

  // Activate / Deactivate patient
  async function handleTogglePatientStatus(patient) {
    const nextStatus = !patient.is_active
    const action = nextStatus ? 'activate' : 'deactivate'

    const confirmed = window.confirm(
      `Are you sure you want to ${action} ${patient.full_name}'s account? Patient records and history will be preserved.`
    )

    if (!confirmed) return

    try {
      setError('')
      setSuccess('')

      await adminService.updateUserStatus(
        token,
        patient.id,
        nextStatus
      )

      setSuccess(
        `${patient.full_name}'s account ${
          nextStatus ? 'activated' : 'deactivated'
        } successfully.`
      )

      await loadPatients()
    } catch (err) {
      setError(err.message || `Unable to ${action} patient.`)
    }
  }

  // Refresh current page
  async function handleRefresh() {
    await loadPatients(true)
  }

  return (
    <section className="card">
      <h1 className="page-title">Manage Patients</h1>

      <p className="page-subtitle">
        View, add and manage registered patients.
      </p>

      <button
        className="btn btn-primary"
        onClick={() => {
          setShowForm(!showForm)
          setError('')
          setSuccess('')
        }}
      >
        {showForm ? 'Cancel' : '+ Add Patient'}
      </button>

      {/* Add Patient Form */}
      {showForm && (
        <form onSubmit={handleAddPatient} className="admin-form">
          <h3>Add New Patient</h3>

          <input
            type="text"
            name="full_name"
            placeholder="Full name"
            value={formData.full_name}
            onChange={handleInputChange}
            minLength={2}
            maxLength={100}
            required
          />

          <input
            type="email"
            name="email"
            placeholder="Email address"
            value={formData.email}
            onChange={handleInputChange}
            required
          />

          <input
            type="password"
            name="password"
            placeholder="Password (minimum 8 characters)"
            value={formData.password}
            onChange={handleInputChange}
            minLength={8}
            maxLength={128}
            required
          />

          <button
            type="submit"
            className="btn btn-primary"
            disabled={saving}
          >
            {saving ? 'Creating...' : 'Create Patient'}
          </button>
        </form>
      )}

      {/* Success and Error Messages */}
      {success && (
        <p className="alert alert-success">{success}</p>
      )}

      {error && (
        <p className="alert alert-error">{error}</p>
      )}

      {/* Search */}
      <input
        type="text"
        className="admin-search"
        placeholder="Search by name, email or ID..."
        value={search}
        onChange={(event) => {
          setSearch(event.target.value)
          setPage(1)
        }}
      />

      {/* Refresh */}
      <button
        className="btn btn-secondary"
        onClick={handleRefresh}
        disabled={loading}
      >
        {loading ? 'Refreshing...' : 'Refresh Patients'}
      </button>

      {loading ? (
        <p>Loading patients...</p>
      ) : (
        <>
          {/* Patient Count */}
          <p>
            Total patients: <strong>{totalPatients}</strong>
          </p>

          {/* Patient Table */}
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Status</th>
                  <th>Registered On</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {patients.map((patient) => (
                  <tr key={patient.id}>
                    <td>{patient.id}</td>

                    <td>
                      {patient.full_name || 'Not recorded'}
                    </td>

                    <td>
                      {patient.email || 'Not recorded'}
                    </td>

                    <td>
                      {patient.is_active ? 'Active' : 'Inactive'}
                    </td>

                    <td>
                      {patient.created_at
                        ? new Date(
                            patient.created_at
                          ).toLocaleDateString()
                        : 'Not recorded'}
                    </td>

                    <td>
                      <button
                        className={
                          patient.is_active
                            ? 'btn btn-danger'
                            : 'btn btn-primary'
                        }
                        onClick={() =>
                          handleTogglePatientStatus(patient)
                        }
                      >
                        {patient.is_active
                          ? 'Deactivate'
                          : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))}

                {patients.length === 0 && (
                  <tr>
                    <td colSpan="6">
                      No patients found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="admin-pagination">
            <button
              className="btn btn-secondary"
              disabled={page <= 1 || loading}
              onClick={() => setPage((previous) => previous - 1)}
            >
              Previous
            </button>

            <span>
              Page {page} of {totalPages}
            </span>

            <button
              className="btn btn-secondary"
              disabled={page >= totalPages || loading}
              onClick={() => setPage((previous) => previous + 1)}
            >
              Next
            </button>
          </div>
        </>
      )}
    </section>
  )
}
