import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { listAnimals } from '../api/animalCatalog'
import {
  EMPTY_FILTERS,
  SPECIES_OPTIONS,
  animalSummary,
  buildAnimalQuery,
  listingErrorMessage,
  normalizeAnimals,
  primaryImageUrl,
  searchAnimals,
} from './animalListing'
import styles from './AnimalListingPage.module.css'

// Screen 3 – Animal Listing (US-10, FR-13/FR-14). Figma: "3 – Animal Listing".
// Rendered inside AppLayout (topbar, account and logout come from the layout).
// Not in the API, so not shown: the "All locations" filter and the city line on the cards.
// Added for US-10 (not in the Figma frame): the minimum and maximum age filter.

function PawIcon() {
  return (
    <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" focusable="false">
      <ellipse cx="6" cy="9" rx="2" ry="2.6" fill="currentColor" />
      <ellipse cx="10" cy="5.5" rx="2" ry="2.6" fill="currentColor" />
      <ellipse cx="14" cy="5.5" rx="2" ry="2.6" fill="currentColor" />
      <ellipse cx="18" cy="9" rx="2" ry="2.6" fill="currentColor" />
      <path d="M12 10.5c-3 0-6 3.6-6 6.3 0 1.8 1.4 2.7 3 2.7 1.2 0 2-.6 3-.6s1.8.6 3 .6c1.6 0 3-.9 3-2.7 0-2.7-3-6.3-6-6.3z" fill="currentColor" />
    </svg>
  )
}

function AnimalImage({ animal }) {
  const url = primaryImageUrl(animal)
  const [failedUrl, setFailedUrl] = useState(null)
  if (!url || failedUrl === url) {
    return (
      <div className={styles.imageFallback} role="img" aria-label={`No photo of ${animal.name || 'this animal'}`}>
        <span className={styles.fallbackIcon}>
          <PawIcon />
        </span>
      </div>
    )
  }
  return (
    <img
      className={styles.image}
      src={url}
      alt={animal.name ? `Photo of ${animal.name}` : 'Animal photo'}
      loading="lazy"
      onError={() => setFailedUrl(url)}
    />
  )
}

