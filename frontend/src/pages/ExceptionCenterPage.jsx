import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Check, Search } from 'lucide-react';
import api from '../services/api';

const SEVERITY_BADGE = {
  Critical: 'bg-red-100 text-red-800 border-red-200',
  High: 'bg-orange-100 text-orange-800 border-orange-200',
  Medium: 'bg-amber-100 text-amber-800 border-amber-200',
  Low: 'bg-blue-100 text-blue-800 border-blue-200',
  Informational: 'bg-slate-100 text-slate-700 border-slate-200',
};

export default function ExceptionCenterPage() {
  const [searchParams] = useSearchParams();
  const [exceptions, setExceptions] = useState([]);
  const [severity, setSeverity] = useState('');
  const [reviewStatus, setReviewStatus] = useState('');
  const [search, setSearch] = useState(searchParams.get('search') || '');
  const jobId = searchParams.get('jobId') || '';

  const loadExceptions = () => {
    const params = {};
    if (jobId) params.job_id = jobId;
    if (severity) params.severity = severity;
    if (reviewStatus) params.review_status = reviewStatus;
    if (search) params.search = search;
    api.get('/exceptions', { params }).then((res) => setExceptions(res.data));
  };

  useEffect(() => {
    loadExceptions();
  }, [severity, reviewStatus, jobId]);

  const markReviewed = async (id) => {
    await api.patch(`/exceptions/${id}/review`, { review_status: 'Reviewed' });
    loadExceptions();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Exception Center</h1>
        <p className="text-sm text-slate-500">Filter, inspect, and review rule-based exceptions and ML statistical anomalies.</p>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadExceptions()}
            placeholder="Search by column, type, or explanation..."
            className="w-full pl-9 pr-4 py-2 rounded-xl border border-slate-200 text-sm"
          />
        </div>
        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-200 text-sm bg-slate-50"
        >
          <option value="">All Severities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
          <option value="Informational">Informational</option>
        </select>
        <select
          value={reviewStatus}
          onChange={(e) => setReviewStatus(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-200 text-sm bg-slate-50"
        >
          <option value="">All Statuses</option>
          <option value="Pending">Pending</option>
          <option value="Reviewed">Reviewed</option>
        </select>
        <button
          onClick={loadExceptions}
          className="px-4 py-2 rounded-xl bg-blue-900 text-white text-sm font-semibold hover:bg-blue-800"
        >
          Apply
        </button>
      </div>

      {/* Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-900 text-white text-xs uppercase">
              <tr>
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">Row</th>
                <th className="px-4 py-3">Column</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Explanation</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {exceptions.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-400">
                    No exceptions match the current filters.
                  </td>
                </tr>
              ) : (
                exceptions.map((ex) => (
                  <tr key={ex.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs text-slate-500">#{ex.id}</td>
                    <td className="px-4 py-3 font-semibold">{ex.row_number ?? '-'}</td>
                    <td className="px-4 py-3 text-slate-700">{ex.column_name || '-'}</td>
                    <td className="px-4 py-3 font-medium text-slate-800">{ex.exception_type}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${SEVERITY_BADGE[ex.severity] || ''}`}>
                        {ex.severity}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600 max-w-md">{ex.explanation}</td>
                    <td className="px-4 py-3 text-xs font-semibold text-slate-700">{ex.review_status}</td>
                    <td className="px-4 py-3">
                      {ex.review_status === 'Pending' && (
                        <button
                          onClick={() => markReviewed(ex.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-700 hover:bg-emerald-100 text-xs font-semibold"
                        >
                          <Check className="w-3.5 h-3.5" />
                          Mark Reviewed
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
