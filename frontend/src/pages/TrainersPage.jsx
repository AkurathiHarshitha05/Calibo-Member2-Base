import { useCallback, useEffect, useState } from "react";
import { batchesApi, trainersApi } from "../api/client";
import DataTable from "../components/DataTable";
import Modal from "../components/Modal";
import { Form, Select, DatePicker, Loading } from "../components";
import { useToast } from "../context/ToastContext";

const EMPTY_FORM = {
  full_name: "",
  email: "",
  password: "",
  mobile: "",
  is_active: true,
};

export default function TrainersPage() {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const [drawerTrainer, setDrawerTrainer] = useState(null);
  const [allBatches, setAllBatches] = useState([]);
  const [batchSearch, setBatchSearch] = useState("");
  const [selectedBatchIds, setSelectedBatchIds] = useState([]);
  const [assignSaving, setAssignSaving] = useState(false);

  const loadTrainers = useCallback(async () => {
    setLoading(true);
    try {
      const res = await trainersApi.list({ page, size: 10 });
      setItems(res.items || []);
      setPages(res.pages || 1);
      setTotal(res.total || 0);
    } catch (err) {
      showToast(err.message || "Failed to load trainers", "error");
    } finally {
      setLoading(false);
    }
  }, [page, showToast]);

  useEffect(() => {
    loadTrainers();
  }, [loadTrainers]);

  function openCreate() {
    setEditing(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setModalOpen(true);
  }

  function openEdit(trainer) {
    setEditing(trainer);
    setForm({
      full_name: trainer.full_name,
      email: trainer.email,
      password: "",
      mobile: trainer.mobile || "",
      is_active: trainer.is_active,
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
        await trainersApi.update(editing.id, {
          full_name: form.full_name.trim(),
          mobile: form.mobile.trim() || null,
          is_active: form.is_active,
        });
        showToast("Trainer updated", "success");
      } else {
        if (form.password.length < 8) {
          setFormError("Password must be at least 8 characters.");
          setSaving(false);
          return;
        }
        await trainersApi.create({
          full_name: form.full_name.trim(),
          email: form.email.trim(),
          password: form.password,
          mobile: form.mobile.trim() || null,
        });
        showToast("Trainer registered", "success");
      }
      setModalOpen(false);
      loadTrainers();
    } catch (err) {
      setFormError(err.message || "Failed to save trainer");
    } finally {
      setSaving(false);
    }
  }

  async function handleToggleStatus(trainer) {
    try {
      await trainersApi.toggleStatus(trainer.id, !trainer.is_active);
      showToast(
        `${trainer.full_name} marked ${!trainer.is_active ? "active" : "inactive"}`,
        "success"
      );
      loadTrainers();
    } catch (err) {
      showToast(err.message || "Failed to update status", "error");
    }
  }

  async function openAssignDrawer(trainer) {
    setDrawerTrainer(trainer);
    setBatchSearch("");
    setSelectedBatchIds((trainer.assigned_batches || []).map((b) => b.id));
    try {
      const res = await batchesApi.list({ page: 1, size: 100, status: "active" });
      setAllBatches(res.items || []);
    } catch (err) {
      showToast(err.message || "Failed to load batches", "error");
    }
  }

  function toggleBatchSelection(batchId) {
    setSelectedBatchIds((prev) =>
      prev.includes(batchId) ? prev.filter((id) => id !== batchId) : [...prev, batchId]
    );
  }

  async function handleAssignSubmit() {
    if (!drawerTrainer || selectedBatchIds.length === 0) {
      showToast("Select at least one batch", "error");
      return;
    }
    setAssignSaving(true);
    try {
      await trainersApi.assignBatches(drawerTrainer.id, selectedBatchIds);
      showToast("Batches assigned to trainer", "success");
      setDrawerTrainer(null);
      loadTrainers();
    } catch (err) {
      showToast(err.message || "Failed to assign batches", "error");
    } finally {
      setAssignSaving(false);
    }
  }

  const filteredBatches = allBatches.filter((b) =>
    `${b.batch_name} ${b.course_name}`.toLowerCase().includes(batchSearch.trim().toLowerCase())
  );

  const columns = [
    { key: "full_name", header: "Name" },
    { key: "email", header: "Email" },
    { key: "mobile", header: "Mobile", render: (row) => row.mobile || "—" },
    {
      key: "assigned_batches",
      header: "Assigned Batches",
      render: (row) =>
        row.assigned_batches && row.assigned_batches.length > 0 ? (
          <div className="pill-list">
            {row.assigned_batches.map((b) => (
              <span key={b.id} className="badge badge-neutral">
                {b.batch_name}
              </span>
            ))}
          </div>
        ) : (
          <span style={{ color: "var(--text-muted)" }}>None</span>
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
            onClick={() => openAssignDrawer(row)}
          >
            Assign Batches
          </button>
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

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Trainer Management</h1>
          <p className="page-subtitle">Register trainers, manage status, and assign batches</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          + Register Trainer
        </button>
      </div>

      <DataTable
        columns={columns}
        rows={items}
        loading={loading}
        emptyMessage="No trainers registered yet."
        page={page}
        pages={pages}
        total={total}
        onPageChange={setPage}
      />

      <Modal
        open={modalOpen}
        title={editing ? "Edit Trainer" : "Register Trainer"}
        onClose={() => setModalOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" form="trainer-form" className="btn btn-primary" disabled={saving}>
              {saving ? "Saving..." : editing ? "Save Changes" : "Register"}
            </button>
          </>
        }
      >
        <Form id="trainer-form" className="form-grid" onSubmit={handleSave}>
          {formError && <div className="form-error-banner">{formError}</div>}

          <div className="field">
            <label htmlFor="trainer-name">Full Name</label>
            <input
              id="trainer-name"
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
                <label htmlFor="trainer-email">Email</label>
                <input
                  id="trainer-email"
                  type="email"
                  className="input"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </div>

              <div className="field">
                <label htmlFor="trainer-password">Password</label>
                <input
                  id="trainer-password"
                  type="password"
                  className="input"
                  required
                  minLength={8}
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                />
              </div>
            </>
          )}

          <div className="field">
            <label htmlFor="trainer-mobile">Mobile (optional)</label>
            <input
              id="trainer-mobile"
              className="input"
              maxLength={20}
              value={form.mobile}
              onChange={(e) => setForm({ ...form, mobile: e.target.value })}
            />
          </div>
        </Form>
      </Modal>

      <Modal
        open={Boolean(drawerTrainer)}
        variant="drawer"
        title={`Assign Batches — ${drawerTrainer?.full_name || ""}`}
        onClose={() => setDrawerTrainer(null)}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setDrawerTrainer(null)}
            >
              Cancel
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={assignSaving}
              onClick={handleAssignSubmit}
            >
              {assignSaving ? "Assigning..." : "Assign Selected"}
            </button>
          </>
        }
      >
        <div className="form-grid">
          <input
            type="search"
            className="input"
            placeholder="Search active batches..."
            value={batchSearch}
            onChange={(e) => setBatchSearch(e.target.value)}
          />
          <div className="checklist">
            {filteredBatches.length === 0 ? (
              <div className="empty-state">No active batches found.</div>
            ) : (
              filteredBatches.map((batch) => (
                <label key={batch.id} className="checklist-item">
                  <input
                    type="checkbox"
                    checked={selectedBatchIds.includes(batch.id)}
                    onChange={() => toggleBatchSelection(batch.id)}
                  />
                  <div>
                    <div style={{ fontWeight: 600 }}>{batch.batch_name}</div>
                    <div style={{ fontSize: "0.8125rem", color: "var(--text-muted)" }}>
                      {batch.course_name} ({batch.start_date} → {batch.end_date})
                    </div>
                  </div>
                </label>
              ))
            )}
          </div>
        </div>
      </Modal>
    </div>
  );
}
