import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { apiRequest } from '../api/client'
import './AnimalForm.css'

const isValidHttpUrl = (url) => /^https?:\/\/.+/i.test(url.trim())

export default function AddAnimalPage() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    name: '',
    species: '',
    breed: '',
    ageYears: '',
    gender: '',
    description: '',
  })
  const [imageUrls, setImageUrls] = useState([''])
  const [urlErrors, setUrlErrors] = useState([])
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleChange = (e) => {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  const handleUrlChange = (index, value) => {
    setImageUrls((prev) => prev.map((item, idx) => (idx === index ? value : item)))
    setUrlErrors((prev) => prev.map((err, idx) => (idx === index ? '' : err)))
  }

  const handleAddUrl = () => {
    setImageUrls((prev) => [...prev, ''])
    setUrlErrors((prev) => [...prev, ''])
  }

  const handleRemoveUrl = (index) => {
    setImageUrls((prev) => prev.filter((_, idx) => idx !== index))
    setUrlErrors((prev) => prev.filter((_, idx) => idx !== index))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    const nextUrlErrors = imageUrls.map((url) => {
      if (!url.trim()) return 'Image URL is required.'
      if (!isValidHttpUrl(url)) return 'URL must start with http:// or https://'
      return ''
    })
    setUrlErrors(nextUrlErrors)

    if (nextUrlErrors.some(Boolean)) {
      return
    }

    const cleanedUrls = imageUrls.map((u) => u.trim()).filter(Boolean)
    if (cleanedUrls.length === 0) {
      setError('Please provide at least one valid HTTP/HTTPS image URL.')
      return
    }

    setSubmitting(true)
    try {
      await apiRequest('/animals', {
        method: 'POST',
        body: {
          name: form.name.trim(),
          species: form.species.trim(),
          breed: form.breed.trim() || 'Mixed',
          ageYears: Number(form.ageYears),
          gender: form.gender || 'Unknown',
          description: form.description.trim() || null,
          imageUrls: cleanedUrls,
        },
      })
      navigate('/shelter/animals')
    } catch (err) {
      setError(err?.message || 'Failed to create animal listing.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="animal-form-page">
      <div className="animal-form-header">
        <div className="animal-form-title-group">
          <h1 className="animal-form-title">Add Animal</h1>
        </div>
      </div>

      {error && (
        <div role="alert" className="animal-alert-error">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className="animal-form-grid">
          <div className="animal-card">
            <h2 className="animal-card-title">Animal Details</h2>
            <div className="animal-fields-two-col">
              <div className="animal-field">
                <label htmlFor="name">Name *</label>
                <input
                  id="name"
                  name="name"
                  className="animal-input"
                  value={form.name}
                  onChange={handleChange}
                  placeholder="Enter name"
                  required
                  maxLength={100}
                />
              </div>

              <div className="animal-field">
                <label htmlFor="species">Species *</label>
                <input
                  id="species"
                  name="species"
                  className="animal-input"
                  value={form.species}
                  onChange={handleChange}
                  placeholder="e.g. Dog"
                  required
                  maxLength={50}
                />
              </div>

              <div className="animal-field">
                <label htmlFor="breed">Breed</label>
                <input
                  id="breed"
                  name="breed"
                  className="animal-input"
                  value={form.breed}
                  onChange={handleChange}
                  placeholder="e.g. Golden Retriever"
                  maxLength={100}
                />
              </div>

              <div className="animal-field">
                <label htmlFor="ageYears">Age (Years) *</label>
                <input
                  id="ageYears"
                  type="number"
                  name="ageYears"
                  className="animal-input"
                  value={form.ageYears}
                  onChange={handleChange}
                  placeholder="e.g. 2"
                  min={0}
                  required
                />
              </div>

              <div className="animal-field animal-field-full">
                <label htmlFor="gender">Gender</label>
                <select
                  id="gender"
                  name="gender"
                  className="animal-select"
                  value={form.gender}
                  onChange={handleChange}
                >
                  <option value="">Select gender</option>
                  <option value="Female">Female</option>
                  <option value="Male">Male</option>
                  <option value="Unknown">Unknown</option>
                </select>
              </div>

              <div className="animal-field animal-field-full">
                <label htmlFor="description">Description</label>
                <textarea
                  id="description"
                  name="description"
                  className="animal-textarea"
                  value={form.description}
                  onChange={handleChange}
                  placeholder="Enter description..."
                  rows={4}
                />
              </div>
            </div>
          </div>

          <div className="animal-card">
            <h2 className="animal-card-title">Image URLs</h2>
            <div className="animal-url-list">
              {imageUrls.map((url, idx) => (
                <div key={idx} className="animal-url-row">
                  <div className="animal-url-input-wrap">
                    <input
                      type="text"
                      className={`animal-input ${urlErrors[idx] ? 'animal-input-error' : ''}`}
                      value={url}
                      onChange={(e) => handleUrlChange(idx, e.target.value)}
                      placeholder="https://images.example.com/pet.jpg"
                    />
                    {urlErrors[idx] && <p className="animal-field-error">{urlErrors[idx]}</p>}
                  </div>
                  {imageUrls.length > 1 && (
                    <button
                      type="button"
                      className="animal-btn-remove"
                      onClick={() => handleRemoveUrl(idx)}
                    >
                      Remove
                    </button>
                  )}
                </div>
              ))}
              <div>
                <button type="button" className="animal-btn-secondary" onClick={handleAddUrl}>
                  + Add image URL
                </button>
              </div>
            </div>
          </div>
        </div>

        <div className="animal-form-actions">
          <button
            type="button"
            className="animal-btn-secondary"
            onClick={() => navigate('/shelter/animals')}
          >
            Cancel
          </button>
          <button type="submit" disabled={submitting} className="animal-btn-primary">
            {submitting ? 'Saving...' : 'Save animal'}
          </button>
        </div>
      </form>
    </div>
  )
}
