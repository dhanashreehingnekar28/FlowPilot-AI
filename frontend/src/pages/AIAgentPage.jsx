import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Bot, CheckCircle2, Play, Sparkles } from 'lucide-react';
import api from '../services/api';

export default function AIAgentPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [files, setFiles] = useState([]);
  const [selectedFileId, setSelectedFileId] = useState(searchParams.get('fileId') || '');
  const [domain, setDomain] = useState('attendance');
  const [enableMl, setEnableMl] = useState(true);
  const [contamination, setContamination] = useState(0.05);
  const [running, setRunning] = useState(false);
  const [jobResult, setJobResult] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.get('/files').then((res) => {
      setFiles(res.data);
      if (!selectedFileId && res.data.length > 0) {
        setSelectedFileId(String(res.data[0].id));
      }
    });
  }, [selectedFileId]);

  const runPipeline = async () => {
    if (!selectedFileId) return;
    setRunning(true);
    setError('');
    setJobResult(null);
    try {
      const runRes = await api.post(`/agent/run/${selectedFileId}`, {
        domain,
        enable_ml: enableMl,
        ml_contamination: Number(contamination),
      });
      const detailsRes = await api.get(`/agent/results/${runRes.data.id}`);
      setJobResult(detailsRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Agent execution failed.');
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">AI Agent Orchestrator</h1>
        <p className="text-sm text-slate-500">
          Execute the 6-stage Python agent pipeline: Reader → Validator → Exception Detector → ML Analyzer → Status Note → Report Generator.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 uppercase mb-1.5">
              Target Spreadsheet
            </label>
            <select
              value={selectedFileId}
              onChange={(e) => setSelectedFileId(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm bg-slate-50"
            >
              {files.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.original_filename} ({f.row_count} rows)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 uppercase mb-1.5">
              Spreadsheet Domain
            </label>
            <select
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-sm bg-slate-50"
            >
              <option value="attendance">Employee Attendance</option>
              <option value="inventory">Inventory</option>
              <option value="sales">Sales</option>
              <option value="finance">Finance</option>
              <option value="general">General / Operational</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 uppercase mb-1.5">
              ML Anomaly Detection
            </label>
            <label className="flex items-center gap-2.5 px-3 py-2.5 rounded-xl border border-slate-200 bg-slate-50 cursor-pointer text-sm">
              <input
                type="checkbox"
                checked={enableMl}
                onChange={(e) => setEnableMl(e.target.checked)}
                className="rounded text-blue-600"
              />
              <span>Enable Isolation Forest</span>
            </label>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 uppercase mb-1.5">
              ML Sensitivity ({Math.round(contamination * 100)}%)
            </label>
            <input
              type="range"
              min="0.01"
              max="0.20"
              step="0.01"
              disabled={!enableMl}
              value={contamination}
              onChange={(e) => setContamination(e.target.value)}
              className="w-full mt-2"
            />
          </div>
        </div>

        <button
          onClick={runPipeline}
          disabled={running || !selectedFileId}
          className="flex items-center gap-2 px-6 py-3 rounded-xl bg-blue-900 hover:bg-blue-800 text-white text-sm font-semibold shadow-md transition disabled:opacity-50"
        >
          {running ? <Bot className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
          {running ? 'Running 6-Stage AI Agent Pipeline...' : 'Run AI Agent Workflow'}
        </button>

        {error && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">{error}</div>
        )}
      </div>

      {jobResult && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-2.5">
              <CheckCircle2 className="w-6 h-6 text-emerald-600" />
              <div>
                <h2 className="text-base font-bold text-slate-900">
                  Job #{jobResult.job.id} — {jobResult.job.status}
                </h2>
                <p className="text-xs text-slate-500">{jobResult.job.current_stage}</p>
              </div>
            </div>
            <div className="flex gap-2.5">
              <button
                onClick={() => navigate(`/exceptions?jobId=${jobResult.job.id}`)}
                className="px-4 py-2 rounded-xl bg-amber-50 text-amber-800 border border-amber-200 text-xs font-semibold hover:bg-amber-100"
              >
                View {jobResult.exceptions_count} Exceptions
              </button>
              <button
                onClick={() => navigate('/approvals')}
                className="px-4 py-2 rounded-xl bg-blue-900 text-white text-xs font-semibold hover:bg-blue-800"
              >
                Go to Approval Center
              </button>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-blue-50/70 border border-blue-200">
            <div className="flex items-center gap-2 text-xs font-bold text-blue-900 uppercase mb-1.5">
              <Sparkles className="w-4 h-4" />
              Generated Status Note
            </div>
            <p className="text-sm text-slate-800 leading-relaxed">{jobResult.status_note_concise}</p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <div className="text-xs text-slate-500">Total Records</div>
              <div className="text-xl font-bold text-slate-900">{jobResult.validation_result.total_rows}</div>
            </div>
            <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200">
              <div className="text-xs text-emerald-700">Normal Records</div>
              <div className="text-xl font-bold text-emerald-800">{jobResult.validation_result.normal_records}</div>
            </div>
            <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200">
              <div className="text-xs text-amber-700">Flagged Records</div>
              <div className="text-xl font-bold text-amber-800">{jobResult.validation_result.flagged_records}</div>
            </div>
            <div className="p-3.5 rounded-xl bg-indigo-50 border border-indigo-200">
              <div className="text-xs text-indigo-700">ML Anomalies</div>
              <div className="text-xl font-bold text-indigo-800">{jobResult.validation_result.ml_anomalies_count}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
