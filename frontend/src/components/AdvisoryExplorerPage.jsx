import { useEffect, useState } from 'react';
import { BookOpen, MapPin, Search } from 'lucide-react';
import { api } from '../api';
import { GROWTH_STAGES, INDIAN_WHEAT_STATES, SOWING_SEASONS } from '../constants';
import AdvisoryPanel from './AdvisoryPanel';

export default function AdvisoryExplorerPage({ classes = [], onNotify }) {
  const [selectedClass, setSelectedClass] = useState('Yellow Rust');
  const [location, setLocation] = useState({
    state: '',
    district: '',
    village: '',
    growth_stage: '',
    sowing_season: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [advisory, setAdvisory] = useState(null);

  const fetchAdvisory = async (clsName = selectedClass) => {
    if (!clsName) return;
    setLoading(true);
    setError('');
    try {
      const res = await api.generateAdvisory({
        predicted_class: clsName,
        confidence_pct: null,
        top_predictions: [],
        ...location,
      });
      setAdvisory(res.advisory);
    } catch (err) {
      setError(err.message || 'Failed to fetch crop advisory.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAdvisory('Yellow Rust');
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="space-y-6 fade-in-up">
      <div>
        <h1 className="text-2xl font-bold text-[#113223]">Crop Advisory Explorer</h1>
        <p className="text-sm text-slate-600 mt-0.5">
          Query online ICAR/extension sources and generate region-aware wheat management advice for any of the 15 trained classes.
        </p>
      </div>

      <div className="card-surface p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-3">
          <div className="lg:col-span-2">
            <label className="block text-xs font-semibold text-slate-600 mb-1">
              Wheat Pest / Disease Class
            </label>
            <select
              value={selectedClass}
              onChange={(e) => setSelectedClass(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-[#2d7a4f]/30"
            >
              {(classes.length
                ? classes
                : [
                    { name: 'Aphid' },
                    { name: 'Black Rust' },
                    { name: 'Blast' },
                    { name: 'Brown Rust' },
                    { name: 'Common Root Rot' },
                    { name: 'Fusarium Head Blight' },
                    { name: 'Healthy' },
                    { name: 'Leaf Blight' },
                    { name: 'Mildew' },
                    { name: 'Mite' },
                    { name: 'Septoria' },
                    { name: 'Smut' },
                    { name: 'Stem fly' },
                    { name: 'Tan spot' },
                    { name: 'Yellow Rust' },
                  ]
              ).map((c) => (
                <option key={c.name} value={c.name}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">State</label>
            <select
              value={location.state}
              onChange={(e) => setLocation({ ...location, state: e.target.value })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              <option value="">General India</option>
              {INDIAN_WHEAT_STATES.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">District</label>
            <input
              type="text"
              placeholder="Optional"
              value={location.district}
              onChange={(e) => setLocation({ ...location, district: e.target.value })}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Growth Stage</label>
            <select
              value={location.growth_stage}
              onChange={(e) => setLocation({ ...location, growth_stage: e.target.value })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              <option value="">Any stage</option>
              {GROWTH_STAGES.map((g) => (
                <option key={g} value={g}>
                  {g}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-end">
            <button
              type="button"
              onClick={() => fetchAdvisory(selectedClass)}
              disabled={loading}
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl bg-[#143d2b] hover:bg-[#1b4d37] text-white text-sm font-semibold transition cursor-pointer"
            >
              <Search className="w-4 h-4 text-[#f3cf6b]" />
              <span>Get Advisory</span>
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <MapPin className="w-3.5 h-3.5 text-[#2d7a4f]" />
            <input
              type="text"
              placeholder="Optional village or block"
              value={location.village}
              onChange={(e) => setLocation({ ...location, village: e.target.value })}
              className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs"
            />
          </div>
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <BookOpen className="w-3.5 h-3.5 text-[#2d7a4f]" />
            <select
              value={location.sowing_season}
              onChange={(e) => setLocation({ ...location, sowing_season: e.target.value })}
              className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs"
            >
              <option value="">Sowing season (optional)</option>
              {SOWING_SEASONS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <AdvisoryPanel
        advisory={advisory}
        loading={loading}
        error={error}
        onRefresh={() => fetchAdvisory(selectedClass)}
        onNotify={onNotify}
      />
    </div>
  );
}
