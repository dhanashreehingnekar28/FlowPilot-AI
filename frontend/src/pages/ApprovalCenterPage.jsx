import React, { useEffect, useState } from 'react';
import { CheckCircle2, XCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

export default function ApprovalCenterPage() {
  const { user } = useAuth();
  const [pending, setPending] = useState([]);
  const [notes, setNotes] = useState({});
  const [reasons, setReasons] = useState({});
  const [feedback, setFeedback] = useState('');

  const canReview = user?.role === 'ADMIN' || user?.role === 'REVIEWER';

  const loadPending = () => {
    api.get('/approvals/pending').then((res) => {
      setPending(res.data);
      const initialNotes = {};
      res.data.forEach((r) => {
        initialNotes[r.id] = r.status_note_concise;
      });
      setNotes(initialNotes);
    });
  };

  useEffect(() => {
    loadPending();
  }, []);

  const handleApprove = async (reportId) => {
    setFeedback('');
    try {
      await api.post(`/approvals/${reportId}/approve`, {
        edited_status_note: notes[reportId],
      });
      setFeedback(`Report #${reportId} approved.`);
      loadPending();
    } catch (err) {
      setFeedback(err.response?.data?.detail || 'Approval failed.');
    }
  };

  const handleReject = async (reportId) => {
    setFeedback('');
    try {
      await api.post(`/approvals/${reportId}/reject`, {
        rejection_reason: reasons[reportId] || 'Requires data correction.',
      });
      setFeedback(`Report #${reportId} rejected.`);
      loadPending();
    } catch (err) {
      setFeedback(err.response?.data?.detail || 'Rejection failed.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Human Approval Center</h1>
        <p className="text-sm text-slate-500">
          Reviewers must inspect findings, optionally edit status notes, and approve or reject reports before finalization.
        </p>
      </div>

      {feedback && (
        <div className="p-3.5 rounded-xl bg-blue-50 border border-blue-200 text-blue-900 text-sm font-medium">
          {feedback}
        </div>
      )}

      {!canReview && (
        <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-sm">
          You are signed in as <strong>{user?.role}</strong>. Only <strong>REVIEWER</strong> or <strong>ADMIN</strong> accounts can approve or reject reports.
        </div>
      )}

      <div className="space-y-4">
        {pending.length === 0 ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-sm text-slate-400">
            No reports are currently pending approval.
          </div>
        ) : (
          pending.map((r) => (
            <div key={r.id} className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-base font-bold text-slate-900">
                    Report #{r.id} — {r.filename || `File #${r.file_id}`}
                  </h2>
                  <p className="text-xs text-slate-500">Job #{r.job_id} • Created {new Date(r.created_at).toLocaleString()}</p>
                </div>
                <span className="px-3 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-800">
                  Pending Approval
                </span>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 uppercase mb-1.5">
                  Editable Status Note
                </label>
                <textarea
                  rows={3}
                  disabled={!canReview}
                  value={notes[r.id] || ''}
                  onChange={(e) => setNotes({ ...notes, [r.id]: e.target.value })}
                  className="w-full p-3 rounded-xl border border-slate-200 text-sm focus:border-blue-600 outline-none"
                />
              </div>

              {canReview && (
                <div className="flex flex-wrap items-center gap-3 pt-2">
                  <button
                    onClick={() => handleApprove(r.id)}
                    className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold transition"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    Approve & Finalize
                  </button>
                  <input
                    type="text"
                    placeholder="Rejection reason (required to reject)..."
                    value={reasons[r.id] || ''}
                    onChange={(e) => setReasons({ ...reasons, [r.id]: e.target.value })}
                    className="flex-1 min-w-[220px] px-3 py-2 rounded-xl border border-slate-200 text-xs"
                  />
                  <button
                    onClick={() => handleReject(r.id)}
                    className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-semibold transition"
                  >
                    <XCircle className="w-4 h-4" />
                    Reject
                  </button>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
