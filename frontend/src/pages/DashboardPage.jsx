import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ClipboardCheck,
  CloudUpload,
  FileSpreadsheet,
  Plus,
  ShieldAlert,
  Table2,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

const SEVERITY_COLORS = {
  Critical: '#dc2626',
  High: '#ea580c',
  Medium: '#d97706',
  Low: '#2563eb',
  Informational: '#3b82f6',
};

function getGreeting() {
  const hour = new Date().getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 18) return 'Good afternoon';
  return 'Good evening';
}

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [activity, setActivity] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get('/dashboard/stats'), api.get('/dashboard/activity')])
      .then(([statsRes, actRes]) => {
        setStats(statsRes.data);
        setActivity(actRes.data);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-14 bg-slate-200/70 rounded-2xl w-1/3" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 bg-slate-200/70 rounded-2xl" />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-72 bg-slate-200/70 rounded-2xl" />
          ))}
        </div>
      </div>
    );
  }

  const cards = stats?.cards || {};
  const kpiItems = [
    {
      label: 'Total Files Processed',
      sub: 'Uploaded workbooks & CSVs',
      value: cards.total_files_processed ?? 0,
      icon: FileSpreadsheet,
      color: 'text-blue-700 bg-blue-50 ring-blue-100',
    },
    {
      label: 'Records Analyzed',
      sub: `${cards.processing_success_rate ?? 100}% pipeline success`,
      value: cards.total_records_analyzed ?? 0,
      icon: Table2,
      color: 'text-indigo-700 bg-indigo-50 ring-indigo-100',
    },
    {
      label: 'Exceptions Detected',
      sub: `${cards.critical_exceptions ?? 0} critical issues`,
      value: cards.exceptions_detected ?? 0,
      icon: ShieldAlert,
      color: 'text-amber-700 bg-amber-50 ring-amber-100',
    },
    {
      label: 'Pending Approvals',
      sub: 'Awaiting human sign-off',
      value: cards.pending_approvals ?? 0,
      icon: ClipboardCheck,
      color: 'text-emerald-700 bg-emerald-50 ring-emerald-100',
    },
  ];

  const firstName = user?.full_name?.split(' ')[0] || 'there';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            {getGreeting()}, {firstName}
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Here&apos;s an overview of your workflow automation activity.
          </p>
        </div>
        <button
          onClick={() => navigate('/upload')}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-blue-900 hover:bg-blue-800 text-white text-sm font-semibold shadow-sm transition"
        >
          <Plus className="w-4 h-4" />
          Upload Spreadsheet
        </button>
      </div>

      {/* 4-Column KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {kpiItems.map(({ label, sub, value, icon: Icon, color }) => (
          <div
            key={label}
            className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-xs hover:shadow-md transition-shadow"
          >
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                {label}
              </span>
              <span className={`p-2 rounded-xl ring-1 ${color}`}>
                <Icon className="w-4 h-4" />
              </span>
            </div>
            <div className="text-3xl font-bold text-slate-900 tracking-tight">{value}</div>
            <div className="text-xs text-slate-500 mt-1">{sub}</div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-xs">
          <h2 className="text-sm font-semibold text-slate-800 mb-4">Exception Severity Breakdown</h2>
          <div className="h-64">
            {stats?.exception_distribution?.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={stats.exception_distribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={48}
                    outerRadius={80}
                    paddingAngle={3}
                  >
                    {stats.exception_distribution.map((entry, idx) => (
                      <Cell key={idx} fill={SEVERITY_COLORS[entry.name] || '#64748b'} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend verticalAlign="bottom" height={32} iconType="circle" />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-xs text-slate-400">
                <CloudUpload className="w-8 h-8 text-slate-300 mb-2" />
                No exceptions recorded yet.
              </div>
            )}
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-xs">
          <h2 className="text-sm font-semibold text-slate-800 mb-4">Processing Activity</h2>
          <div className="h-64">
            {stats?.processing_activity?.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={stats.processing_activity}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748b' }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#64748b' }} />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="jobs"
                    name="Jobs"
                    stroke="#1e3a8a"
                    strokeWidth={2.5}
                    dot={{ r: 4, fill: '#1e3a8a' }}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No processing jobs yet.
              </div>
            )}
          </div>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-xs">
          <h2 className="text-sm font-semibold text-slate-800 mb-4">Exception Distribution by Category</h2>
          <div className="h-64">
            {stats?.exception_categories?.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.exception_categories}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="category" tick={{ fontSize: 11, fill: '#64748b' }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#64748b' }} />
                  <Tooltip />
                  <Bar dataKey="count" name="Exceptions" fill="#2563eb" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No exception categories yet.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Activity Table */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-800">Recent Processing & Audit Activity</h2>
          <button
            onClick={() => navigate('/history')}
            className="text-xs font-semibold text-blue-700 hover:text-blue-900"
          >
            View all →
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50/80 text-xs uppercase text-slate-500 border-b border-slate-100">
              <tr>
                <th className="px-5 py-3 font-semibold">Action</th>
                <th className="px-5 py-3 font-semibold">Entity</th>
                <th className="px-5 py-3 font-semibold">Details</th>
                <th className="px-5 py-3 font-semibold">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {activity.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-5 py-8 text-center text-slate-400 text-xs">
                    No activity recorded yet. Upload a spreadsheet to begin.
                  </td>
                </tr>
              ) : (
                activity.slice(0, 8).map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="px-5 py-3 font-medium text-slate-800">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-slate-100 text-slate-700">
                        {item.action}
                      </span>
                    </td>
                    <td className="px-5 py-3 text-slate-600 text-xs font-mono">
                      {item.entity_type} #{item.entity_id}
                    </td>
                    <td className="px-5 py-3 text-slate-600 text-xs">{item.details || '-'}</td>
                    <td className="px-5 py-3 text-slate-400 text-xs whitespace-nowrap">
                      {new Date(item.created_at).toLocaleString()}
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
