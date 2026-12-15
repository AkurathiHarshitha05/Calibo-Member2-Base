import { useCallback, useEffect, useState } from "react";
import { batchesApi, learnersApi } from "../api/client";
import DataTable from "../components/DataTable";
import Modal from "../components/Modal";
import { Form, Select, DatePicker, Loading } from "../components";
import { useToast } from "../context/ToastContext";

const EMPTY_FORM = {
  full_name: "",
  email: "",
  password: "",
  mobile: "",
  batch_id: "",
};

export default function LearnersPage() {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [activeBatches, setActiveBatches] = useState([]);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const [assignLearner, setAssignLearner] = useState(null);
  const [assignBatchId, setAssignBatchId] = useState("");

  const [transferLearner, setTransferLearner] = useState(null);
  const [transferBatchId, setTransferBatchId] = useState("");

  const loadLearners = useCallback(async () => {
    setLoading(true);
    try {
      const [learnersRes, batchesRes] = await Promise.all([
        learnersApi.list({ page, size: 10 }),
        batchesApi.list({ page: 1, size: 100, status: "active" }),
      ]);
      setItems(learnersRes.items || []);
      setPages(learnersRes.pages || 1);
      setTotal(learnersRes.total || 0);
      setActiveBatches(batchesRes.items || []);
    } catch (err) {
      showToast(err.message || "Failed to load learners", "error");
    } finally {
      setLoading(false);
    }
  }, [page, showToast]);

  useEffect(() => {
    loadLearners();
  }, [loadLearners]);

  function openCreate() {
    setEditing(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setModalOpen(true);
  }

  function openEdit(learner) {
    setEditing(learner);
    setForm({
      full_name: learner.full_name,
      email: learner.email,
      password: "",
      mobile: learner.mobile || "",
      batch_id: "",
    });
    setFormError("");
    setModalOpen(true);
  }

  async function handleSave(e) {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    try {
      if (editing) {
        await learnersApi.update(editing.id, {
          full_name: form.full_name.trim(),
          mobile: form.mobile.trim() || null,
        });
        showToast("Learner updated", "success");
      } else {
        if (form.password.length < 8) {
          setFormError("Password must be at least 8 characters.");
          setSaving(false);
          return;
        }
        const payload = {
          full_name: form.full_name.trim(),
          email: form.email.trim(),
          password: form.password,
          mobile: form.mobile.trim() || null,
        };
        if (form.batch_id) {
          payload.batch_id = Number(form.batch_id);
        }
        await learnersApi.create(payload);
        showToast("Learner registered", "success");
      }
      setModalOpen(false);
      loadLearners();
    } catch (err) {
      setFormError(err.message || "Failed to save learner");
    } finally {
      setSaving(false);
    }
  }

  async function handleToggleStatus(learner) {
    try {
      await learnersApi.toggleStatus(learner.id, !learner.is_active);
      showToast(
        `${learner.full_name} marked ${!learner.is_active ? "active" : "inactive"}`,
        "success"
      );
      loadLearners();
    } catch (err) {
      showToast(err.message || "Failed to update status", "error");
    }
  }

  async function handleAssignSubmit(e) {
    e.preventDefault();
    if (!assignLearner || !assignBatchId) return;
    setSaving(true);
    try {
      await learnersApi.assignBatch(assignLearner.id, Number(assignBatchId));
      showToast("Learner assigned to batch", "success");
      setAssignLearner(null);
      setAssignBatchId("");
      loadLearners();
    } catch (err) {
      showToast(err.message || "Failed to assign batch", "error");
    } finally {
      setSaving(false);
    }
  }

  async function handleTransferSubmit(e) {
    e.preventDefault();
    if (!transferLearner || !transferBatchId) return;
    setSaving(true);
    try {
      await learnersApi.transferBatch(transferLearner.id, Number(transferBatchId));
      showToast("Learner transferred; history preserved", "success");
      setTransferLearner(null);
      setTransferBatchId("");
      loadLearners();
    } catch (err) {
      showToast(err.message || "Failed to transfer learner", "error");
    } finally {
      setSaving(false);
    }
  }

  const columns = [
    { key: "full_name", header: "Name" },
    { key: "email", header: "Email" },
    {
      key: "current_batch",
      header: "Current Batch",
      render: (row) =>
        row.current_batch ? (
          <span className="badge badge-neutral">{row.current_batch.batch_name}</span>
        ) : (
          <span style={{ color: "var(--text-muted)" }}>Unassigned</span>
        ),
    },
    {
      key: "is_active",
      header: "Status",
      render: (row) => (
        <span className={`badge ${row.is_active ? "badge-success" : "badge-danger"}`}>
          {row.is_active ? "Active" : "Inactive"}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Actions",
      render: (row) => (
        <div className="row-actions">
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => openEdit(row)}>
            Edit
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={Boolean(row.current_batch)}
            title={row.current_batch ? "Already in an active batch — use Transfer" : "Assign batch"}
            onClick={() => {
              setAssignLearner(row);
              setAssignBatchId("");
            }}
          >
            Assign
          </button>
          {row.current_batch && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => {
                setTransferLearner(row);
                setTransferBatchId("");
              }}
            >
              Transfer
            </button>
          )}
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => handleToggleStatus(row)}
          >
            {row.is_active ? "Deactivate" : "Activate"}
          </button>
        </div>
      ),
    },
  ];

  const availableTransferBatches = activeBatches.filter(
    (b) => b.id !== transferLearner?.current_batch?.id
  );

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Learner Management</h1>
          <p className="page-subtitle">
            Register learners, assign batches, and transfer while preserving history
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          + Register Learner
        </button>
      </div>

      <DataTable
        columns={columns}
        rows={items}
        loading={loading}
        emptyMessage="No learners registered yet."
        page={page}
        pages={pages}
        total={total}
        onPageChange={setPage}
      />

      {/* Create / Edit Modal */}
      <Modal
        open={modalOpen}
        title={editing ? "Edit Learner" : "Register Learner"}
        onClose={() => setModalOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" form="learner-form" className="btn btn-primary" disabled={saving}>
              {saving ? "Saving..." : editing ? "Save Changes" : "Register"}
            </button>
          </>
        }
      >
        <Form id="learner-form" className="form-grid" onSubmit={handleSave}>
          {formError && <div className="form-error-banner">{formError}</div>}

          <div className="field">
            <label htmlFor="learner-name">Full Name</label>
            <input
              id="learner-name"
              className="input"
              required
              maxLength={100}
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            />
          </div>

          {!editing && (
            <>
              <div className="field">
                <label htmlFor="learner-email">Email</label>
                <input
                  id="learner-email"
                  type="email"
                  className="input"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </div>

              <div className="field">
                <label htmlFor="learner-password">Password</label>
                <input
                  id="learner-password"
                  type="password"
                  className="input"
                  required
                  minLength={8}
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                />
              </div>

              <div className="field">
                <label htmlFor="learner-initial-batch">Initial Batch (optional)</label>
                <Select
                  id="learner-initial-batch"
                  value={form.batch_id}
                  onChange={(e) => setForm({ ...form, batch_id: e.target.value })}
                >
                  <option value="">Unassigned</option>
                  {activeBatches.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.batch_name} — {b.course_name}
                    </option>
                  ))}
                </Select>
              </div>
            </>
          )}

          <div className="field">
            <label htmlFor="learner-mobile">Mobile (optional)</label>
            <input
              id="learner-mobile"
              className="input"
              maxLength={20}
              value={form.mobile}
              onChange={(e) => setForm({ ...form, mobile: e.target.value })}
            />
          </div>
        </Form>
      </Modal>

      {/* Assign Batch Modal */}
      <Modal
        open={Boolean(assignLearner)}
        title={`Assign Batch — ${assignLearner?.full_name || ""}`}
        onClose={() => setAssignLearner(null)}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setAssignLearner(null)}
            >
              Cancel
            </button>
            <button
              type="submit"
              form="assign-batch-form"
              className="btn btn-primary"
              disabled={saving || !assignBatchId}
            >
              {saving ? "Assigning..." : "Assign Batch"}
            </button>
          </>
        }
      >
        <Form id="assign-batch-form" className="form-grid" onSubmit={handleAssignSubmit}>
          <div className="field">
            <label htmlFor="assign-batch-select">Select Active Batch</label>
            <Select
              id="assign-batch-select"
              className="select"
              required
              value={assignBatchId}
              onChange={(e) => setAssignBatchId(e.target.value)}
            >
              <option value="">Choose a batch...</option>
              {activeBatches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.batch_name} — {b.course_name}
                </option>
              ))}
            </Select>
          </div>
        </Form>
      </Modal>

      {/* Transfer Batch Modal */}
      <Modal
        open={Boolean(transferLearner)}
        title={`Transfer Learner — ${transferLearner?.full_name || ""}`}
        onClose={() => setTransferLearner(null)}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setTransferLearner(null)}
            >
              Cancel
            </button>
            <button
              type="submit"
              form="transfer-batch-form"
              className="btn btn-primary"
              disabled={saving || !transferBatchId}
            >
              {saving ? "Transferring..." : "Confirm Transfer"}
            </button>
          </>
        }
      >
        <Form id="transfer-batch-form" className="form-grid" onSubmit={handleTransferSubmit}>
          <div className="card" style={{ background: "var(--surface-alt)", padding: 12 }}>
            <div style={{ fontSize: "0.8125rem", color: "var(--text-muted)" }}>Current Batch</div>
            <div style={{ fontWeight: 700 }}>
              {transferLearner?.current_batch?.batch_name || "None"}
            </div>
          </div>

          <div className="field">
            <label htmlFor="transfer-batch-select">New Batch</label>
            <Select
              id="transfer-batch-select"
              className="select"
              required
              value={transferBatchId}
              onChange={(e) => setTransferBatchId(e.target.value)}
            >
              <option value="">Select target batch...</option>
              {availableTransferBatches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.batch_name} — {b.course_name}
                </option>
              ))}
            </Select>
          </div>

          {transferLearner?.batch_history && transferLearner.batch_history.length > 0 && (
            <div className="field">
              <label>Batch Assignment History</label>
              <div className="table-wrap">
                <table className="data-table" style={{ minWidth: 0 }}>
                  <thead>
                    <tr>
                      <th>Batch</th>
                      <th>Assigned On</th>
                      <th>State</th>
                    </tr>
                  </thead>
                  <tbody>
                    {transferLearner.batch_history.map((h) => (
                      <tr key={h.id}>
                        <td>{h.batch_name}</td>
                        <td>{h.assignment_date}</td>
                        <td>
                          <span className={`badge ${h.is_active ? "badge-success" : "badge-neutral"}`}>
                            {h.is_active ? "Active" : "Past"}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </Form>
      </Modal>
    </div>
  );
}