export default function AnimalListingPage() {
  const [draft, setDraft] = useState(EMPTY_FILTERS)
  const [fieldErrors, setFieldErrors] = useState({})
  // Every applied filter set or retry gets a new id; the result keeps the id it answers.
  const [request, setRequest] = useState({ id: 1, filters: EMPTY_FILTERS })
  const [result, setResult] = useState({ id: 0, animals: [], error: null })

  useEffect(() => {
    let active = true
    const { query } = buildAnimalQuery(request.filters)
    listAnimals(query)
      .then((data) => normalizeAnimals(data))
      .then(
        (animals) => active && setResult({ id: request.id, animals, error: null }),
        (error) => active && setResult({ id: request.id, animals: [], error }),
      )
    return () => {
      active = false
    }
  }, [request])

  const loading = result.id !== request.id
  const visibleAnimals = loading ? [] : searchAnimals(result.animals, request.filters.search)

  const handleChange = (event) => {
    const { name, value } = event.target
    setDraft((prev) => ({ ...prev, [name]: value }))
    setFieldErrors((prev) => (prev[name] ? { ...prev, [name]: undefined } : prev))
  }

  const handleSubmit = (event) => {
    event.preventDefault()
    const { errors } = buildAnimalQuery(draft)
    setFieldErrors(errors)
    if (Object.keys(errors).length > 0) return
    setRequest((prev) => ({ id: prev.id + 1, filters: draft }))
  }

  const handleClear = () => {
    setDraft(EMPTY_FILTERS)
    setFieldErrors({})
    setRequest((prev) => ({ id: prev.id + 1, filters: EMPTY_FILTERS }))
  }

  const retry = () => setRequest((prev) => ({ ...prev, id: prev.id + 1 }))
  const filtersActive = Object.values(request.filters).some((value) => String(value).trim() !== '')

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <div>
          <h1 className={styles.title}>Find your new best friend</h1>
          <p className={styles.subtitle}>Meet animals waiting for a safe, loving home.</p>
        </div>
        <Link to="/my-applications" className={styles.secondaryButton}>
          My applications
        </Link>
      </div>

      <form className={styles.filters} onSubmit={handleSubmit} noValidate aria-label="Filter animals">
        <div className={`${styles.filter} ${styles.searchFilter}`}>
          <label htmlFor="animal-search" className={styles.visuallyHidden}>
            Search by name or breed
          </label>
          <input
            id="animal-search"
            className={styles.input}
            type="search"
            name="search"
            placeholder="Search by name or breed"
            value={draft.search}
            onChange={handleChange}
          />
        </div>

        <div className={styles.filter}>
          <label htmlFor="animal-species" className={styles.visuallyHidden}>
            Species
          </label>
          <select id="animal-species" className={styles.input} name="species" value={draft.species} onChange={handleChange}>
            <option value="">All animals</option>
            {SPECIES_OPTIONS.map((species) => (
              <option key={species} value={species}>
                {species}
              </option>
            ))}
          </select>
        </div>

        <fieldset className={styles.ageRange}>
          <legend className={styles.visuallyHidden}>Age in years</legend>
          {[
            ['minAge', 'Min age'],
            ['maxAge', 'Max age'],
          ].map(([name, label]) => (
            <div key={name} className={styles.ageFilter}>
              <label htmlFor={`animal-${name}`} className={styles.visuallyHidden}>
                {`${label} (years)`}
              </label>
              <input
                id={`animal-${name}`}
                className={styles.input}
                // Text, not type="number": a number input hands invalid text ("-", "1e") to the
                // code as "" and the filter would be dropped silently instead of showing an error.
                type="text"
                inputMode="numeric"
                autoComplete="off"
                name={name}
                placeholder={label}
                value={draft[name]}
                onChange={handleChange}
                aria-invalid={fieldErrors[name] ? 'true' : undefined}
                aria-describedby={fieldErrors[name] ? `animal-${name}-error` : undefined}
              />
            </div>
          ))}
        </fieldset>

        <button type="submit" className={styles.secondaryButton}>
          Apply filters
        </button>

        {(fieldErrors.minAge || fieldErrors.maxAge) && (
          <div className={styles.filterErrors}>
            {fieldErrors.minAge && (
              <p id="animal-minAge-error" className={styles.fieldError}>
                Min age: {fieldErrors.minAge}
              </p>
            )}
            {fieldErrors.maxAge && (
              <p id="animal-maxAge-error" className={styles.fieldError}>
                Max age: {fieldErrors.maxAge}
              </p>
            )}
          </div>
        )}
      </form>

      <section aria-label="Animals" aria-busy={loading || undefined}>
        {loading && (
          <p className={styles.state} role="status">
            Loading animals…
          </p>
        )}

        {!loading && result.error && (
          <div className={styles.errorState} role="alert">
            <p>{listingErrorMessage(result.error)}</p>
            <button type="button" className={styles.secondaryButton} onClick={retry}>
              Try again
            </button>
          </div>
        )}

        {!loading && !result.error && visibleAnimals.length === 0 && (
          <div className={styles.state} role="status">
            <p className={styles.stateTitle}>No animals found</p>
            <p>
              {filtersActive
                ? 'No available animals match these filters. Try changing or clearing them.'
                : 'There are no animals available for adoption right now. Please check back later.'}
            </p>
            {filtersActive && (
              <button type="button" className={styles.secondaryButton} onClick={handleClear}>
                Clear filters
              </button>
            )}
          </div>
        )}

        {!loading && !result.error && visibleAnimals.length > 0 && (
          <ul className={styles.grid}>
            {visibleAnimals.map((animal) => (
              <li key={animal.id} className={styles.card}>
                <AnimalImage animal={animal} />
                <span className={styles.badge}>{animal.status || 'Available'}</span>
                <h2 className={styles.name}>{animal.name}</h2>
                <p className={styles.meta}>{animalSummary(animal)}</p>
                <Link
                  to={`/animals/${animal.id}`}
                  className={styles.secondaryButton}
                  aria-label={`View details of ${animal.name}`}
                >
                  View details
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
