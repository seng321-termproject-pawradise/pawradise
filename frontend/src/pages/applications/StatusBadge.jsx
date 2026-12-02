// Colours follow the Pawradise design system (docs/09-ui-ux.md).
// Can be replaced by the shared badge component when it is added.
const STYLES = {
  Pending: { color: '#946200', background: '#FFF4D6' },
  Approved: { color: '#2F6848', background: '#E8F2EB' },
  Rejected: { color: '#B42318', background: '#FEECEB' },
  Withdrawn: { color: '#667085', background: '#F0F1F2' },
}

export default function StatusBadge({ status }) {
  return (
    <span className="badge" style={STYLES[status] ?? STYLES.Withdrawn}>
      {status}
    </span>
  )
}
