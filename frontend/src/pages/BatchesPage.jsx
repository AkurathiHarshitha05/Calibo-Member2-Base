import { useCallback, useEffect, useState } from "react";
import { batchesApi } from "../api/client";
import DataTable from "../components/DataTable";
import Modal from "../components/Modal";
import { Form, Select, DatePicker, Loading } from "../components";
import { useToast } from "../context/ToastContext";

const EMPTY_FORM = {
  batch_name: "",
  course_name: "",
  start_date: "",
  end_date: "",
  status: "active",
};

export default function BatchesPage() {
  const { showToast } = useToast();
  const [items, setItems] = useState([]);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState("");
  const [courseSearch, setCourseSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const loadBatches = useCallback(async () => {
    setLoading(true);
    try {
      const res = await batchesApi.list({
        page,
        size: 10,
        status: statusFilter,
        course_name: courseSearch.trim(),
      });
      setItems(res.items || []);
      setPages(res.pages || 1);
      setTotal(res.total || 0);
    } catch (err) {
      showToast(err.message || "Failed to load batches", "error");
    } finally {
      setLoading(false);
    }
  }, [page, statusFilter, courseSearch, showToast]);

  useEffect(() => {
    loadBatches();
  }, [loadBatches]);

  function openCreate() {
    setEditing(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setModalOpen(true);
  }

  function openEdit(batch) {
    setEditing(batch);
    setForm({
      batch_name: batch.batch_name,
      course_name: batch.course_name,
      start_date: batch.start_date,
      end_date: batch.end_date,
      status: batch.status,
    });
    setFormError("");
    setModalOpen(true);
  }

  async function handleSave(e) {
    e.preventDefault();
    setFormError("");

    if (!form.batch_name.trim() || !form.course_name.trim()) {
      setFormError("Batch name and course name are required.");
      return;
    }
    if (!form.start_date || !form.end_date || form.end_date <= form.start_date) {
      setFormError("End date must be after start date.");
      return;
    }

    setSaving(true);
    try {
      if (editing) {
        await batchesApi.update(editing.id, {
          batch_name: form.batch_name.trim(),
          course_name: form.course_name.trim(),
          start_date: form.start_date,
          end_date: form.end_date,
          status: form.status,
        });
        showToast("Batch updated", "success");
      } else {
        await batchesApi.create({
          batch_name: form.batch_name.trim(),
          course_name: form.course_name.trim(),
          start_date: form.start_date,
          end_date: form.end_date,
        });
        showToast("Batch created", "success");
      }
      setModalOpen(false);
      loadBatches();
    } catch (err) {
      setFormError(err.message || "Failed to save batch");
    } finally {
      setSaving(false);
    }
  }

  const columns = [
    { key: "batch_name", header: "Batch Name" },
    { key: "course_name", header: "Course" },
    {
      key: "dates",
      header: "Duration",
      render: (row) => `${row.start_date} → ${row.end_date}`,
    },
    {
      key: "status",
      header: "Status",
      render: (row) => (
        <span
          className={`badge ${
            row.status === "active"
              ? "badge-success"
              : row.status === "completed"
              ? "badge-neutral"
              : "badge-warning"
          }`}
        >
          {row.status}
        </span>
      ),
    },
    {
      key: "counts",
      header: "Assigned",
      render: (row) => `${row.trainer_count} trainers / ${row.learner_count} learners`,
    },
    {
      key: "actions",
      header: "Actions",
      render: (row) => (
        <div className="row-actions">
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => openEdit(row)}>
            Edit
          </button>
        </div>
      ),
    },
  ];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Batch Management</h1>
          <p className="page-subtitle">Create, filter, and update training batches</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          + Create Batch
        </button>
      </div>

      <div className="filters-bar">
        <select
          aria-label="Filter by status"
          className="select"
          style={{ maxWidth: 200 }}
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="completed">Completed</option>
          <option value="inactive">Inactive</option>
        </select>

        <input
          type="search"
          aria-label="Search by course"
          className="input"
          style={{ maxWidth: 280 }}
          placeholder="Search course name..."
          value={courseSearch}
          onChange={(e) => {
            setCourseSearch(e.target.value);
            setPage(1);
          }}
        />
      </div>

      <DataTable
        columns={columns}
        rows={items}
        loading={loading}
        emptyMessage="No batches match the current filters."
        page={page}
        pages={pages}
        total={total}
        onPageChange={setPage}
      />

      <Modal
        open={modalOpen}
        title={editing ? "Edit Batch" : "Create Batch"}
        onClose={() => setModalOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" form="batch-form" className="btn btn-primary" disabled={saving}>
              {saving ? "Saving..." : editing ? "Save Changes" : "Create Batch"}
            </button>
          </>
        }
      >
        <Form id="batch-form" className="form-grid" onSubmit={handleSave}>
          {formError && <div className="form-error-banner">{formError}</div>}

          <div className="field">
            <label htmlFor="batch-name">Batch Name</label>
            <input
              id="batch-name"
              className="input"
              required
              maxLength={100}
              value={form.batch_name}
              onChange={(e) => setForm({ ...form, batch_name: e.target.value })}
              placeholder="e.g. AI-2026-A"
            />
          </div>

          <div className="field">
            <label htmlFor="course-name">Course Name</label>
            <input
              id="course-name"
              className="input"
              required
              maxLength={100}
              value={form.course_name}
              onChange={(e) => setForm({ ...form, course_name: e.target.value })}
              placeholder="e.g. GenAI B.Tech"
            />
          </div>

          <div className="field">
            <label htmlFor="start-date">Start Date</label>
            <DatePicker
              id="start-date"
              required
              value={form.start_date}
              onChange={(e) => setForm({ ...form, start_date: e.target.value })}
            />
          </div>

          <div className="field">
            <label htmlFor="end-date">End Date</label>
            <DatePicker
              id="end-date"
              required
              value={form.end_date}
              onChange={(e) => setForm({ ...form, end_date: e.target.value })}
            />
          </div>

          {editing && (
            <div className="field">
              <label htmlFor="batch-status">Status</label>
              <Select
                id="batch-status"
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value })}
              >
                <option value="active">Active</option>
                <option value="completed">Completed</option>
                <option value="inactive">Inactive</option>
              </Select>
            </div>
          )}
        </Form>
      </Modal>
    </div>
  );
}
