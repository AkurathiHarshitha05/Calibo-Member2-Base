export default function DataTable({
  columns,
  rows,
  loading,
  emptyMessage = "No records found.",
  page = 1,
  pages = 1,
  total = 0,
  onPageChange,
}) {
  if (loading) {
    return (
      <div className="table-wrap">
        <div className="empty-state">Loading records...</div>
      </div>
    );
  }

  if (!rows || rows.length === 0) {
    return (
      <div className="table-wrap">
        <div className="empty-state">{emptyMessage}</div>
      </div>
    );
  }

  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((col) => (
              <th key={col.key}>{col.header}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              {columns.map((col) => (
                <td key={col.key}>{col.render ? col.render(row) : row[col.key]}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>

      {onPageChange && (
        <div className="pagination-bar">
          <span>
            Page {page} of {Math.max(pages, 1)} ({total} total)
          </span>
          <div className="pagination-actions">
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={page <= 1}
              onClick={() => onPageChange(page - 1)}
            >
              Previous
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={page >= pages}
              onClick={() => onPageChange(page + 1)}
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
