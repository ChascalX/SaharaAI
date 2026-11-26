import { useEffect, useRef, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Cpu,
  ImagePlus,
  Info,
  MapPin,
  ScanSearch,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { api } from '../api';
import {
  CATEGORY_STYLES,
  GROWTH_STAGES,
  INDIAN_WHEAT_STATES,
  SOWING_SEASONS,
  formatDateTime,
} from '../constants';
import AdvisoryPanel from './AdvisoryPanel';

const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];

export default function DetectPage({ onNotify, onDataChanged }) {
  const fileInputRef = useRef(null);
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [samples, setSamples] = useState([]);
  const [showSamples, setShowSamples] = useState(false);

  const [location, setLocation] = useState({
    state: '',
    district: '',
    village: '',
    growth_stage: '',
    sowing_season: '',
  });

  const [inferring, setInferring] = useState(false);
  const [inferStep, setInferStep] = useState('');
  const [advisoryLoading, setAdvisoryLoading] = useState(false);
  const [advisoryError, setAdvisoryError] = useState('');

  const [resultRecord, setResultRecord] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [advisory, setAdvisory] = useState(null);

  useEffect(() => {
    api
      .getSamples()
      .then((res) => setSamples(res.samples || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl && previewUrl.startsWith('blob:')) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  const handleFilePick = (file) => {
    if (!file) return;
    if (!ALLOWED_TYPES.includes(file.type) && !/\.(jpe?g|png|webp)$/i.test(file.name)) {
      onNotify?.('Unsupported file type. Please upload JPG, JPEG, PNG, or WEBP.', 'error');
      return;
    }
    if (file.size > 15 * 1024 * 1024) {
      onNotify?.('Image exceeds 15 MB limit.', 'error');
      return;
    }
    if (previewUrl && previewUrl.startsWith('blob:')) {
      URL.revokeObjectURL(previewUrl);
    }
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setPrediction(null);
    setResultRecord(null);
    setAdvisory(null);
    setAdvisoryError('');
  };

  const handleLoadSample = async (sample) => {
    try {
      const resp = await fetch(sample.url);
      const blob = await resp.blob();
      const file = new File([blob], sample.filename, { type: blob.type || 'image/jpeg' });
      handleFilePick(file);
      setShowSamples(false);
      onNotify?.(`Loaded test sample (${sample.class_name}). Click Analyze Image to run YOLO11s-cls.`, 'info');
    } catch {
      onNotify?.('Failed to load sample image.', 'error');
    }
  };

  const clearImage = () => {
    if (previewUrl && previewUrl.startsWith('blob:')) {
      URL.revokeObjectURL(previewUrl);
    }
    setSelectedFile(null);
    setPreviewUrl('');
    setPrediction(null);
    setResultRecord(null);
    setAdvisory(null);
    setAdvisoryError('');
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const fetchAdvisoryFor = async (record, pred) => {
    setAdvisoryLoading(true);
    setAdvisoryError('');
    try {
      const res = await api.generateAdvisory({
        record_id: record.id,
        predicted_class: pred.predicted_class,
        confidence_pct: pred.confidence_pct,
        top_predictions: pred.top_predictions,
        ...location,
      });
      setAdvisory(res.advisory);
      if (res.record) setResultRecord(res.record);
      onDataChanged?.();
    } catch (err) {
      setAdvisoryError(err.message || 'Could not generate crop advisory.');
    } finally {
      setAdvisoryLoading(false);
    }
  };

  const handleAnalyze = async () => {
    if (!selectedFile) {
      onNotify?.('Please upload a wheat crop image first.', 'error');
      return;
    }
    setInferring(true);
    setInferStep('Validating image & running YOLO11s-cls classification…');
    setAdvisory(null);
    setAdvisoryError('');

    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      Object.entries(location).forEach(([k, v]) => formData.append(k, v));

      const data = await api.predictImage(formData);
      setResultRecord(data.record);
      setPrediction(data.prediction);
      onDataChanged?.();
      onNotify?.(
        `Detected ${data.prediction.predicted_class} (${data.prediction.confidence_pct.toFixed(1)}%). Fetching crop advisory…`,
        'success'
      );

      // Automatically trigger online research + advisory without blocking prediction render
      setInferring(false);
      setInferStep('');
      await fetchAdvisoryFor(data.record, data.prediction);
    } catch (err) {
      setInferring(false);
      setInferStep('');
      onNotify?.(err.message || 'Image classification failed.', 'error');
    }
  };

  const catStyle = prediction
    ? CATEGORY_STYLES[prediction.category] || CATEGORY_STYLES.disease
    : null;

  return (
    <div className="space-y-6 fade-in-up">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#113223]">Disease &amp; Pest Detection</h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Upload a wheat crop image for YOLO11s-cls classification and automatic online advisory.
          </p>
        </div>
        {samples.length > 0 && (
          <button
            type="button"
            onClick={() => setShowSamples((s) => !s)}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-[#d6e4da] bg-white text-xs font-semibold text-[#143d2b] hover:bg-[#f2f8f4] transition self-start"
          >
            <ImagePlus className="w-4 h-4 text-[#2d7a4f]" />
            <span>{showSamples ? 'Hide Test Samples' : 'Try Real Test Sample'}</span>
          </button>
        )}
      </div>

      {/* Optional Sample Picker */}
      {showSamples && samples.length > 0 && (
        <div className="card-surface p-4 fade-in-up">
          <div className="text-xs font-semibold text-slate-600 mb-3">
            Select a held-out test image from <code className="text-[#143d2b]">datasets/wheat_pest_disease_cls/test</code>:
          </div>
          <div className="grid grid-cols-3 sm:grid-cols-5 md:grid-cols-8 gap-2.5">
            {samples.map((s) => (
              <button
                key={s.class_name}
                type="button"
                onClick={() => handleLoadSample(s)}
                className="group rounded-xl border border-slate-200 overflow-hidden bg-white hover:border-[#2d7a4f] transition text-left"
              >
                <img
                  src={s.url}
                  alt={s.class_name}
                  className="w-full h-16 object-cover group-hover:scale-105 transition-transform"
                />
                <div className="p-1.5 text-[11px] font-medium text-[#113223] truncate">
                  {s.class_name}
                </div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Upload + Location Context Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Upload Card */}
        <div className="lg:col-span-7 card-surface p-5 flex flex-col justify-between gap-4">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragActive(false);
              const f = e.dataTransfer.files?.[0];
              handleFilePick(f);
            }}
            className={`relative rounded-2xl border-2 border-dashed transition-all p-6 flex flex-col items-center justify-center text-center min-h-[260px] ${
              dragActive
                ? 'border-[#2d7a4f] bg-emerald-50/70'
                : 'border-[#c8ddd0] bg-[#f8fbf9] hover:border-[#2d7a4f]/60'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".jpg,.jpeg,.png,.webp"
              className="hidden"
              onChange={(e) => handleFilePick(e.target.files?.[0])}
            />

            {!previewUrl ? (
              <>
                <div className="w-14 h-14 rounded-2xl bg-emerald-100/80 text-[#143d2b] flex items-center justify-center mb-3">
                  <UploadCloud className="w-7 h-7" />
                </div>
                <p className="font-semibold text-[#113223]">
                  Drag and drop your wheat image here
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Supports JPG, JPEG, PNG, and WEBP up to 15 MB
                </p>
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="mt-4 px-4 py-2 rounded-xl bg-white border border-[#cde0d3] text-xs font-semibold text-[#143d2b] shadow-xs hover:bg-emerald-50 transition cursor-pointer"
                >
                  Browse Files
                </button>
              </>
            ) : (
              <div className="w-full flex flex-col items-center gap-3">
                <div className="relative max-w-md w-full rounded-xl overflow-hidden border border-slate-200 bg-white shadow-xs">
                  <img
                    src={previewUrl}
                    alt="Wheat sample preview"
                    className="w-full max-h-64 object-contain bg-slate-50"
                  />
                </div>
                <div className="flex flex-wrap items-center justify-center gap-2 text-xs text-slate-600">
                  <span className="font-medium text-[#113223] truncate max-w-[220px]">
                    {selectedFile?.name}
                  </span>
                  <span>•</span>
                  <span>{((selectedFile?.size || 0) / 1024).toFixed(0)} KB</span>
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    className="ml-2 text-[#2d7a4f] font-semibold hover:underline"
                  >
                    Replace
                  </button>
                  <button
                    type="button"
                    onClick={clearImage}
                    className="inline-flex items-center gap-1 text-rose-600 font-semibold hover:underline"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Remove
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="text-xs text-slate-500 flex items-center gap-1.5">
              <Cpu className="w-4 h-4 text-[#2d7a4f]" />
              <span>Model: YOLO11s-cls (`best.pt`, 224×224, 15 classes)</span>
            </div>
            <button
              type="button"
              onClick={handleAnalyze}
              disabled={!selectedFile || inferring}
              className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-[#143d2b] hover:bg-[#1b4d37] disabled:bg-slate-300 text-white font-bold text-sm shadow-sm transition cursor-pointer disabled:cursor-not-allowed"
            >
              {inferring ? (
                <>
                  <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  <span>Analyzing…</span>
                </>
              ) : (
                <>
                  <ScanSearch className="w-4 h-4 text-[#f3cf6b]" />
                  <span>Analyze Image</span>
                </>
              )}
            </button>
          </div>

          {inferring && (
            <div className="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-xs text-emerald-900 flex items-center gap-3">
              <div className="w-4 h-4 border-2 border-[#2d7a4f] border-t-transparent rounded-full animate-spin shrink-0" />
              <span>{inferStep}</span>
            </div>
          )}
        </div>

        {/* Optional Location & Crop Context */}
        <div className="lg:col-span-5 card-surface p-5 space-y-4">
          <div className="flex items-start gap-2.5">
            <span className="p-2 rounded-lg bg-[#fbf5e3] text-[#8c6711]">
              <MapPin className="w-4 h-4" />
            </span>
            <div>
              <h2 className="font-bold text-base text-[#113223]">
                Location &amp; Crop Context <span className="text-xs font-normal text-slate-500">(Optional)</span>
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Helps tailor the advisory to local Indian wheat conditions. You can classify images without filling these fields.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">State</label>
              <select
                value={location.state}
                onChange={(e) => setLocation({ ...location, state: e.target.value })}
                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2d7a4f]/30 focus:border-[#2d7a4f]"
              >
                <option value="">General Indian Wheat Zone</option>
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
                placeholder="e.g., Ludhiana, Karnal"
                value={location.district}
                onChange={(e) => setLocation({ ...location, district: e.target.value })}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2d7a4f]/30 focus:border-[#2d7a4f]"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-600 mb-1">
                Village / Locality (Optional)
              </label>
              <input
                type="text"
                placeholder="e.g., Samrala block"
                value={location.village}
                onChange={(e) => setLocation({ ...location, village: e.target.value })}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2d7a4f]/30 focus:border-[#2d7a4f]"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">
                Crop Growth Stage
              </label>
              <select
                value={location.growth_stage}
                onChange={(e) => setLocation({ ...location, growth_stage: e.target.value })}
                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2d7a4f]/30 focus:border-[#2d7a4f]"
              >
                <option value="">Not specified</option>
                {GROWTH_STAGES.map((g) => (
                  <option key={g} value={g}>
                    {g}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">
                Sowing Season
              </label>
              <select
                value={location.sowing_season}
                onChange={(e) => setLocation({ ...location, sowing_season: e.target.value })}
                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2d7a4f]/30 focus:border-[#2d7a4f]"
              >
                <option value="">Not specified</option>
                {SOWING_SEASONS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="rounded-xl bg-[#f5f9f6] border border-[#dcebe0] p-3 text-xs text-slate-600 flex items-start gap-2">
            <Sparkles className="w-4 h-4 text-[#2d7a4f] shrink-0 mt-0.5" />
            <span>
              After classification, SaharaAI automatically queries online agricultural sources and updates your advisory for the chosen region.
            </span>
          </div>
        </div>
      </div>

      {/* Classification Result Card */}
      {prediction && resultRecord && (
        <div className="card-surface p-5 sm:p-6 space-y-5 fade-in-up">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
            <div className="lg:col-span-4">
              <div className="rounded-xl overflow-hidden border border-slate-200 bg-slate-50">
                <img
                  src={resultRecord.image_url}
                  alt={prediction.predicted_class}
                  className="w-full h-56 object-contain"
                />
              </div>
            </div>

            <div className="lg:col-span-8 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span
                  className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold border ${catStyle.badgeBg}`}
                >
                  <span className={`w-2 h-2 rounded-full ${catStyle.dot}`} />
                  {catStyle.label}
                </span>
                <span className="text-xs text-slate-500 flex items-center gap-1.5">
                  <Clock className="w-3.5 h-3.5" />
                  {formatDateTime(resultRecord.created_at)} • {prediction.inference_ms} ms ({prediction.model_info?.device})
                </span>
              </div>

              <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
                <div>
                  <div className="text-xs uppercase tracking-wider font-semibold text-slate-500">
                    Predicted Class
                  </div>
                  <h2 className="text-3xl font-extrabold text-[#113223] mt-0.5">
                    {prediction.predicted_class}
                  </h2>
                </div>
                <div className="sm:text-right">
                  <div className="text-xs uppercase tracking-wider font-semibold text-slate-500">
                    Model Confidence
                  </div>
                  <div className="text-3xl font-extrabold text-[#2d7a4f]">
                    {prediction.confidence_pct.toFixed(2)}%
                  </div>
                </div>
              </div>

              {/* Top 3 Predictions */}
              <div className="space-y-2 pt-1">
                <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Top 3 Class Probabilities
                </div>
                {(prediction.top_predictions || []).slice(0, 3).map((item, idx) => (
                  <div key={item.class_name} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-[#1c2a22]">
                        {idx + 1}. {item.class_name}
                      </span>
                      <span className="font-bold text-[#143d2b]">
                        {item.confidence_pct.toFixed(2)}%
                      </span>
                    </div>
                    <div className="w-full h-2 rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${
                          idx === 0 ? 'bg-[#2d7a4f]' : 'bg-[#8fbba1]'
                        }`}
                        style={{ width: `${Math.min(100, item.confidence_pct)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              {/* Honest Model Scope Notice */}
              <div className="rounded-xl bg-[#fbf5e3] border border-[#ebd79d] px-3.5 py-2.5 text-xs text-[#5d450d] flex items-start gap-2">
                <Info className="w-4 h-4 shrink-0 mt-0.5 text-[#a07616]" />
                <span>
                  <strong>Classification Note:</strong> YOLO11s-cls provides whole-image classification (no bounding-box localization). Confidence reflects classification certainty, not field severity.
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Integrated Automatic Advisory */}
      {(advisoryLoading || advisory || advisoryError) && (
        <AdvisoryPanel
          advisory={advisory}
          loading={advisoryLoading}
          error={advisoryError}
          onRefresh={() =>
            resultRecord && prediction && fetchAdvisoryFor(resultRecord, prediction)
          }
          onNotify={onNotify}
        />
      )}
    </div>
  );
}
