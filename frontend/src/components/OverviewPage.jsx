import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Clock,
  Leaf,
  ScanSearch,
  ShieldAlert,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { CATEGORY_STYLES, formatDateTime } from '../constants';

export default function OverviewPage({ dashboard, loading, onNavigate, onOpenRecord }) {
  const stats = dashboard?.stats;
  const model = dashboard?.model_summary;
  const hasData = (stats?.total_analyses ?? 0) > 0;

  return (
    <div className="space-y-6 fade-in-up">
      {/* Hero Banner */}
      <div className="rounded-2xl bg-gradient-to-br from-[#143d2b] via-[#1b4d37] to-[#276b48] text-white p-6 sm:p-8 shadow-md relative overflow-hidden">
        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-xs font-medium text-[#f3cf6b] mb-3">
              <Leaf className="w-3.5 h-3.5" />
              <span>YOLO11s-cls 15-Class Classifier + Online ICAR Advisory</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
              SaharaAI Crop Health &amp; Advisory Platform
            </h1>
            <p className="text-emerald-100/90 text-sm sm:text-base mt-2 leading-relaxed">
              Upload wheat leaf, stem, or earhead photos for instant AI classification across 15 pests and diseases, followed by live online agricultural research and practical Indian wheat advisory.
            </p>
          </div>
          <div className="flex flex-wrap gap-3 shrink-0">
            <button
              onClick={() => onNavigate('detect')}
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-[#eab308] hover:bg-[#d9a406] text-[#113223] font-bold text-sm shadow-sm transition cursor-pointer"
            >
              <ScanSearch className="w-4 h-4" />
              <span>Analyze Wheat Image</span>
              <ArrowRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => onNavigate('advisory')}
              className="inline-flex items-center gap-2 px-4 py-3 rounded-xl bg-white/10 hover:bg-white/20 text-white font-semibold text-sm border border-white/20 transition cursor-pointer"
            >
              <span>Browse Advisory</span>
            </button>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="card-surface p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Total Analyses
            </span>
            <span className="p-2 rounded-lg bg-emerald-50 text-[#2d7a4f]">
              <Activity className="w-4 h-4" />
            </span>
          </div>
          <div className="text-3xl font-extrabold text-[#113223] mt-3">
            {loading ? '…' : stats?.total_analyses ?? 0}
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Saved classifications in database
          </p>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Most Frequent Issue
            </span>
            <span className="p-2 rounded-lg bg-amber-50 text-amber-700">
              <ShieldAlert className="w-4 h-4" />
            </span>
          </div>
          <div className="text-xl font-bold text-[#113223] mt-3 truncate">
            {loading
              ? '…'
              : stats?.most_frequent_issue
                ? stats.most_frequent_issue.name
                : 'No detections yet'}
          </div>
          <p className="text-xs text-slate-500 mt-1">
            {stats?.most_frequent_issue
              ? `${stats.most_frequent_issue.count} detection(s) logged`
              : 'Upload an image to begin tracking'}
          </p>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Healthy Crop Rate
            </span>
            <span className="p-2 rounded-lg bg-emerald-50 text-emerald-700">
              <CheckCircle2 className="w-4 h-4" />
            </span>
          </div>
          <div className="text-3xl font-extrabold text-[#113223] mt-3">
            {loading
              ? '…'
              : stats?.healthy_percentage !== null && stats?.healthy_percentage !== undefined
                ? `${stats.healthy_percentage}%`
                : '—'}
          </div>
          <p className="text-xs text-slate-500 mt-1">
            {hasData ? 'Share classified as Healthy' : 'No analyses recorded yet'}
          </p>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Model Benchmark
            </span>
            <span className="p-2 rounded-lg bg-[#fbf5e3] text-[#8c6711]">
              <TrendingUp className="w-4 h-4" />
            </span>
          </div>
          <div className="text-3xl font-extrabold text-[#113223] mt-3">
            {model?.reported_test_top1 ? `${(model.reported_test_top1 * 100).toFixed(1)}%` : '91.6%'}
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Held-out Top-1 test accuracy (750 images)
          </p>
        </div>
      </div>

      {/* Distribution + Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 card-surface p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-bold text-base text-[#113223]">Detected Class Distribution</h2>
              <p className="text-xs text-slate-500">Real counts from saved field analyses</p>
            </div>
            {hasData && (
              <button
                onClick={() => onNavigate('analytics')}
                className="text-xs font-semibold text-[#2d7a4f] hover:underline"
              >
                Full Analytics →
              </button>
            )}
          </div>

          {hasData ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={stats.class_distribution}
                  margin={{ top: 8, right: 16, left: -16, bottom: 28 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5efe8" />
                  <XAxis
                    dataKey="name"
                    tick={{ fontSize: 11, fill: '#334155' }}
                    angle={-25}
                    textAnchor="end"
                    interval={0}
                  />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#334155' }} />
                  <Tooltip
                    contentStyle={{
                      borderRadius: '0.75rem',
                      borderColor: '#dcebe0',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="count" name="Analyses" fill="#2d7a4f" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 rounded-xl border border-dashed border-[#cde0d3] bg-[#f8fbf9] flex flex-col items-center justify-center text-center p-6">
              <ScanSearch className="w-8 h-8 text-[#2d7a4f]/60 mb-2" />
              <p className="font-semibold text-sm text-[#143d2b]">No detection data yet</p>
              <p className="text-xs text-slate-500 mt-1 max-w-sm">
                Once you analyze wheat images, class counts and trends appear here automatically.
              </p>
              <button
                onClick={() => onNavigate('detect')}
                className="mt-4 px-4 py-2 rounded-lg bg-[#143d2b] text-white text-xs font-semibold hover:bg-[#1d563c]"
              >
                Run First Detection
              </button>
            </div>
          )}
        </div>

        <div className="lg:col-span-5 card-surface p-5 flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-bold text-base text-[#113223]">Recent Detection Activity</h2>
              <p className="text-xs text-slate-500">Click any record to view its advisory</p>
            </div>
            {hasData && (
              <button
                onClick={() => onNavigate('history')}
                className="text-xs font-semibold text-[#2d7a4f] hover:underline"
              >
                View All →
              </button>
            )}
          </div>

          {hasData ? (
            <div className="space-y-2.5 overflow-y-auto flex-1">
              {stats.recent_activity.map((item) => {
                const catStyle = CATEGORY_STYLES[item.category] || CATEGORY_STYLES.disease;
                return (
                  <button
                    key={item.id}
                    onClick={() => onOpenRecord(item.id)}
                    className="w-full flex items-center gap-3 p-2.5 rounded-xl border border-[#ebf2ed] hover:border-[#2d7a4f]/50 hover:bg-[#f6faf7] transition text-left"
                  >
                    <img
                      src={item.image_url}
                      alt={item.predicted_class}
                      className="w-12 h-12 rounded-lg object-cover border border-slate-200 shrink-0"
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-sm text-[#113223] truncate">
                          {item.predicted_class}
                        </span>
                        <span className="text-xs font-bold text-[#2d7a4f]">
                          {(item.confidence * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="flex items-center gap-2 mt-1">
                        <span
                          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium border ${catStyle.badgeBg}`}
                        >
                          <span className={`w-1.5 h-1.5 rounded-full ${catStyle.dot}`} />
                          {catStyle.label}
                        </span>
                        <span className="text-[11px] text-slate-400 flex items-center gap-1 truncate">
                          <Clock className="w-3 h-3" />
                          {formatDateTime(item.created_at)}
                        </span>
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          ) : (
            <div className="flex-1 rounded-xl border border-dashed border-[#cde0d3] bg-[#f8fbf9] flex flex-col items-center justify-center text-center p-6">
              <Clock className="w-7 h-7 text-slate-400 mb-2" />
              <p className="text-sm font-medium text-slate-600">No recent activity</p>
              <p className="text-xs text-slate-500 mt-1">
                Recent analyses and generated crop advisories will appear here.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
