import { BarChart3 } from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const PIE_COLORS = ['#c99a2e', '#dc2626', '#2d7a4f'];

export default function AnalyticsPage({ dashboard, onNavigate }) {
  const stats = dashboard?.stats;
  const hasData = (stats?.total_analyses ?? 0) > 0;

  if (!hasData) {
    return (
      <div className="space-y-6 fade-in-up">
        <div>
          <h1 className="text-2xl font-bold text-[#113223]">Analytics</h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Real-time statistics derived from your stored wheat crop classifications.
          </p>
        </div>
        <div className="card-surface p-12 text-center">
          <BarChart3 className="w-10 h-10 text-[#2d7a4f]/50 mx-auto mb-3" />
          <h2 className="font-bold text-lg text-[#113223]">No Analytics Data Yet</h2>
          <p className="text-sm text-slate-500 mt-1 max-w-md mx-auto">
            Analytics charts appear automatically once you analyze at least one wheat crop image.
          </p>
          <button
            onClick={() => onNavigate('detect')}
            className="mt-4 px-5 py-2.5 rounded-xl bg-[#143d2b] text-white text-sm font-semibold hover:bg-[#1b4d37]"
          >
            Analyze First Image
          </button>
        </div>
      </div>
    );
  }

  const categoryPie = [
    { name: 'Disease', value: stats.category_breakdown.disease || 0 },
    { name: 'Pest', value: stats.category_breakdown.pest || 0 },
    { name: 'Healthy', value: stats.category_breakdown.healthy || 0 },
  ].filter((d) => d.value > 0);

  return (
    <div className="space-y-6 fade-in-up">
      <div>
        <h1 className="text-2xl font-bold text-[#113223]">Analytics</h1>
        <p className="text-sm text-slate-600 mt-0.5">
          Aggregated distribution across {stats.total_analyses} recorded field analysis(es).
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 card-surface p-5">
          <h2 className="font-bold text-base text-[#113223] mb-1">Class Frequency</h2>
          <p className="text-xs text-slate-500 mb-4">Count of predictions per wheat condition</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.class_distribution} margin={{ bottom: 32, left: -12 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5efe8" />
                <XAxis
                  dataKey="name"
                  tick={{ fontSize: 11 }}
                  angle={-25}
                  textAnchor="end"
                  interval={0}
                />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Detections" fill="#2d7a4f" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 card-surface p-5">
          <h2 className="font-bold text-base text-[#113223] mb-1">Crop Health Breakdown</h2>
          <p className="text-xs text-slate-500 mb-4">Disease vs. Pest vs. Healthy share</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categoryPie}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={90}
                  paddingAngle={4}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                >
                  {categoryPie.map((entry, idx) => (
                    <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card-surface p-5">
        <h2 className="font-bold text-base text-[#113223] mb-1">Recent Model Confidence (%)</h2>
        <p className="text-xs text-slate-500 mb-4">
          Classification confidence across recent analyses (reflects model certainty, not severity)
        </p>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={stats.confidence_trend} margin={{ left: -12, right: 12 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5efe8" />
              <XAxis dataKey="predicted_class" tick={{ fontSize: 11 }} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Area
                type="monotone"
                dataKey="confidence"
                name="Confidence %"
                stroke="#143d2b"
                fill="#2d7a4f"
                fillOpacity={0.2}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
