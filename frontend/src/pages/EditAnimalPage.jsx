import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import api from '../api/client'

export default function EditAnimalPage() {
  const { animalId } = useParams()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    name: '',
    species: '',
    breed: '',
    ageYears: '',
    gender: '',
    description: '',
  })
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleChange = (e) => {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  const handleUpdate = async (e) => {
    e.preventDefault()
    setError('')
    const payload = {}
    if (form.name.trim()) payload.name = form.name.trim()
    if (form.species.trim()) payload.species = form.species.trim()
    if (form.breed.trim()) payload.breed = form.breed.trim()
    if (form.ageYears !== '') payload.ageYears = Number(form.ageYears)
    if (form.gender) payload.gender = form.gender
    if (form.description.trim()) payload.description = form.description.trim()

    setSubmitting(true)
    try {
      await api.patch(`/animals/${animalId}`, payload)
      navigate('/shelter/animals')
    } catch (err) {
      setError(
        err?.response?.data?.detail?.message ||
          err?.response?.data?.message ||
          'Failed to update animal listing.'
      )
    } finally {
      setSubmitting(false)
    }
  }

  const handleArchive = async () => {
    setError('')
    setSubmitting(true)
    try {
      await api.post(`/animals/${animalId}/archive`)
      navigate('/shelter/animals')
    } catch (err) {
      setError(
        err?.response?.data?.detail?.message ||
          err?.response?.data?.message ||
          'Failed to archive animal listing.'
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div style={{ maxWidth: '600px', margin: '0 auto', padding: '1.5rem' }}>
      <h1>Edit / Archive Animal Listing #{animalId}</h1>
      {error && (
        <div
          role="alert"
          style={{
            padding: '0.75rem',
            marginBottom: '1rem',
            backgroundColor: '#fee2e2',
            color: '#991b1b',
            borderRadius: '6px',
          }}
        >
          {error}
        </div>
      )}
      <form onSubmit={handleUpdate} style={{ display: 'grid', gap: '1rem' }}>
        <label>
          Name
          <input
            name="name"
            value={form.name}
            onChange={handleChange}
            maxLength={100}
            style={{ width: '100%', padding: '0.5rem' }}
          />
        </label>
        <label>
          Species
          <input
            name="species"
            value={form.species}
            onChange={handleChange}
            maxLength={50}
            style={{ width: '100%', padding: '0.5rem' }}
          />
        </label>
        <label>
          Breed
          <input
            name="breed"
            value={form.breed}
            onChange={handleChange}
            maxLength={100}
            style={{ width: '100%', padding: '0.5rem' }}
          />
        </label>
        <label>
          Age (Years)
          <input
            type="number"
            name="ageYears"
            value={form.ageYears}
            onChange={handleChange}
            min={0}
            style={{ width: '100%', padding: '0.5rem' }}
          />
        </label>
        <label>
          Description
          <textarea
            name="description"
            value={form.description}
            onChange={handleChange}
            rows={3}
            style={{ width: '100%', padding: '0.5rem' }}
          />
        </label>
        <div style={{ display: 'flex', gap: '1rem' }}>
          <button type="submit" disabled={submitting} style={{ padding: '0.75rem', flex: 1 }}>
            {submitting ? 'Saving...' : 'Save Changes'}
          </button>
          <button
            type="button"
            onClick={handleArchive}
            disabled={submitting}
            style={{
              padding: '0.75rem',
              backgroundColor: '#dc2626',
              color: '#fff',
              border: 'none',
            }}
          >
            Archive Listing
          </button>
        </div>
      </form>
    </div>
  )
}
