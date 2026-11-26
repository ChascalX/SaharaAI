import { useEffect, useState } from 'react';
import {
  Clock,
  Eye,
  Filter,
  History,
  MapPin,
  Search,
  Trash2,
  X,
} from 'lucide-react';
import { api } from '../api';
import { CATEGORY_STYLES, formatDateTime } from '../constants';
import AdvisoryPanel from './AdvisoryPanel';

export default function HistoryPage({
  classes = [],
  initialSelectedId = null,
  onClearInitialSelected,
  onNotify,
  onDataChanged,
}) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [classFilter, setClassFilter] = useState('all');

  const [activeRecord, setActiveRecord] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const loadHistory = async () => {
    setLoading(true);
    try {
      const res = await api.getHistory({
        search,
        predicted_class: classFilter,
        category: categoryFilter,
      });
      setItems(res.items || []);
    } catch (err) {
      onNotify?.(err.message || 'Failed to load history.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [categoryFilter, classFilter]);

  useEffect(() => {
    if (initialSelectedId) {
      openDetail(initialSelectedId);
      onClearInitialSelected?.();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialSelectedId]);

  const openDetail = async (id) => {
    setDetailLoading(true);
    try {
      const res = await api.getHistoryDetail(id);
      setActiveRecord(res.record);
    } catch (err) {
      onNotify?.(err.message || 'Could not load record details.', 'error');
    } finally {
      setDetailLoading(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteHistory(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
      if (activeRecord?.id === id) setActiveRecord(null);
      onNotify?.('Analysis record deleted.', 'success');
      onDataChanged?.();
    } catch (err) {
      onNotify?.(err.message || 'Failed to delete record.', 'error');
    }
  };

  return (
    <div className="space-y-6 fade-in-up">
      <div>
        <h1 className="text-2xl font-bold text-[#113223]">Detection History</h1>
        <p className="text-sm text-slate-600 mt-0.5">
          Review previous wheat image classifications, search past detections, and reopen saved crop advisories.
        </p>
      </div>

      {/* Filters */}
      <div className="card-surface p-4 flex flex-col md:flex-row gap-3 items-stretch md:items-center">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search by class, filename, state, or district…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadHistory()}
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-[#2d7a4f]/30"
          />
        </div>

        <div className="flex flex-wrap gap-2 items-center">
          <Filter className="w-4 h-4 text-slate-500 hidden sm:block" />
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
          >
            <option value="all">All Categories</option>
            <option value="disease">Disease</option>
            <option value="pest">Pest</option>
            <option value="healthy">Healthy</option>
          </select>

          <select
            value={classFilter}
            onChange={(e) => setClassFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
          >
            <option value="all">All 15 Classes</option>
            {classes.map((c) => (
              <option key={c.name} value={c.name}>
                {c.name}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={loadHistory}
            className="px-4 py-2 rounded-xl bg-[#143d2b] text-white text-sm font-semibold hover:bg-[#1b4d37]"
          >
            Search
          </button>
        </div>
      </div>

      {/* Records List */}
      {loading ? (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 animate-pulse">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-56 bg-white rounded-2xl border border-slate-200" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="card-surface p-10 text-center">
          <History className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <h3 className="font-bold text-[#143d2b]">No Matching Records</h3>
          <p className="text-sm text-slate-500 mt-1">
            Analyze a wheat image or adjust your search filters to view saved records.
          </p>
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((item) => {
            const catStyle = CATEGORY_STYLES[item.category] || CATEGORY_STYLES.disease;
            const locLabel = [item.location?.district, item.location?.state]
              .filter(Boolean)
              .join(', ');
            return (
              <div
                key={item.id}
                className="card-surface overflow-hidden flex flex-col justify-between transition hover:shadow-md"
              >
                <div>
                  <div className="h-44 bg-slate-100 relative overflow-hidden">
                    <img
                      src={item.image_url}
                      alt={item.predicted_class}
                      className="w-full h-full object-cover"
                    />
                    <span
                      className={`absolute top-2.5 left-2.5 inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border backdrop-blur-xs ${catStyle.badgeBg}`}
                    >
                      <span className={`w-1.5 h-1.5 rounded-full ${catStyle.dot}`} />
                      {catStyle.label}
                    </span>
                  </div>
                  <div className="p-4 space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <h3 className="font-bold text-base text-[#113223]">
                        {item.predicted_class}
                      </h3>
                      <span className="text-sm font-extrabold text-[#2d7a4f]">
                        {(item.confidence * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="text-xs text-slate-500 flex items-center gap-1.5">
                      <Clock className="w-3.5 h-3.5" />
                      <span>{formatDateTime(item.created_at)}</span>
                    </div>
                    {locLabel && (
                      <div className="text-xs text-slate-600 flex items-center gap-1.5">
                        <MapPin className="w-3.5 h-3.5 text-[#2d7a4f]" />
                        <span>{locLabel}</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="px-4 py-3 border-t border-[#ebf2ed] bg-[#fafdfb] flex items-center justify-between gap-2">
                  <button
                    type="button"
                    onClick={() => openDetail(item.id)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#143d2b] text-white text-xs font-semibold hover:bg-[#1b4d37] cursor-pointer"
                  >
                    <Eye className="w-3.5 h-3.5 text-[#f3cf6b]" />
                    <span>View Advisory</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(item.id)}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-rose-700 hover:bg-rose-50 text-xs font-medium cursor-pointer"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    <span>Delete</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Detail Modal */}
      {(activeRecord || detailLoading) && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-start justify-center overflow-y-auto p-4 sm:p-6">
          <div className="bg-[#f4f8f5] rounded-2xl max-w-4xl w-full shadow-2xl border border-[#d6e4da] overflow-hidden my-4">
            <div className="flex items-center justify-between px-5 py-4 bg-[#113324] text-white">
              <div>
                <h2 className="font-bold text-lg">
                  {activeRecord ? `${activeRecord.predicted_class} — Saved Analysis` : 'Loading…'}
                </h2>
                {activeRecord && (
                  <p className="text-xs text-emerald-200/80">
                    {formatDateTime(activeRecord.created_at)} • Confidence:{' '}
                    {(activeRecord.confidence * 100).toFixed(2)}%
                  </p>
                )}
              </div>
              <button
                onClick={() => setActiveRecord(null)}
                className="p-2 rounded-lg hover:bg-white/10"
                aria-label="Close modal"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-5 space-y-5 max-h-[82vh] overflow-y-auto">
              {detailLoading ? (
                <div className="h-40 flex items-center justify-center text-sm text-slate-500">
                  Loading record…
                </div>
              ) : (
                <>
                  <div className="card-surface p-4 flex flex-col sm:flex-row gap-4 items-center">
                    <img
                      src={activeRecord.image_url}
                      alt={activeRecord.predicted_class}
                      className="w-40 h-40 rounded-xl object-cover border border-slate-200"
                    />
                    <div className="flex-1 space-y-2 text-sm">
                      <div className="font-bold text-xl text-[#113223]">
                        {activeRecord.predicted_class}
                      </div>
                      <div className="text-slate-600">
                        File: <span className="font-medium">{activeRecord.filename}</span>
                      </div>
                      <div className="space-y-1 pt-1">
                        {(activeRecord.top_predictions || []).slice(0, 3).map((p) => (
                          <div key={p.class_name} className="text-xs flex justify-between max-w-xs">
                            <span>{p.class_name}</span>
                            <span className="font-semibold">{p.confidence_pct.toFixed(1)}%</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>

                  {activeRecord.advisory ? (
                    <AdvisoryPanel advisory={activeRecord.advisory} onNotify={onNotify} />
                  ) : (
                    <div className="card-surface p-5 text-sm text-slate-600">
                      No advisory was saved for this record yet.
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
