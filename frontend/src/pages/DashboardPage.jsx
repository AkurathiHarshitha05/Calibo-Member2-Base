import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { batchesApi, trainersApi, learnersApi } from "../api/client";
import { useToast } from "../context/ToastContext";

export default function DashboardPage() {
  const { showToast } = useToast();
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    batchesTotal: 0,
    activeBatches: 0,
    trainersTotal: 0,
    learnersTotal: 0,
    recentBatches: [],
  });

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      try {
        const [batchesRes, activeBatchesRes, trainersRes, learnersRes] = await Promise.all([
          batchesApi.list({ page: 1, size: 5 }),
          batchesApi.list({ page: 1, size: 1, status: "active" }),
          trainersApi.list({ page: 1, size: 1 }),
          learnersApi.list({ page: 1, size: 1 }),
        ]);
        if (!active) return;
        setStats({
          batchesTotal: batchesRes.total,
          activeBatches: activeBatchesRes.total,
          trainersTotal: trainersRes.total,
          learnersTotal: learnersRes.total,
          recentBatches: batchesRes.items || [],
        });
      } catch (err) {
        if (active) showToast(err.message || "Failed to load dashboard", "error");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [showToast]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Admin Dashboard</h1>
          <p className="page-subtitle">Overview of batches, trainers, and learners</p>
        </div>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Total Batches</div>
          <div className="kpi-value">{loading ? "—" : stats.batchesTotal}</div>
          <div className="kpi-meta">{loading ? "" : `${stats.activeBatches} active`}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Active Batches</div>
          <div className="kpi-value">{loading ? "—" : stats.activeBatches}</div>
          <div className="kpi-meta">Currently running</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Trainers</div>
          <div className="kpi-value">{loading ? "—" : stats.trainersTotal}</div>
          <div className="kpi-meta">Registered instructors</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Total Learners</div>
          <div className="kpi-value">{loading ? "—" : stats.learnersTotal}</div>
          <div className="kpi-meta">Enrolled students</div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 20 }}>
        <h2 style={{ margin: "0 0 12px", fontSize: "1rem" }}>Quick Links</h2>
        <div className="row-actions">
          <Link to="/batches" className="btn btn-primary btn-sm">
            Manage Batches
          </Link>
          <Link to="/trainers" className="btn btn-secondary btn-sm">
            Manage Trainers
          </Link>
          <Link to="/learners" className="btn btn-secondary btn-sm">
            Manage Learners
          </Link>
        </div>
      </div>

      <div className="table-wrap">
        <div style={{ padding: "14px 16px", borderBottom: "1px solid var(--border)", fontWeight: 600 }}>
          Recent Batches
        </div>
        {loading ? (
          <div className="empty-state">Loading recent batches...</div>
        ) : stats.recentBatches.length === 0 ? (
          <div className="empty-state">No batches created yet.</div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Batch</th>
                <th>Course</th>
                <th>Dates</th>
                <th>Status</th>
                <th>Counts</th>
              </tr>
            </thead>
            <tbody>
              {stats.recentBatches.map((b) => (
                <tr key={b.id}>
                  <td>{b.batch_name}</td>
                  <td>{b.course_name}</td>
                  <td>
                    {b.start_date} → {b.end_date}
                  </td>
                  <td>
                    <span
                      className={`badge ${
                        b.status === "active"
                          ? "badge-success"
                          : b.status === "completed"
                          ? "badge-neutral"
                          : "badge-warning"
                      }`}
                    >
                      {b.status}
                    </span>
                  </td>
                  <td>
                    {b.trainer_count} trainers / {b.learner_count} learners
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
