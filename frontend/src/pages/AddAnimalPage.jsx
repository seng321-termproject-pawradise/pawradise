import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import api from '../api/client'

export default function AddAnimalPage() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    name: '',
    species: 'Dog',
    breed: '',
    ageYears: 0,
    gender: 'Female',
    description: '',
    imageUrlsText: '',
  })
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleChange = (e) => {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    const imageUrls = form.imageUrlsText
      .split('\n')
      .map((u) => u.trim())
      .filter(Boolean)

    if (imageUrls.length === 0) {
      setError('Please provide at least one valid HTTP/HTTPS image URL.')
      return
    }

    setSubmitting(true)
    try {
      await api.post('/animals', {
        name: form.name.trim(),
        species: form.species.trim(),
        breed: form.breed.trim() || 'Mixed',
        ageYears: Number(form.ageYears),
        gender: form.gender,
        description: form.description.trim() || null,
        imageUrls,
      })
      navigate('/shelter/animals')
    } catch (err) {
      const msg =
        err?.response?.data?.detail?.message ||
        err?.response?.data?.message ||
        'Failed to create animal listing.'
      setError(msg)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div style={{ maxWidth: '600px', margin: '0 auto', padding: '1.5rem' }}>
      <h1>Add Animal Listing</h1>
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
      <form onSubmit={handleSubmit} style={{ display: 'grid', gap: '1rem' }}>
        <label>
          Name *
          <input
            name="name"
            value={form.name}
            onChange={handleChange}
            required
            maxLength={100}
            style={{ width: '100%', padding: '0.5rem' }}
          />
        </label>
        <label>
          Species *
          <input
            name="species"
            value={form.species}
            onChange={handleChange}
            required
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
          Age (Years) *
          <input
            type="number"
            name="ageYears"
            value={form.ageYears}
            onChange={handleChange}
            min={0}
            required
            style={{ width: '100%', padding: '0.5rem' }}
          />
        </label>
        <label>
          Gender
          <select
            name="gender"
            value={form.gender}
            onChange={handleChange}
            style={{ width: '100%', padding: '0.5rem' }}
          >
            <option value="Female">Female</option>
            <option value="Male">Male</option>
            <option value="Unknown">Unknown</option>
          </select>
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
        <label>
          Image URLs (one HTTP/HTTPS URL per line) *
          <textarea
            name="imageUrlsText"
            value={form.imageUrlsText}
            onChange={handleChange}
            rows={3}
            required
            placeholder="https://images.example.com/pamuk-1.jpg"
            style={{ width: '100%', padding: '0.5rem' }}
          />
        </label>
        <button type="submit" disabled={submitting} style={{ padding: '0.75rem' }}>
          {submitting ? 'Creating...' : 'Create Animal Listing'}
        </button>
      </form>
    </div>
  )
}
