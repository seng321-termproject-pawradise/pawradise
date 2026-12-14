import './AnimalStatusBadge.css'

// Animal status badge. Colours follow the Figma design (docs/assets/ui-ux/screens/09, 14, 15).
export default function AnimalStatusBadge({ status }) {
  if (!status) return null
  return <span className={`animal-badge animal-badge-${status.toLowerCase()}`}>{status}</span>
}
