import React, { useState, useEffect, useCallback } from 'react';
import { Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { getMe, logout as apiLogout } from './api';
import LoginPage from './pages/LoginPage';
import DigestPage from './pages/DigestPage';
import ArchivePage from './pages/ArchivePage';
import SettingsMenu from './components/SettingsMenu';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 600000, // 10 minutes
    },
  },
});

function ProtectedRoute({ user, children }) {
  if (user === null) {
    return <Navigate to="/login" replace />;
  }
  return children;
}

function NavBar({ user, onLogout }) {
  const navigate = useNavigate();

  if (!user) return null;

  return (
    <nav className="navbar">
      <span className="navbar-brand" onClick={() => navigate('/')}>
        Newsgrabber
      </span>
      <div className="navbar-links">
        <button className="nav-link" onClick={() => navigate('/')}>
          Digest
        </button>
        <button className="nav-link" onClick={() => navigate('/archive')}>
          Archive
        </button>
        <span className="navbar-user">{user.username}</span>
        <SettingsMenu onLogout={onLogout} />
      </div>
    </nav>
  );
}

export default function App() {
  // undefined = loading, null = not authenticated, object = authenticated
  const [user, setUser] = useState(undefined);
  const navigate = useNavigate();

  const checkAuth = useCallback(async () => {
    try {
      const me = await getMe();
      setUser(me);
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  const handleLogin = (userData) => {
    setUser(userData);
    navigate('/', { replace: true });
  };

  const handleLogout = async () => {
    try {
      await apiLogout();
    } catch {
      // ignore
    }
    setUser(null);
    navigate('/login', { replace: true });
  };

  if (user === undefined) {
    return <div className="loading">Loading...</div>;
  }

  return (
    <QueryClientProvider client={queryClient}>
      <div className="app">
        <NavBar user={user} onLogout={handleLogout} />
        <main className="main-content">
          <Routes>
            <Route
              path="/login"
              element={
                user ? (
                  <Navigate to="/" replace />
                ) : (
                  <LoginPage onLogin={handleLogin} />
                )
              }
            />
            <Route
              path="/"
              element={
                <ProtectedRoute user={user}>
                  <DigestPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/archive"
              element={
                <ProtectedRoute user={user}>
                  <ArchivePage />
                </ProtectedRoute>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </QueryClientProvider>
  );
}
