import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';

export default function ToastContainer({ toasts, onDismiss }) {
  if (!toasts.length) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-full pointer-events-none px-4 sm:px-0">
      {toasts.map((t) => {
        const tone =
          t.type === 'error'
            ? 'bg-rose-950 text-white border-rose-800'
            : t.type === 'success'
              ? 'bg-[#143d2b] text-white border-[#2d7a4f]'
              : 'bg-slate-900 text-white border-slate-700';

        const Icon =
          t.type === 'error'
            ? AlertCircle
            : t.type === 'success'
              ? CheckCircle2
              : Info;

        return (
          <div
            key={t.id}
            className={`pointer-events-auto flex items-start gap-3 rounded-xl border px-4 py-3 shadow-lg fade-in-up ${tone}`}
          >
            <Icon className="w-5 h-5 shrink-0 mt-0.5 text-[#eab308]" />
            <div className="text-sm leading-snug flex-1">{t.message}</div>
            <button
              onClick={() => onDismiss(t.id)}
              className="opacity-75 hover:opacity-100 transition"
              aria-label="Close notification"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
