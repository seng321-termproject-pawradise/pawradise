import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { listShelterRequests } from '../../api/adminShelters'
import { archiveAnimal, listShelterAnimals } from '../../api/animals'
import { ROLES } from '../../auth/roles'
import { useAuth } from '../../auth/useAuth'
import AnimalStatusBadge from '../../components/AnimalStatusBadge'
import ErrorBanner from '../../components/errors/ErrorBanner'
import ErrorState from '../../components/errors/ErrorState'
import './AnimalManagement.css'
import { shelterLabel, shelterNameMap } from './shelterNames'

// Screen 9 – Animal Management (docs/assets/ui-ux/screens/09-animal-management.png).
// "All" sends no status param, so the API returns every status (K22): a Shelter Owner gets the
// animals of their own shelter, an Admin gets all animals.
// K25: an Admin only archives and views the history; Add, Edit and Handover are Shelter Owner actions.
// #182: an Admin also sees the shelter of each animal (name from the Approved shelters).
const TABS = ['All', 'Available', 'Reserved', 'Adopted', 'Archived']

function formatAge(years) {
  return `${years} ${years === 1 ? 'year' : 'years'}`
}

export default function AnimalManagement() {
  const { user } = useAuth()
  const isAdmin = user?.role === ROLES.ADMIN
  const [tab, setTab] = useState('All')
  const [reloadCount, setReloadCount] = useState(0)
  // The result of the last request; `key` says which tab and reload it belongs to.
  const [result, setResult] = useState({ key: null, animals: [], error: null })
  const [actionError, setActionError] = useState(null)
  const [toArchive, setToArchive] = useState(null)
  const [archiving, setArchiving] = useState(false)
  const [shelterNames, setShelterNames] = useState(() => new Map())

  const requestKey = `${tab}:${reloadCount}`
  const loading = result.key !== requestKey
  const reload = useCallback(() => setReloadCount((count) => count + 1), [])

  useEffect(() => {
    let cancelled = false
    listShelterAnimals(tab === 'All' ? undefined : tab)
      .then((animals) => !cancelled && setResult({ key: requestKey, animals, error: null }))
      .catch((error) => !cancelled && setResult({ key: requestKey, animals: [], error }))
    return () => {
      cancelled = true
    }
  }, [tab, requestKey])

  useEffect(() => {
    if (!isAdmin) return undefined
    let cancelled = false
    listShelterRequests('Approved')
      .then((shelters) => !cancelled && setShelterNames(shelterNameMap(shelters)))
      .catch(() => {
        // Optional data: without the list the Shelter column shows "Shelter #<id>".
      })
    return () => {
      cancelled = true
    }
  }, [isAdmin])

  const { animals, error: loadError } = result

  const confirmArchive = async () => {
    setArchiving(true)
    setActionError(null)
    try {
      await archiveAnimal(toArchive.id)
    } catch (error) {
      setActionError(error)
    } finally {
      setArchiving(false)
      setToArchive(null)
      reload()
    }
  }

  if (!loading && loadError) {
    return isAdmin ? (
      <ErrorState error={loadError} backTo="/admin/shelter-requests" backLabel="Go to shelter requests" />
    ) : (
      <ErrorState error={loadError} backTo="/shelter/profile" backLabel="Go to shelter profile" />
    )
  }

  return (
    <div className="manage-page">
      <div className="manage-header">
        <h1 className="manage-title">Animal Management</h1>
        {!isAdmin && (
          <Link to="/shelter/animals/new" className="manage-button">
            Add animal
          </Link>
        )}
      </div>

      <div className="manage-tabs" role="tablist" aria-label="Filter by status">
        {TABS.map((name) => (
          <button
            key={name}
            type="button"
            role="tab"
            aria-selected={tab === name}
            className={`manage-tab${tab === name ? ' manage-tab-active' : ''}`}
            onClick={() => setTab(name)}
          >
            {name}
          </button>
        ))}
      </div>

      <ErrorBanner error={actionError} onRetry={reload} onDismiss={() => setActionError(null)} />

      <div className="manage-card">
        {loading ? (
          <p className="manage-empty">Loading animals…</p>
        ) : animals.length === 0 ? (
          <p className="manage-empty">
            {tab === 'All' ? 'No animals yet. Add your first animal listing.' : `No ${tab} animals.`}
          </p>
        ) : (
          <table className="manage-table">
            <thead>
              <tr>
                <th>Photo</th>
                <th>Name</th>
                {isAdmin && <th>Shelter</th>}
                <th>Species</th>
                <th>Age</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {animals.map((animal) => (
                <tr key={animal.id}>
                  <td>
                    {animal.imageUrls?.[0] ? (
                      <img className="manage-thumb" src={animal.imageUrls[0]} alt="" />
                    ) : (
                      <div className="manage-thumb manage-thumb-empty" aria-hidden="true">
                        🐾
                      </div>
                    )}
                  </td>
                  <td className="manage-name">{animal.name}</td>
                  {isAdmin && <td>{shelterLabel(shelterNames, animal.shelterId)}</td>}
                  <td>{animal.species}</td>
                  <td>{formatAge(animal.ageYears)}</td>
                  <td>
                    <AnimalStatusBadge status={animal.status} />
                  </td>
                  <td>
                    <div className="manage-actions">
                      {!isAdmin && (
                        <Link to={`/shelter/animals/${animal.id}/edit`} className="manage-button-outline">
                          Edit
                        </Link>
                      )}
                      {animal.status === 'Available' && (
                        <button
                          type="button"
                          className="manage-button-danger"
                          onClick={() => setToArchive(animal)}
                        >
                          Archive
                        </button>
                      )}
                      {!isAdmin && animal.status === 'Reserved' && (
                        <Link to={`/shelter/animals/${animal.id}/handover`} className="manage-button">
                          Handover
                        </Link>
                      )}
                      <Link to={`/shelter/animals/${animal.id}/history`} className="manage-link">
                        History
                      </Link>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {toArchive && (
        <div className="manage-overlay">
          <div className="manage-dialog" role="dialog" aria-modal="true" aria-labelledby="archive-dialog-title">
            <h2 id="archive-dialog-title">Archive {toArchive.name}?</h2>
            <p>The listing will no longer be visible to adopters. Archived animals cannot receive applications.</p>
            <div className="manage-dialog-actions">
              <button
                type="button"
                className="manage-button-outline"
                onClick={() => setToArchive(null)}
                disabled={archiving}
              >
                Cancel
              </button>
              <button type="button" className="manage-button-danger" onClick={confirmArchive} disabled={archiving}>
                {archiving ? 'Archiving…' : 'Archive'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
