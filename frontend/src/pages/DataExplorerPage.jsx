import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bot, FileSpreadsheet, Trash2 } from 'lucide-react';
import api from '../services/api';

export default function DataExplorerPage() {
  const navigate = useNavigate();
  const [files, setFiles] = useState([]);
  const [selectedPreview, setSelectedPreview] = useState(null);

  const loadFiles = () => {
    api.get('/files').then((res) => setFiles(res.data));
  };

  useEffect(() => {
    loadFiles();
  }, []);

  const openPreview = async (fileId) => {
    const res = await api.get(`/files/${fileId}/preview`);
    setSelectedPreview(res.data);
  };

  const deleteFile = async (fileId) => {
    await api.delete(`/files/${fileId}`);
    if (selectedPreview?.file?.id === fileId) setSelectedPreview(null);
    loadFiles();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Data Explorer</h1>
        <p className="text-sm text-slate-500">Inspect uploaded spreadsheets, column types, and record previews.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-4 space-y-2">
          <h2 className="text-sm font-semibold text-slate-800 px-2 pb-2 border-b border-slate-100">
            Uploaded Files ({files.length})
          </h2>
          {files.length === 0 ? (
            <p className="text-xs text-slate-400 p-3">No files uploaded yet.</p>
          ) : (
            files.map((f) => (
              <div
                key={f.id}
                onClick={() => openPreview(f.id)}
                className={`p-3 rounded-xl cursor-pointer flex items-center justify-between transition ${
                  selectedPreview?.file?.id === f.id
                    ? 'bg-blue-50 border border-blue-200'
                    : 'hover:bg-slate-50 border border-transparent'
                }`}
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <FileSpreadsheet className="w-4 h-4 text-blue-700 shrink-0" />
                  <div className="min-w-0">
                    <div className="text-sm font-semibold text-slate-800 truncate">{f.original_filename}</div>
                    <div className="text-[11px] text-slate-500">
                      {f.row_count} rows • {f.column_count} cols
                    </div>
                  </div>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    deleteFile(f.id);
                  }}
                  className="p-1.5 text-slate-400 hover:text-red-600 rounded-lg"
                  title="Delete file"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))
          )}
        </div>

        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 shadow-sm p-5">
          {!selectedPreview ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-400">
              Select a file on the left to inspect its data.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-base font-bold text-slate-900">{selectedPreview.file.original_filename}</h3>
                  <p className="text-xs text-slate-500">
                    Duplicates: {selectedPreview.duplicate_row_count} • Showing first 20 rows
                  </p>
                </div>
                <button
                  onClick={() => navigate(`/agent?fileId=${selectedPreview.file.id}`)}
                  className="flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-900 text-white text-xs font-semibold hover:bg-blue-800"
                >
                  <Bot className="w-4 h-4" />
                  Analyze with AI Agent
                </button>
              </div>

              <div className="overflow-x-auto border border-slate-200 rounded-xl max-h-96">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-900 text-white sticky top-0">
                    <tr>
                      {selectedPreview.file.columns.map((c) => (
                        <th key={c.name} className="px-3 py-2 whitespace-nowrap">
                          {c.name} <span className="text-blue-300 font-normal">({c.detected_type})</span>
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {selectedPreview.preview_rows.map((row, i) => (
                      <tr key={i} className="hover:bg-slate-50">
                        {selectedPreview.file.columns.map((c) => (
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
      </div>
    </div>
  );
}
