import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import DashboardLayout from './layouts/DashboardLayout';
import LoginPage from './pages/LoginPage';
import OverviewPage from './pages/OverviewPage';
import TransactionsPage from './pages/TransactionsPage';
import FraudMonitoringPage from './pages/FraudMonitoringPage';
import CustomerAnalyticsPage from './pages/CustomerAnalyticsPage';
import ReportsPage from './pages/ReportsPage';
import ModelPerformancePage from './pages/ModelPerformancePage';
import AuditLogsPage from './pages/AuditLogsPage';

function ProtectedRoute({ children }: { children: JSX.Element }) {
  const token = localStorage.getItem('efad_token');
  if (!token) return <Navigate to="/login" replace />;
  return <DashboardLayout>{children}</DashboardLayout>;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<ProtectedRoute><OverviewPage /></ProtectedRoute>} />
        <Route path="/transactions" element={<ProtectedRoute><TransactionsPage /></ProtectedRoute>} />
        <Route path="/fraud-monitoring" element={<ProtectedRoute><FraudMonitoringPage /></ProtectedRoute>} />
        <Route path="/customers" element={<ProtectedRoute><CustomerAnalyticsPage /></ProtectedRoute>} />
        <Route path="/reports" element={<ProtectedRoute><ReportsPage /></ProtectedRoute>} />
        <Route path="/models" element={<ProtectedRoute><ModelPerformancePage /></ProtectedRoute>} />
        <Route path="/audit-logs" element={<ProtectedRoute><AuditLogsPage /></ProtectedRoute>} />
      </Routes>
    </BrowserRouter>
  );
}
