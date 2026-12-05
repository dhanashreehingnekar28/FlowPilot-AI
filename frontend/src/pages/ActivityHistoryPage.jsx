import React, { useEffect, useState } from 'react';
import api from '../services/api';

export default function ActivityHistoryPage() {
  const [logs, setLogs] = useState([]);

  useEffect(() => {
    api.get('/dashboard/activity').then((res) => setLogs(res.data));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Activity History</h1>
        <p className="text-sm text-slate-500">Audit trail of uploads, agent runs, exception reviews, and report approvals.</p>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-900 text-white text-xs uppercase">
            <tr>
              <th className="px-5 py-3">ID</th>
              <th className="px-5 py-3">Action</th>
              <th className="px-5 py-3">Entity</th>
              <th className="px-5 py-3">Details</th>
              <th className="px-5 py-3">Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {logs.map((l) => (
              <tr key={l.id} className="hover:bg-slate-50">
                <td className="px-5 py-3 font-mono text-xs text-slate-500">#{l.id}</td>
                <td className="px-5 py-3 font-semibold text-slate-800">{l.action}</td>
                <td className="px-5 py-3 text-slate-600">{l.entity_type} #{l.entity_id}</td>
                <td className="px-5 py-3 text-slate-600">{l.details || '-'}</td>
                <td className="px-5 py-3 text-xs text-slate-400">{new Date(l.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
