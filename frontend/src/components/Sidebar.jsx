import {
  BarChart3,
  BookOpen,
  Cpu,
  History,
  LayoutDashboard,
  Menu,
  ScanSearch,
  Sprout,
  X,
} from 'lucide-react';

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'detect', label: 'Disease & Pest Detection', icon: ScanSearch },
  { id: 'advisory', label: 'Crop Advisory', icon: BookOpen },
  { id: 'history', label: 'Detection History', icon: History },
  { id: 'analytics', label: 'Analytics', icon: BarChart3 },
  { id: 'about', label: 'About the Model', icon: Cpu },
];

export default function Sidebar({ activePage, onNavigate, health, mobileOpen, setMobileOpen }) {
  const sidebarContent = (
    <div className="flex flex-col h-full bg-[#113324] text-white w-64">
      <div className="flex items-center justify-between px-5 py-5 border-b border-white/10">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#2d7a4f] to-[#c99a2e] flex items-center justify-center shadow-sm">
            <Sprout className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="font-bold text-lg tracking-tight leading-none">SaharaAI</div>
            <div className="text-[11px] text-emerald-200/80 mt-1">YOLO11-cls &amp; Crop Advisory</div>
          </div>
        </div>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1.5 rounded-lg hover:bg-white/10"
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activePage === item.id;
          return (
            <button
              key={item.id}
              onClick={() => {
                onNavigate(item.id);
                setMobileOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-left ${
                active
                  ? 'bg-[#2d7a4f] text-white shadow-sm ring-1 ring-white/15'
                  : 'text-emerald-100/80 hover:bg-white/10 hover:text-white'
              }`}
            >
              <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-[#f3cf6b]' : ''}`} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="p-4 border-t border-white/10 bg-[#0d281c]">
        <div className="text-[11px] uppercase tracking-wider text-emerald-200/70 font-semibold mb-2">
          System Status
        </div>
        <div className="space-y-1.5 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-emerald-100/80">YOLO11s-cls</span>
            <span
              className={`inline-flex items-center gap-1.5 font-medium ${
                health?.model_loaded ? 'text-emerald-300' : 'text-amber-300'
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  health?.model_loaded ? 'bg-emerald-400' : 'bg-amber-400'
                }`}
              />
              {health?.model_loaded ? 'Ready' : 'Loading'}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-emerald-100/80">Compute</span>
            <span className="text-emerald-100 truncate max-w-[120px]" title={health?.device || ''}>
              {health?.device ? (health.device.includes('NVIDIA') ? 'CUDA GPU' : health.device) : '—'}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-emerald-100/80">Gemini AI</span>
            <span className={health?.gemini_configured ? 'text-emerald-300' : 'text-amber-200'}>
              {health?.gemini_configured ? 'Enabled' : 'Fallback Mode'}
            </span>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Mobile top bar */}
      <div className="lg:hidden sticky top-0 z-30 flex items-center justify-between bg-[#113324] text-white px-4 py-3 shadow-sm">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#2d7a4f] to-[#c99a2e] flex items-center justify-center">
            <Sprout className="w-4 h-4 text-white" />
          </div>
          <span className="font-bold text-base">SaharaAI</span>
        </div>
        <button
          onClick={() => setMobileOpen(true)}
          className="p-2 rounded-lg hover:bg-white/10"
          aria-label="Open navigation"
        >
          <Menu className="w-5 h-5" />
        </button>
      </div>

      {/* Desktop fixed sidebar */}
      <aside className="hidden lg:block shrink-0 sticky top-0 h-screen">{sidebarContent}</aside>

      {/* Mobile slide-over drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/50 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative z-10 h-full">{sidebarContent}</div>
        </div>
      )}
    </>
  );
}
