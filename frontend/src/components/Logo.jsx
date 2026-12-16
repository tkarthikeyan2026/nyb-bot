export default function Logo({ compact = false }) {
  return (
    <div className={`brand ${compact ? 'brand--compact' : ''}`} aria-label="NYB Infotech">
      <span className="brand-mark" aria-hidden="true">
        <span>N</span>
        <i />
      </span>
      <span className="brand-name">
        <strong>NYB</strong>
        {!compact && <small>INFOTECH</small>}
      </span>
    </div>
  );
}
