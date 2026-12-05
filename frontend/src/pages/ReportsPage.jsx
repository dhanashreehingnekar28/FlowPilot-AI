import React, { useEffect, useState } from 'react';
import { Download, FileText } from 'lucide-react';
import api from '../services/api';

const STATUS_BADGE = {
  'Pending Approval': 'bg-amber-100 text-amber-800',
  Approved: 'bg-emerald-100 text-emerald-800',
  Rejected: 'bg-red-100 text-red-800',
};

export default function ReportsPage() {
  const [reports, setReports] = useState([]);

  useEffect(() => {
    api.get('/reports').then((res) => setReports(res.data));
  }, []);

  const downloadFile = async (reportId, kind, filename) => {
    const res = await api.get(`/reports/${reportId}/download?file_kind=${kind}`, {
      responseType: 'blob',
    });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Generated Reports</h1>
        <p className="text-sm text-slate-500">Download processed Excel workbooks, exception reports, and PDF summaries.</p>
      </div>

      <div className="space-y-4">
        {reports.length === 0 ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-sm text-slate-400">
            No reports generated yet. Run the AI Agent on an uploaded spreadsheet first.
          </div>
        ) : (
          reports.map((r) => (
            <div key={r.id} className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <FileText className="w-5 h-5 text-blue-800" />
                  <div>
                    <h2 className="text-base font-bold text-slate-900">
                      Report #{r.id} — {r.filename || `File #${r.file_id}`}
                    </h2>
                    <p className="text-xs text-slate-500">
                      Job #{r.job_id} • {new Date(r.created_at).toLocaleString()}
                    </p>
                  </div>
                </div>
                <span className={`px-3 py-1 rounded-full text-xs font-semibold ${STATUS_BADGE[r.status] || 'bg-slate-100'}`}>
                  {r.status}
                </span>
              </div>

              <p className="text-sm text-slate-700 bg-slate-50 p-3.5 rounded-xl border border-slate-200/70">
                {r.status_note_concise}
              </p>

              <div className="flex flex-wrap gap-2.5">
                {r.has_processed_excel && (
                  <button
                    onClick={() => downloadFile(r.id, 'processed_excel', `flowpilot_report_${r.id}_processed.xlsx`)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-blue-900 text-white text-xs font-semibold hover:bg-blue-800"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Processed Excel
                  </button>
                )}
                {r.has_exception_excel && (
                  <button
                    onClick={() => downloadFile(r.id, 'exception_excel', `flowpilot_report_${r.id}_exceptions.xlsx`)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-slate-700 text-xs font-semibold hover:bg-slate-50"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Exceptions Excel
                  </button>
                )}
                {r.has_summary_pdf && (
                  <button
                    onClick={() => downloadFile(r.id, 'summary_pdf', `flowpilot_report_${r.id}_summary.pdf`)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-slate-700 text-xs font-semibold hover:bg-slate-50"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Summary PDF
                  </button>
                )}
                {r.has_detailed_pdf && (
                  <button
                    onClick={() => downloadFile(r.id, 'detailed_pdf', `flowpilot_report_${r.id}_detailed.pdf`)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-slate-700 text-xs font-semibold hover:bg-slate-50"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Detailed PDF
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
