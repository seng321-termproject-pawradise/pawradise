import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { apiRequest } from '../api/client'
import AnimalStatusBadge from '../components/AnimalStatusBadge'
import './AnimalForm.css'

const isValidHttpUrl = (url) => /^https?:\/\/.+/i.test(url.trim())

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
  const [status, setStatus] = useState('')
  const [imageUrls, setImageUrls] = useState([''])
  const [urlErrors, setUrlErrors] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let active = true
    async function loadAnimal() {
      setLoading(true)
      setError('')
      try {
        const data = await apiRequest(`/animals/${animalId}`)
        if (!active) return
        setForm({
          name: data.name ?? '',
          species: data.species ?? '',
          breed: data.breed ?? '',
          ageYears: data.ageYears ?? '',
          gender: data.gender ?? '',
          description: data.description ?? '',
        })
        setStatus(data.status ?? '')
        setImageUrls(
          Array.isArray(data.imageUrls) && data.imageUrls.length > 0 ? data.imageUrls : ['']
        )
      } catch (err) {
        if (!active) return
        setError(err?.message || 'Failed to load animal details.')
      } finally {
        if (active) setLoading(false)
      }
    }
    void loadAnimal()
    return () => {
      active = false
    }
  }, [animalId])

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

  const handleUpdate = async (e) => {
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

    setSubmitting(true)
    try {
      await apiRequest(`/animals/${animalId}`, {
        method: 'PATCH',
        body: {
          name: form.name.trim(),
          species: form.species.trim(),
          breed: form.breed.trim() || 'Mixed',
          ageYears: Number(form.ageYears),
          gender: form.gender || 'Unknown',
          description: form.description.trim(),
          imageUrls: cleanedUrls,
        },
      })
      navigate('/shelter/animals')
    } catch (err) {
      setError(err?.message || 'Failed to update animal listing.')
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="animal-form-page">
        <p>Loading animal details...</p>
      </div>
    )
  }

  return (
    <div className="animal-form-page">
      <div className="animal-form-header">
        <div className="animal-form-title-group">
          <h1 className="animal-form-title">Edit Animal</h1>
          {status && <AnimalStatusBadge status={status} />}
        </div>
      </div>

      {error && (
        <div role="alert" className="animal-alert-error">
          {error}
        </div>
      )}

      <form onSubmit={handleUpdate}>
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
