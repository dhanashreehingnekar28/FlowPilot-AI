import React, { useEffect, useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

export default function SettingsPage() {
  const { user } = useAuth();
  const [rules, setRules] = useState([]);
  const [name, setName] = useState('');
  const [domain, setDomain] = useState('general');
  const [columnName, setColumnName] = useState('');
  const [ruleType, setRuleType] = useState('required');
  const [severity, setSeverity] = useState('High');

  const isAdmin = user?.role === 'ADMIN';

  const loadRules = () => {
    api.get('/rules').then((res) => setRules(res.data));
  };

  useEffect(() => {
    loadRules();
  }, []);

  const createRule = async (e) => {
    e.preventDefault();
    await api.post('/rules', {
      name,
      domain,
      column_name: columnName,
      rule_type: ruleType,
      severity,
      parameters: {},
      is_active: true,
    });
    setName('');
    setColumnName('');
    loadRules();
  };

  const deleteRule = async (id) => {
    await api.delete(`/rules/${id}`);
    loadRules();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settings & Validation Rules</h1>
        <p className="text-sm text-slate-500">Configure business validation rules applied by Agent 2.</p>
      </div>

      {isAdmin && (
        <form onSubmit={createRule} className="bg-white rounded-2xl border border-slate-200 p-5 grid grid-cols-1 md:grid-cols-6 gap-3 items-end">
          <div className="md:col-span-2">
            <label className="block text-xs font-semibold text-slate-600 mb-1">Rule Name</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Require Department"
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Domain</label>
            <select value={domain} onChange={(e) => setDomain(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-slate-50">
              <option value="general">general</option>
              <option value="attendance">attendance</option>
              <option value="inventory">inventory</option>
              <option value="sales">sales</option>
              <option value="finance">finance</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Column</label>
            <input
              type="text"
              required
              value={columnName}
              onChange={(e) => setColumnName(e.target.value)}
              placeholder="Column_Name"
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Rule Type</label>
            <select value={ruleType} onChange={(e) => setRuleType(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-slate-50">
              <option value="required">required</option>
              <option value="unique">unique</option>
              <option value="min_max">min_max</option>
              <option value="allowed_values">allowed_values</option>
              <option value="regex">regex</option>
            </select>
          </div>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-blue-900 text-white text-sm font-semibold hover:bg-blue-800"
          >
            <Plus className="w-4 h-4" />
            Add Rule
          </button>
        </form>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-900 text-white text-xs uppercase">
            <tr>
              <th className="px-4 py-3">Rule</th>
              <th className="px-4 py-3">Domain</th>
              <th className="px-4 py-3">Column</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Severity</th>
              {isAdmin && <th className="px-4 py-3">Action</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rules.map((r) => (
              <tr key={r.id} className="hover:bg-slate-50">
                <td className="px-4 py-3 font-semibold text-slate-800">{r.name}</td>
                <td className="px-4 py-3 text-slate-600">{r.domain}</td>
                <td className="px-4 py-3 font-mono text-xs">{r.column_name}</td>
                <td className="px-4 py-3 text-slate-600">{r.rule_type}</td>
                <td className="px-4 py-3 font-medium">{r.severity}</td>
                {isAdmin && (
                  <td className="px-4 py-3">
                    <button onClick={() => deleteRule(r.id)} className="text-slate-400 hover:text-red-600">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
