import { useCallback, useEffect, useState } from 'react';
import { api } from './api';
import AboutModelPage from './components/AboutModelPage';
import AdvisoryExplorerPage from './components/AdvisoryExplorerPage';
import AnalyticsPage from './components/AnalyticsPage';
import DetectPage from './components/DetectPage';
import HistoryPage from './components/HistoryPage';
import OverviewPage from './components/OverviewPage';
import Sidebar from './components/Sidebar';
import ToastContainer from './components/Toast';

export default function App() {
  const [activePage, setActivePage] = useState('overview');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [dashLoading, setDashLoading] = useState(true);
  const [selectedHistoryId, setSelectedHistoryId] = useState(null);
  const [toasts, setToasts] = useState([]);

  const notify = useCallback((message, type = 'info') => {
    const id = `${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }, []);

  const refreshAll = useCallback(async () => {
    try {
      const [h, d] = await Promise.all([api.getHealth(), api.getDashboard()]);
      setHealth(h);
      setDashboard(d);
    } catch (err) {
      notify(err.message || 'Unable to connect to SaharaAI backend.', 'error');
    } finally {
      setDashLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const handleOpenRecord = (recordId) => {
    setSelectedHistoryId(recordId);
    setActivePage('history');
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[#f4f8f5]">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        health={health}
        mobileOpen={mobileOpen}
        setMobileOpen={setMobileOpen}
      />

      <main className="flex-1 min-w-0 p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto w-full">
        {activePage === 'overview' && (
          <OverviewPage
            dashboard={dashboard}
            loading={dashLoading}
            onNavigate={setActivePage}
            onOpenRecord={handleOpenRecord}
          />
        )}
        {activePage === 'detect' && (
          <DetectPage onNotify={notify} onDataChanged={refreshAll} />
        )}
        {activePage === 'advisory' && (
          <AdvisoryExplorerPage
            classes={dashboard?.classes || []}
            onNotify={notify}
          />
        )}
        {activePage === 'history' && (
          <HistoryPage
            classes={dashboard?.classes || []}
            initialSelectedId={selectedHistoryId}
            onClearInitialSelected={() => setSelectedHistoryId(null)}
            onNotify={notify}
            onDataChanged={refreshAll}
          />
        )}
        {activePage === 'analytics' && (
          <AnalyticsPage dashboard={dashboard} onNavigate={setActivePage} />
        )}
        {activePage === 'about' && <AboutModelPage dashboard={dashboard} />}
      </main>

      <ToastContainer
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  );
}
