import { useState } from 'react';
import { jsPDF } from 'jspdf';
import {
  AlertTriangle,
  Check,
  Copy,
  ExternalLink,
  FileDown,
  FlaskConical,
  Gauge,
  Globe,
  Info,
  MapPin,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Sprout,
  Stethoscope,
  WifiOff,
  Zap,
} from 'lucide-react';
import { formatDateTime } from '../constants';

function StepCard({ stepNumber, title, icon: Icon, badgeClass, children }) {
  return (
    <div className="rounded-xl border border-[#dfeae2] bg-white overflow-hidden">
      <div className="flex items-center gap-3 px-4 py-3 bg-[#fafdfb] border-b border-[#ebf2ed]">
        <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-[#143d2b] text-white text-xs font-bold shrink-0">
          {stepNumber}
        </span>
        <span className={`p-1.5 rounded-lg border ${badgeClass}`}>
          <Icon className="w-4 h-4" />
        </span>
        <h3 className="font-bold text-sm sm:text-base text-[#113223]">{title}</h3>
      </div>
      <div className="p-4 text-sm text-slate-700 leading-relaxed">{children}</div>
    </div>
  );
}

export default function AdvisoryPanel({
  advisory,
  loading,
  error,
  onRefresh,
  onNotify,
}) {
  const [copied, setCopied] = useState(false);

  const buildPlainText = () => {
    if (!advisory) return '';
    const lines = [
      `SAHARAAI CROP ADVISORY REPORT`,
      `Detected Condition: ${advisory.predicted_class}${advisory.scientific_name ? ` (${advisory.scientific_name})` : ''}`,
      `Prediction Confidence: ${advisory.confidence_pct?.toFixed(2) ?? '—'}% (model certainty, not field severity)`,
      `Generated: ${formatDateTime(advisory.generated_at)}`,
      `Location Context: ${advisory.location_note}`,
      '',
      `STEP 1: DIAGNOSIS & SYMPTOMS TO CONFIRM`,
      advisory.diagnosis_summary,
      ...(advisory.symptoms_and_identification || []).map((s) => `- ${s}`),
      advisory.crop_impact ? `Crop Impact: ${advisory.crop_impact}` : '',
      '',
      `STEP 2: IMMEDIATE ACTIONS TO TAKE TODAY`,
      ...(advisory.immediate_action || []).map((s, i) => `${i + 1}. ${s}`),
      '',
      `STEP 3: RECOMMENDED MANAGEMENT (CULTURAL & IPM)`,
      ...(advisory.recommended_management || []).map((s, i) => `${i + 1}. ${s}`),
      '',
      `STEP 4: PREVENTION MEASURES`,
      ...(advisory.prevention || []).map((s, i) => `${i + 1}. ${s}`),
      '',
      `STEP 5: CHEMICAL CONTROL & SAFETY PRECAUTIONS`,
      advisory.chemical_control?.summary || '',
      advisory.chemical_control?.verification_notice || '',
      ...(advisory.safety_precautions || []).map((s) => `- ${s}`),
      '',
      `STEP 6: RETRIEVED ONLINE SOURCES`,
      ...(advisory.sources || []).map(
        (s) => `- ${s.title} (${s.source_name}${s.published_date ? ', ' + s.published_date : ''}): ${s.url}`
      ),
    ];
    return lines.filter((x) => x !== undefined).join('\n');
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(buildPlainText());
      setCopied(true);
      onNotify?.('Advisory copied to clipboard.', 'success');
      setTimeout(() => setCopied(false), 2000);
    } catch {
      onNotify?.('Unable to copy automatically; please select text manually.', 'error');
    }
  };

  const handleDownloadPdf = () => {
    if (!advisory) return;
    try {
      const doc = new jsPDF({ unit: 'pt', format: 'a4' });
      const margin = 44;
      const maxWidth = doc.internal.pageSize.getWidth() - margin * 2;
      let y = 50;

      const addHeading = (text) => {
        if (y > 760) {
          doc.addPage();
          y = 50;
        }
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(11);
        doc.setTextColor(20, 61, 43);
        doc.text(text, margin, y);
        y += 16;
      };

      const addParagraph = (text, bullet = false) => {
        if (!text) return;
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(10);
        doc.setTextColor(40, 48, 44);
        const prefix = bullet ? '• ' : '';
        const wrapped = doc.splitTextToSize(prefix + text, maxWidth);
        for (const line of wrapped) {
          if (y > 780) {
            doc.addPage();
            y = 50;
          }
          doc.text(line, margin, y);
          y += 14;
        }
        y += 3;
      };

      doc.setFillColor(20, 61, 43);
      doc.rect(0, 0, doc.internal.pageSize.getWidth(), 78, 'F');
      doc.setTextColor(255, 255, 255);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(16);
      doc.text('SaharaAI — Crop Diagnosis & Advisory Report', margin, 34);
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(10);
      doc.text(
        `Detected: ${advisory.predicted_class}  |  Prediction Confidence: ${advisory.confidence_pct?.toFixed(2) ?? '—'}%  |  ${formatDateTime(advisory.generated_at)}`,
        margin,
        54
      );
      y = 98;

      addParagraph(`Region / Context: ${advisory.location_note}`);
      addHeading('Step 1. Diagnosis & Symptoms to Confirm');
      addParagraph(advisory.diagnosis_summary);
      (advisory.symptoms_and_identification || []).forEach((s) => addParagraph(s, true));
      if (advisory.crop_impact) addParagraph(`Potential Crop Impact: ${advisory.crop_impact}`);

      addHeading('Step 2. Immediate Actions to Take Today');
      (advisory.immediate_action || []).forEach((s, i) => addParagraph(`${i + 1}. ${s}`));

      addHeading('Step 3. Recommended Management (Cultural & IPM)');
      (advisory.recommended_management || []).forEach((s, i) => addParagraph(`${i + 1}. ${s}`));

      addHeading('Step 4. Prevention Measures');
      (advisory.prevention || []).forEach((s, i) => addParagraph(`${i + 1}. ${s}`));

      addHeading('Step 5. Chemical Control & Safety Precautions');
      addParagraph(advisory.chemical_control?.summary);
      addParagraph(advisory.chemical_control?.verification_notice);
      (advisory.safety_precautions || []).forEach((s) => addParagraph(s, true));

      addHeading('Step 6. Sources & References');
      if (advisory.sources?.length) {
        advisory.sources.forEach((s) =>
          addParagraph(
            `${s.title} — ${s.source_name}${s.published_date ? ` (${s.published_date})` : ''} | ${s.url}`,
            true
          )
        );
      } else {
        addParagraph('No live external sources were retrieved; verified baseline agronomy knowledge used.');
      }

      const safeName = advisory.predicted_class.toLowerCase().replace(/[^a-z0-9]+/g, '_');
      doc.save(`saharaai_advisory_${safeName}.pdf`);
      onNotify?.('PDF advisory downloaded.', 'success');
    } catch (err) {
      onNotify?.(`PDF export failed: ${err.message}`, 'error');
    }
  };

  if (loading) {
    return (
      <div className="card-surface p-6 space-y-4 fade-in-up">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full border-2 border-[#2d7a4f] border-t-transparent animate-spin" />
          <div>
            <h3 className="font-semibold text-[#143d2b]">
              Researching Online Agricultural Sources &amp; Generating Advisory…
            </h3>
            <p className="text-xs text-slate-500">
              Querying ICAR / agricultural extension portals and preparing direct farmer steps
            </p>
          </div>
        </div>
        <div className="space-y-3 animate-pulse">
          <div className="h-20 bg-emerald-50/70 rounded-xl" />
          <div className="grid sm:grid-cols-2 gap-3">
            <div className="h-28 bg-slate-100 rounded-xl" />
            <div className="h-28 bg-slate-100 rounded-xl" />
          </div>
          <div className="h-24 bg-slate-100 rounded-xl" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card-surface p-6 border-rose-200 bg-rose-50/40 fade-in-up">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
            <div>
              <h3 className="font-semibold text-rose-900">Advisory Retrieval Error</h3>
              <p className="text-sm text-rose-800 mt-1">{error}</p>
            </div>
          </div>
          {onRefresh && (
            <button
              onClick={onRefresh}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-rose-200 text-rose-800 text-xs font-medium hover:bg-rose-50"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Retry
            </button>
          )}
        </div>
      </div>
    );
  }

  if (!advisory) return null;

  const isGemini = advisory.generation_mode === 'gemini_grounded';
  const hasConfidence =
    typeof advisory.confidence_pct === 'number' && !Number.isNaN(advisory.confidence_pct);

  return (
    <div className="card-surface p-5 sm:p-6 space-y-5 fade-in-up">
      {/* Header & Action Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[#e5efe8]">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-xl font-bold text-[#113223]">Step-by-Step Crop Advisory</h2>
            <span
              className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium border ${
                isGemini
                  ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                  : 'bg-amber-50 text-amber-900 border-amber-200'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              {isGemini ? 'Gemini AI + Verified Sources' : 'Verified Knowledge Base + Online Sources'}
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">{advisory.gemini_status_message}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#d6e4da] bg-white text-[#143d2b] text-xs font-semibold hover:bg-[#f2f8f4] transition cursor-pointer"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
            {copied ? 'Copied' : 'Copy Advisory'}
          </button>
          <button
            type="button"
            onClick={handleDownloadPdf}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#143d2b] text-white text-xs font-semibold hover:bg-[#1b4d37] transition cursor-pointer"
          >
            <FileDown className="w-3.5 h-3.5 text-[#f3cf6b]" />
            Download PDF
          </button>
          {onRefresh && (
            <button
              type="button"
              onClick={onRefresh}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#2d7a4f] text-white text-xs font-semibold hover:bg-[#246641] transition cursor-pointer"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Refresh Advisory
            </button>
          )}
        </div>
      </div>

      {/* Separate Prediction Confidence & Detected Problem Strip */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
        <div className="md:col-span-8 rounded-xl bg-[#f5f9f6] border border-[#dcebe0] px-4 py-3 flex flex-col justify-center">
          <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
            Detected Wheat Condition
          </div>
          <div className="text-lg font-extrabold text-[#113223] mt-0.5">
            {advisory.predicted_class}
            {advisory.scientific_name && (
              <span className="ml-2 text-xs font-normal italic text-slate-600">
                ({advisory.scientific_name})
              </span>
            )}
          </div>
          <div className="flex items-start gap-2 text-xs text-[#17402d] mt-1.5">
            <MapPin className="w-3.5 h-3.5 text-[#2d7a4f] shrink-0 mt-0.5" />
            <span>{advisory.location_note}</span>
          </div>
        </div>

        <div className="md:col-span-4 rounded-xl bg-[#fbf5e3] border border-[#ebd79d] px-4 py-3 flex flex-col justify-center">
          <div className="flex items-center justify-between gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-[#705311]">
              Prediction Confidence
            </span>
            <Gauge className="w-4 h-4 text-[#a07616]" />
          </div>
          <div className="text-2xl font-extrabold text-[#143d2b] mt-0.5">
            {hasConfidence ? `${advisory.confidence_pct.toFixed(2)}%` : 'Reference Lookup'}
          </div>
          <p className="text-[11px] text-[#6d5314] mt-0.5">
            {hasConfidence
              ? 'Model classification certainty (separate from field severity)'
              : 'Manual advisory lookup without image inference'}
          </p>
        </div>
      </div>

      {/* Retrieval status banner if offline/unavailable */}
      {advisory.retrieval_status !== 'online' && (
        <div className="flex items-start gap-2.5 rounded-xl bg-amber-50 border border-amber-200 px-4 py-3 text-xs sm:text-sm text-amber-950">
          <WifiOff className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
          <span>{advisory.retrieval_message}</span>
        </div>
      )}

      {/* Direct Step-by-Step Advisory */}
      <div className="space-y-3.5">
        <StepCard
          stepNumber={1}
          title="Confirm the Problem & Field Symptoms"
          icon={Stethoscope}
          badgeClass="bg-emerald-50 text-[#143d2b] border-emerald-200"
        >
          <p className="text-slate-800 mb-3">{advisory.diagnosis_summary}</p>
          <ul className="list-disc pl-5 space-y-1.5">
            {(advisory.symptoms_and_identification || []).map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
          {advisory.crop_impact && (
            <div className="mt-3 rounded-lg bg-[#fbf5e3] border border-[#ebd79d] px-3.5 py-2.5 text-xs sm:text-sm text-[#5f470e]">
              <span className="font-semibold">Potential Crop Impact:</span> {advisory.crop_impact}
            </div>
          )}
        </StepCard>

        <StepCard
          stepNumber={2}
          title="Take Immediate Action Today"
          icon={Zap}
          badgeClass="bg-amber-50 text-amber-900 border-amber-200"
        >
          <ol className="space-y-2.5">
            {(advisory.immediate_action || []).map((step, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <span className="w-5 h-5 rounded-md bg-[#2d7a4f]/15 text-[#143d2b] text-xs font-bold flex items-center justify-center shrink-0 mt-0.5">
                  {idx + 1}
                </span>
                <span>{step}</span>
              </li>
            ))}
          </ol>
        </StepCard>

        <StepCard
          stepNumber={3}
          title="Apply Cultural & IPM Management"
          icon={Sprout}
          badgeClass="bg-emerald-50 text-[#143d2b] border-emerald-200"
        >
          <ol className="space-y-2">
            {(advisory.recommended_management || []).map((item, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <span className="w-5 h-5 rounded-md bg-[#2d7a4f]/15 text-[#143d2b] text-xs font-bold flex items-center justify-center shrink-0 mt-0.5">
                  {idx + 1}
                </span>
                <span>{item}</span>
              </li>
            ))}
          </ol>
        </StepCard>

        <StepCard
          stepNumber={4}
          title="Prevent Further Spread & Next-Season Recurrence"
          icon={Sprout}
          badgeClass="bg-emerald-50 text-emerald-800 border-emerald-200"
        >
          <ol className="space-y-2">
            {(advisory.prevention || []).map((item, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <span className="w-5 h-5 rounded-md bg-[#2d7a4f]/15 text-[#143d2b] text-xs font-bold flex items-center justify-center shrink-0 mt-0.5">
                  {idx + 1}
                </span>
                <span>{item}</span>
              </li>
            ))}
          </ol>
        </StepCard>

        <StepCard
          stepNumber={5}
          title="Verify Chemical Control (If Needed) & Follow Safety Precautions"
          icon={FlaskConical}
          badgeClass="bg-rose-50 text-rose-800 border-rose-200"
        >
          <div className="space-y-3">
            <p>{advisory.chemical_control?.summary}</p>
            {advisory.chemical_control?.verification_notice && (
              <div className="rounded-lg bg-amber-50 border border-amber-200 px-3.5 py-2.5 text-xs text-amber-950 flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
                <span>{advisory.chemical_control.verification_notice}</span>
              </div>
            )}
            <div className="pt-1">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-rose-900 mb-2">
                <ShieldAlert className="w-3.5 h-3.5" />
                <span>Safety &amp; Resistance-Management Precautions</span>
              </div>
              <ul className="list-disc pl-5 space-y-1.5">
                {(advisory.safety_precautions || []).map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
        </StepCard>

        <StepCard
          stepNumber={6}
          title="Review Retrieved Online Sources & Trusted Agricultural Portals"
          icon={Globe}
          badgeClass="bg-emerald-50 text-[#143d2b] border-emerald-200"
        >
          <div className="mb-4">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
              Retrieved Online References ({advisory.sources?.length || 0})
            </h4>
            {advisory.sources?.length ? (
              <div className="space-y-2.5">
                {advisory.sources.map((src, idx) => (
                  <a
                    key={idx}
                    href={src.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="block rounded-xl border border-slate-200 p-3 hover:border-[#2d7a4f] hover:bg-[#f7fbf8] transition"
                  >
                    <div className="font-semibold text-[#143d2b] text-sm flex items-center gap-1.5">
                      <span>{src.title}</span>
                      <ExternalLink className="w-3.5 h-3.5 shrink-0 text-[#2d7a4f]" />
                    </div>
                    <div className="flex flex-wrap items-center gap-2 mt-1 text-xs text-slate-500">
                      <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 font-medium">
                        {src.source_name}
                      </span>
                      <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-600">
                        {src.trust_tier}
                      </span>
                      {src.published_date && <span>Date: {src.published_date}</span>}
                    </div>
                    {(src.excerpt || src.snippet) && (
                      <p className="text-xs text-slate-600 mt-2 line-clamp-2">
                        {src.excerpt || src.snippet}
                      </p>
                    )}
                  </a>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-500">
                No external references were retrieved in this attempt. Use the verified agricultural portals below.
              </p>
            )}
          </div>

          <div className="pt-3 border-t border-slate-100">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
              Explore Trusted Online Platforms
            </h4>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
              {(advisory.platform_links || []).map((link, idx) => (
                <a
                  key={idx}
                  href={link.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex flex-col justify-between rounded-xl border border-[#dfeae2] bg-[#fafdfb] p-3 hover:border-[#2d7a4f] hover:bg-white transition"
                >
                  <div>
                    <div className="text-[11px] font-semibold text-[#2d7a4f] uppercase">
                      {link.category}
                    </div>
                    <div className="font-semibold text-sm text-[#113223] flex items-center justify-between gap-1 mt-0.5">
                      <span>{link.name}</span>
                      <ExternalLink className="w-3.5 h-3.5 shrink-0 text-slate-400" />
                    </div>
                    <p className="text-xs text-slate-500 mt-1">{link.description}</p>
                  </div>
                </a>
              ))}
            </div>
          </div>

          <div className="mt-4 flex items-start gap-2 text-xs text-slate-600 bg-slate-50 rounded-lg p-2.5 border border-slate-200">
            <Info className="w-4 h-4 text-[#2d7a4f] shrink-0 mt-0.5" />
            <span>{advisory.disclaimer}</span>
          </div>
        </StepCard>
      </div>
    </div>
  );
}
