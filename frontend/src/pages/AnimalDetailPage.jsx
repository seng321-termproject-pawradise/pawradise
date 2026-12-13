import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { getAnimal } from '../api/animalDetail'
import { useAuth } from '../auth/useAuth'
import AnimalStatusBadge from '../components/AnimalStatusBadge'
import ErrorBanner from '../components/errors/ErrorBanner'
import ErrorState from '../components/errors/ErrorState'
import {
  ageLabel,
  animalSubtitle,
  applyAvailability,
  applyPath,
  detailView,
  imageUrlsOf,
  normalizeAnimal,
  parseAnimalId,
} from './animalDetail'
import styles from './AnimalDetailPage.module.css'

// Screen 4 – Animal Detail (US-11, FR-15). Figma: "4 – Animal Detail".
// Rendered inside AppLayout. Not in the API, so not shown: the location fact and the shelter name
// (the Animal schema has only shelterId).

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

function Photo({ url, alt, className }) {
  const [failed, setFailed] = useState(false)
  if (!url || failed) {
    return (
      <div className={`${className} ${styles.fallback}`} role="img" aria-label={alt}>
        <span className={styles.fallbackIcon}>
          <PawIcon />
        </span>
      </div>
    )
  }
  return <img className={className} src={url} alt={alt} onError={() => setFailed(true)} />
}

function Gallery({ animal }) {
  const urls = imageUrlsOf(animal)
  const [selected, setSelected] = useState(0)
  const index = Math.min(selected, Math.max(urls.length - 1, 0))
  const current = urls[index]
  const name = animal.name || 'this animal'

  return (
    <div className={styles.gallery}>
      {/* key: a new photo starts without the "failed" state of the previous one */}
      <Photo key={`${index}:${current ?? 'none'}`} url={current} alt={current ? `Photo of ${name}` : `No photo of ${name}`} className={styles.mainPhoto} />
      {urls.length > 1 && (
        <ul className={styles.thumbs} aria-label="Photos">
          {urls.map((url, i) => (
            <li key={`${i}:${url}`}>
              <button
                type="button"
                className={styles.thumbButton}
                aria-label={`Show photo ${i + 1} of ${urls.length}`}
                aria-pressed={i === index}
                onClick={() => setSelected(i)}
              >
                <Photo url={url} alt="" className={styles.thumb} />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default function AnimalDetailPage() {
  const { animalId: param } = useParams()
  const { user } = useAuth()
  const animalId = parseAnimalId(param)
  const [reloadKey, setReloadKey] = useState(0)
  // The result keeps the request it answers, so a new id or a retry shows "Loading" again.
  const requestKey = `${animalId}:${reloadKey}`
  const [result, setResult] = useState({ key: null, animal: null, error: null })

  useEffect(() => {
    if (animalId === null) return undefined
    let active = true
    const key = `${animalId}:${reloadKey}`
    getAnimal(animalId)
      .then((data) => normalizeAnimal(data))
      .then(
        (animal) => active && setResult({ key, animal, error: null }),
        (error) => active && setResult({ key, animal: null, error }),
      )
    return () => {
      active = false
    }
  }, [animalId, reloadKey])

  if (animalId === null) {
    return <ErrorState error={{ status: 404 }} backTo="/animals" backLabel="Back to animals" />
  }

  const view = detailView({ loading: result.key !== requestKey, ...result })

  if (view === 'loading') {
    return (
      <p className={styles.state} role="status">
        Loading animal…
      </p>
    )
  }
  if (view === 'notFound' || view === 'forbidden') {
    return <ErrorState error={result.error ?? { status: 404 }} backTo="/animals" backLabel="Back to animals" />
  }
  if (view === 'error') {
    return (
      <div className={styles.errorPage}>
        <ErrorBanner error={result.error} onRetry={() => setReloadKey((key) => key + 1)} />
        <Link to="/animals" className={styles.secondaryButton}>
          Back to animals
        </Link>
      </div>
    )
  }

  const { animal } = result
  const apply = applyAvailability(animal, user)
  const facts = [
    ['Age', ageLabel(animal.ageYears)],
    ['Gender', animal.gender],
    ['Species', animal.species],
    ['Breed', animal.breed],
  ].filter(([, value]) => value)

  return (
    <div className={styles.page}>
      <Gallery animal={animal} />

      <section className={styles.card} aria-labelledby="animal-name">
        <h1 id="animal-name" className={styles.name}>
          {animal.name}
        </h1>
        <p className={styles.subtitle}>{animalSubtitle(animal)}</p>
        <AnimalStatusBadge status={animal.status} />

        {animal.description && (
          <>
            <h2 className={styles.aboutTitle}>About {animal.name}</h2>
            <p className={styles.description}>{animal.description}</p>
          </>
        )}

        <dl className={styles.facts}>
          {facts.map(([label, value]) => (
            <div key={label} className={styles.fact}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>

        <div className={styles.actions}>
          {apply.allowed ? (
            <Link to={applyPath(animal.id)} className={styles.primaryButton}>
              Apply to adopt
            </Link>
          ) : (
            <p className={styles.notice} role="note">
              {apply.reason}
            </p>
          )}
          <Link to="/animals" className={styles.secondaryButton}>
            Back to animals
          </Link>
        </div>
      </section>
    </div>
  )
}
