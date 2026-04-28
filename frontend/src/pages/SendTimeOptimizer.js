import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Clock, TrendingUp, Sparkles, Download } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts';

export default function SendTimeOptimizer() {
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);

  useEffect(() => { fetchAnalysis(); }, []);

  const fetchAnalysis = async () => {
    try {
      const { data } = await api.get('/send-time/analysis');
      setAnalysis(data);
    } catch (e) { console.error(e); }
    setLoading(false);
  };

  const exportReport = async () => {
    setExporting(true);
    try {
      const response = await api.post('/reports/generate', { type: 'overview' }, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'nextcore_analytics_report.pdf');
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) { console.error(e); }
    setExporting(false);
  };

  if (loading) return <div className="flex items-center justify-center h-64" style={{ color: 'var(--nc-text-muted)' }}>Analyzing send times...</div>;

  return (
    <div className="animate-fade-in" data-testid="send-time-page">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Smart Send-Time Optimizer</h1>
          <p className="text-sm" style={{ color: 'var(--nc-text-muted)' }}>AI-powered analysis of {analysis?.total_emails_analyzed || 0} emails to find optimal send times</p>
        </div>
        <button onClick={exportReport} disabled={exporting} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-black transition-all hover:brightness-110" style={{ background: 'var(--nc-gold)' }} data-testid="export-report-btn">
          <Download size={16} /> {exporting ? 'Generating...' : 'Export Dashboard PDF'}
        </button>
      </div>

      {/* Recommendations */}
      {analysis?.recommendations?.length > 0 && (
        <div className="p-5 rounded-xl mb-6" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="recommendations-section">
          <div className="flex items-center gap-2 mb-3">
            <Sparkles size={16} style={{ color: 'var(--nc-gold)' }} />
            <h2 className="font-bold">AI Recommendations</h2>
          </div>
          <div className="space-y-2">
            {analysis.recommendations.map((r, i) => (
              <div key={i} className="flex items-start gap-2 text-sm">
                <span className="w-5 h-5 rounded-full flex items-center justify-center text-xs font-bold shrink-0" style={{ background: 'rgba(212,168,67,0.15)', color: 'var(--nc-gold)' }}>{i + 1}</span>
                <span>{r}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Best Send Times */}
      {analysis?.best_hours?.length > 0 && (
        <div className="grid grid-cols-5 gap-3 mb-6">
          {analysis.best_hours.slice(0, 5).map((h, i) => (
            <div key={h.hour} className="p-4 rounded-xl text-center" style={{ background: 'var(--nc-surface)', border: i === 0 ? '2px solid var(--nc-gold)' : '1px solid var(--nc-border)' }} data-testid={`best-hour-${h.hour}`}>
              {i === 0 && <div className="text-xs font-bold mb-1" style={{ color: 'var(--nc-gold)' }}>BEST TIME</div>}
              <div className="text-2xl font-bold">{h.label}</div>
              <div className="text-xs mt-1" style={{ color: 'var(--nc-text-muted)' }}>{h.sent} emails</div>
              <div className="text-xs mt-1" style={{ color: 'var(--nc-green)' }}>Score: {h.engagement_score}</div>
              <div className="flex justify-center gap-2 mt-2 text-xs">
                <span style={{ color: 'var(--nc-blue)' }}>{h.open_rate}% open</span>
                <span style={{ color: 'var(--nc-gold)' }}>{h.click_rate}% click</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Hourly Engagement Chart */}
      <div className="p-5 rounded-xl mb-6" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="hourly-chart">
        <h2 className="font-bold mb-4">Hourly Engagement Score</h2>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={analysis?.hourly_data || []}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--nc-border)" />
            <XAxis dataKey="label" tick={{ fill: 'var(--nc-text-muted)', fontSize: 10 }} interval={1} />
            <YAxis tick={{ fill: 'var(--nc-text-muted)', fontSize: 10 }} />
            <Tooltip contentStyle={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', borderRadius: '8px', color: 'var(--nc-text)' }} />
            <Bar dataKey="engagement_score" fill="var(--nc-gold)" radius={[3, 3, 0, 0]} name="Engagement Score" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Day of Week */}
      <div className="grid grid-cols-2 gap-4">
        <div className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="daily-chart">
          <h2 className="font-bold mb-4">Day of Week Performance</h2>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={analysis?.daily_data || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--nc-border)" />
              <XAxis dataKey="name" tick={{ fill: 'var(--nc-text-muted)', fontSize: 10 }} />
              <YAxis tick={{ fill: 'var(--nc-text-muted)', fontSize: 10 }} />
              <Tooltip contentStyle={{ background: 'var(--nc-surface-2)', border: '1px solid var(--nc-border)', borderRadius: '8px', color: 'var(--nc-text)' }} />
              <Bar dataKey="open_rate" fill="var(--nc-blue)" name="Open Rate %" radius={[3, 3, 0, 0]} />
              <Bar dataKey="click_rate" fill="var(--nc-gold)" name="Click Rate %" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Best Days */}
        <div className="p-5 rounded-xl" style={{ background: 'var(--nc-surface)', border: '1px solid var(--nc-border)' }} data-testid="best-days-section">
          <h2 className="font-bold mb-4">Best Days to Send</h2>
          <div className="space-y-3">
            {(analysis?.best_days || []).map((d, i) => (
              <div key={d.day} className="flex items-center justify-between p-3 rounded-lg" style={{ background: 'var(--nc-surface-2)' }}>
                <div className="flex items-center gap-3">
                  <span className="w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold" style={{ background: i === 0 ? 'rgba(212,168,67,0.2)' : 'var(--nc-bg)', color: i === 0 ? 'var(--nc-gold)' : 'var(--nc-text-muted)' }}>#{i + 1}</span>
                  <div>
                    <p className="font-medium text-sm">{d.name}</p>
                    <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>{d.sent} emails sent</p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-sm font-bold" style={{ color: 'var(--nc-green)' }}>{d.open_rate}%</p>
                  <p className="text-xs" style={{ color: 'var(--nc-text-muted)' }}>open rate</p>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-4 p-3 rounded-lg text-xs" style={{ background: 'var(--nc-bg)', color: 'var(--nc-text-muted)' }}>
            <TrendingUp size={12} className="inline mr-1" style={{ color: 'var(--nc-gold)' }} />
            Tip: Schedule campaigns on best days + best hours for 15-25% higher engagement
          </div>
        </div>
      </div>
    </div>
  );
}
