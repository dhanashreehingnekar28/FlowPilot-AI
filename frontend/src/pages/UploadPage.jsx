import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bot, CheckCircle2, FileSpreadsheet, UploadCloud, XCircle } from 'lucide-react';
import api from '../services/api';

export default function UploadPage() {
  const navigate = useNavigate();
  const [dragging, setDragging] = useState(false);
  const [progress, setProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [preview, setPreview] = useState(null);

  const fetchPreview = async (fileId, sheet = null) => {
    const url = sheet ? `/files/${fileId}/preview?sheet=${encodeURIComponent(sheet)}` : `/files/${fileId}/preview`;
    const res = await api.get(url);
    setPreview(res.data);
  };

  const handleFile = async (file) => {
    if (!file) return;
    setError('');
    setUploading(true);
    setProgress(0);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await api.post('/files/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (e) => {
          if (e.total) setProgress(Math.round((e.loaded * 100) / e.total));
        },
      });
      await fetchPreview(res.data.id);
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const loadSample = async (sampleName) => {
    setError('');
    setUploading(true);
    try {
      const res = await api.post(`/files/load-sample/${sampleName}`);
      await fetchPreview(res.data.id);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load sample dataset.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Upload Spreadsheet</h1>
          <p className="text-sm text-slate-500">Upload .xlsx or .csv files or load a built-in sample dataset.</p>
        </div>
        <div className="flex gap-2.5">
          <button
            onClick={() => loadSample('attendance')}
            className="px-3.5 py-2 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-xs font-semibold text-slate-700 shadow-sm transition"
          >
            Load Attendance Sample (CSV)
          </button>
          <button
            onClick={() => loadSample('inventory')}
            className="px-3.5 py-2 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-xs font-semibold text-slate-700 shadow-sm transition"
          >
            Load Inventory Sample (XLSX)
          </button>
        </div>
      </div>

      {/* Dropzone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFile(e.dataTransfer.files[0]);
        }}
        className={`border-2 border-dashed rounded-2xl p-10 text-center transition bg-white ${
          dragging ? 'border-blue-600 bg-blue-50/40' : 'border-slate-300'
        }`}
      >
        <UploadCloud className="w-10 h-10 text-blue-700 mx-auto mb-3" />
        <p className="text-sm font-semibold text-slate-800">
          Drag and drop your Excel (.xlsx) or CSV (.csv) file here
        </p>
        <p className="text-xs text-slate-500 mt-1 mb-4">Maximum size: 20 MB. Macros and formulas are never executed.</p>
        <label className="inline-block px-5 py-2.5 rounded-xl bg-blue-900 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer transition">
          Browse File
          <input
            type="file"
            accept=".xlsx,.csv"
            className="hidden"
            onChange={(e) => handleFile(e.target.files[0])}
          />
        </label>

        {uploading && (
          <div className="mt-5 max-w-md mx-auto">
            <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
              <div className="h-full bg-blue-600 transition-all" style={{ width: `${progress}%` }} />
            </div>
            <p className="text-xs text-slate-500 mt-1">Uploading & parsing... {progress}%</p>
          </div>
        )}
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm flex items-center gap-2">
          <XCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {preview && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <CheckCircle2 className="w-6 h-6 text-emerald-600" />
              <div>
                <h2 className="text-base font-bold text-slate-900">{preview.file.original_filename}</h2>
                <p className="text-xs text-slate-500">
                  {preview.file.row_count} rows • {preview.file.column_count} columns • {preview.duplicate_row_count} duplicate rows
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              {preview.file.sheet_names?.length > 1 && (
                <select
                  value={preview.file.selected_sheet || ''}
                  onChange={(e) => fetchPreview(preview.file.id, e.target.value)}
                  className="px-3 py-2 rounded-xl border border-slate-200 text-sm bg-slate-50"
                >
                  {preview.file.sheet_names.map((s) => (
                    <option key={s} value={s}>
                      Sheet: {s}
                    </option>
                  ))}
                </select>
              )}
              <button
                onClick={() => navigate(`/agent?fileId=${preview.file.id}`)}
                className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-blue-900 hover:bg-blue-800 text-white text-sm font-semibold transition"
              >
                <Bot className="w-4 h-4" />
                Run AI Agent
              </button>
            </div>
          </div>

          {/* Column summary */}
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3">
            {preview.file.columns.map((col) => (
              <div key={col.name} className="p-3 rounded-xl bg-slate-50 border border-slate-200/70">
                <div className="text-xs font-semibold text-slate-800 truncate" title={col.name}>
                  {col.name}
                </div>
                <div className="text-[11px] text-blue-700 font-medium mt-0.5">{col.detected_type}</div>
                <div className="text-[11px] text-slate-500">Missing: {col.missing_count}</div>
              </div>
            ))}
          </div>

          {/* First 20 rows preview */}
          <div className="overflow-x-auto border border-slate-200 rounded-xl">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-900 text-white">
                <tr>
                  {preview.file.columns.map((c) => (
                    <th key={c.name} className="px-3 py-2.5 font-semibold whitespace-nowrap">
                      {c.name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {preview.preview_rows.map((row, idx) => (
                  <tr key={idx} className="hover:bg-slate-50">
                    {preview.file.columns.map((c) => (
                      <td key={c.name} className="px-3 py-2 whitespace-nowrap text-slate-700">
                        {row[c.name] === null || row[c.name] === undefined ? (
                          <span className="text-red-500 italic">NULL</span>
                        ) : (
                          String(row[c.name])
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
