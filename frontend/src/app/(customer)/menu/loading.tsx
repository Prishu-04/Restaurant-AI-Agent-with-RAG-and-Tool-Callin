export default function MenuLoading() {
  return <section className="content-page menu-page" aria-labelledby="menu-loading-title" aria-busy="true">
    <span className="skeleton-pill" aria-hidden="true" />
    <h1 id="menu-loading-title" className="skeleton-heading">Loading menu information</h1>
    <div className="menu-skeleton-card" aria-hidden="true">
      <span /><span /><span />
    </div>
    <span className="sr-only" role="status">Loading menu information</span>
  </section>;
}
