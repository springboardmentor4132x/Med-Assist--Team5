
import { useEffect, useState } from 'react'
import { getMyProfile, updateMyProfile } from '../services/api'
import './PatientProfile.css'

function PatientProfile({ token, onBack, onLogout }) {
  const [profile, setProfile] = useState(null)
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    age: '',
    gender: '',
    contact_number: '',
    address: '',
    blood_group: '',
    emergency_contact: '',
  })

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    const loadProfile = async () => {
      try {
        setLoading(true)
        setError('')

        const data = await getMyProfile(token)
        setProfile(data)

        setForm({
          full_name: data.full_name || '',
          email: data.email || '',
          age: data.age ?? '',
          gender: data.gender || '',
          contact_number: data.contact_number || '',
          address: data.address || '',
          blood_group: data.blood_group || '',
          emergency_contact: data.emergency_contact || '',
        })
      } catch (err) {
        setError(err.message || 'Unable to load your profile.')
      } finally {
        setLoading(false)
      }
    }

    loadProfile()
  }, [token])

  const handleChange = (e) => {
    setForm((previous) => ({
      ...previous,
      [e.target.name]: e.target.value,
    }))
    setSuccess('')
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')

    try {
      setSaving(true)

      const updateData = {
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        age: form.age === '' ? null : Number(form.age),
        gender: form.gender || null,
        contact_number: form.contact_number.trim() || null,
        address: form.address.trim() || null,
        blood_group: form.blood_group || null,
        emergency_contact: form.emergency_contact.trim() || null,
      }

      const updated = await updateMyProfile(updateData, token)

      setProfile(updated)
      setForm({
        full_name: updated.full_name || '',
        email: updated.email || '',
        age: updated.age ?? '',
        gender: updated.gender || '',
        contact_number: updated.contact_number || '',
        address: updated.address || '',
        blood_group: updated.blood_group || '',
        emergency_contact: updated.emergency_contact || '',
      })

      setSuccess('Your profile has been updated successfully.')
    } catch (err) {
      setError(err.message || 'Unable to update your profile.')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="patient-profile-page">
        <p>Loading your profile...</p>
      </div>
    )
  }

  return (
    <div className="patient-profile-page">
      <header className="patient-profile-header">
        <div>
          <h1>My Profile</h1>
          <p>View and manage your personal information.</p>
        </div>

        <div className="patient-profile-actions">
          <button type="button" onClick={onBack}>
            Back to Dashboard
          </button>
          <button type="button" onClick={onLogout}>
            Logout
          </button>
        </div>
      </header>

      {error && (
        <div className="patient-profile-error" role="alert">
          {error}
        </div>
      )}

      {success && (
        <div className="patient-profile-success" role="status">
          {success}
        </div>
      )}

      {profile && (
        <form
          className="patient-profile-form"
          onSubmit={handleSubmit}
        >
          <div className="patient-profile-grid">
            <div className="patient-profile-field">
              <label htmlFor="profile-full-name">Full Name</label>
              <input
                id="profile-full-name"
                name="full_name"
                value={form.full_name}
                onChange={handleChange}
                minLength="2"
                maxLength="100"
                required
              />
            </div>

            <div className="patient-profile-field">
              <label htmlFor="profile-email">Email Address</label>
              <input
                id="profile-email"
                type="email"
                name="email"
                value={form.email}
                onChange={handleChange}
                required
              />
            </div>

            <div className="patient-profile-field">
              <label htmlFor="profile-age">Age</label>
              <input
                id="profile-age"
                type="number"
                name="age"
                min="0"
                max="125"
                value={form.age}
                onChange={handleChange}
              />
            </div>

            <div className="patient-profile-field">
              <label htmlFor="profile-gender">Gender</label>
              <select
                id="profile-gender"
                name="gender"
                value={form.gender}
                onChange={handleChange}
              >
                <option value="">Select gender</option>
                <option value="Male">Male</option>
                <option value="Female">Female</option>
                <option value="Other">Other</option>
                <option value="Prefer not to say">
                  Prefer not to say
                </option>
              </select>
            </div>

            <div className="patient-profile-field">
              <label htmlFor="profile-contact">Contact Number</label>
              <input
                id="profile-contact"
                type="tel"
                name="contact_number"
                value={form.contact_number}
                onChange={handleChange}
                maxLength="25"
              />
            </div>

            <div className="patient-profile-field">
              <label htmlFor="profile-address">Address</label>
              <input
                id="profile-address"
                name="address"
                value={form.address}
                onChange={handleChange}
                maxLength="255"
              />
            </div>

            <div className="patient-profile-field">
              <label htmlFor="profile-blood-group">Blood Group</label>
              <select
                id="profile-blood-group"
                name="blood_group"
                value={form.blood_group}
                onChange={handleChange}
              >
                <option value="">Select blood group</option>
                {['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map(
                  (group) => (
                    <option key={group} value={group}>
                      {group}
                    </option>
                  )
                )}
              </select>
            </div>

            <div className="patient-profile-field">
              <label htmlFor="profile-emergency-contact">
                Emergency Contact
              </label>
              <input
                id="profile-emergency-contact"
                type="tel"
                name="emergency_contact"
                value={form.emergency_contact}
                onChange={handleChange}
                maxLength="25"
              />
            </div>
          </div>

          <button
            type="submit"
            className="patient-profile-save"
            disabled={saving}
          >
            {saving ? 'Saving...' : 'Save Profile'}
          </button>
        </form>
      )}
    </div>
  )
}

export default PatientProfile
