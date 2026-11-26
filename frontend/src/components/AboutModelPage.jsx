import { Cpu, Info, Layers, Target } from 'lucide-react';
import { CATEGORY_STYLES } from '../constants';

export default function AboutModelPage({ dashboard }) {
  const model = dashboard?.model_summary;
  const classes = dashboard?.classes || [];

  return (
    <div className="space-y-6 fade-in-up">
      <div>
        <h1 className="text-2xl font-bold text-[#113223]">About the YOLO11s-cls Model</h1>
        <p className="text-sm text-slate-600 mt-0.5">
          Architecture, evaluation metrics, trained classes, and scope of your existing checkpoint.
        </p>
      </div>

      {/* Specs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card-surface p-5">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase text-slate-500">
            <Cpu className="w-4 h-4 text-[#2d7a4f]" /> Architecture
          </div>
          <div className="text-xl font-bold text-[#113223] mt-2">
            {model?.architecture || 'Ultralytics YOLO11s-cls'}
          </div>
          <p className="text-xs text-slate-500 mt-1">Input resolution: {model?.input_size || 224}×224 RGB</p>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase text-slate-500">
            <Target className="w-4 h-4 text-[#2d7a4f]" /> Test Top-1 Accuracy
          </div>
          <div className="text-2xl font-extrabold text-[#2d7a4f] mt-2">
            {model?.reported_test_top1 ? `${(model.reported_test_top1 * 100).toFixed(2)}%` : '91.60%'}
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Held-out test split ({model?.reported_test_images || 750} images)
          </p>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase text-slate-500">
            <Layers className="w-4 h-4 text-[#2d7a4f]" /> Validation Peak
          </div>
          <div className="text-2xl font-extrabold text-[#113223] mt-2">
            {model?.best_val_top1 ? `${(model.best_val_top1 * 100).toFixed(2)}%` : '93.00%'}
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Trained for {model?.epochs_trained || 40} epochs
          </p>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase text-slate-500">
            <Info className="w-4 h-4 text-[#c99a2e]" /> Task Type
          </div>
          <div className="text-lg font-bold text-[#113223] mt-2">Image Classification</div>
          <p className="text-xs text-slate-500 mt-1">Whole-image label; no bounding boxes</p>
        </div>
      </div>

      {/* Checkpoint & Scope */}
      <div className="card-surface p-5 space-y-2 text-sm text-slate-700">
        <div>
          <span className="font-semibold text-[#113223]">Loaded Checkpoint: </span>
          <code className="text-xs bg-slate-100 px-2 py-1 rounded-md text-[#143d2b] break-all">
            {model?.checkpoint_path || 'C:\\wheat_ai_project\\runs\\classify\\wheat_pest_disease_yolo11s_cls-3\\weights\\best.pt'}
          </code>
        </div>
        <p className="text-xs text-slate-600">
          This model predicts image-level probabilities across 15 wheat pest, disease, and healthy classes. It does not draw localization bounding boxes or measure physical disease severity.
        </p>
      </div>

      {/* Training Plots */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card-surface p-5">
          <h2 className="font-bold text-base text-[#113223] mb-3">Training &amp; Validation Curves</h2>
          <img
            src="/api/model-artifacts/results.png"
            alt="YOLO11s-cls training results"
            className="w-full rounded-xl border border-slate-200"
          />
        </div>
        <div className="card-surface p-5">
          <h2 className="font-bold text-base text-[#113223] mb-3">Normalized Confusion Matrix</h2>
          <img
            src="/api/model-artifacts/confusion_matrix_normalized.png"
            alt="YOLO11s-cls normalized confusion matrix"
            className="w-full rounded-xl border border-slate-200"
          />
        </div>
      </div>

      {/* 15 Classes Grid */}
      <div className="card-surface p-5">
        <h2 className="font-bold text-base text-[#113223] mb-4">
          Trained Wheat Classes ({classes.length})
        </h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {classes.map((cls) => {
            const cat = CATEGORY_STYLES[cls.category] || CATEGORY_STYLES.disease;
            return (
              <div
                key={cls.name}
                className="rounded-xl border border-[#dfeae2] bg-[#fafdfb] p-3.5 space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-sm text-[#113223]">{cls.name}</span>
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${cat.badgeBg}`}>
                    {cat.label}
                  </span>
                </div>
                <div className="text-[11px] italic text-slate-500">{cls.scientific_name}</div>
                <p className="text-xs text-slate-600">{cls.short_explanation}</p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
