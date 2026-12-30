import React, { Suspense, lazy, useEffect, useState } from 'react';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { ToastProvider } from './contexts/ToastContext';
import { SplashScreen } from './components/splash/SplashScreen';
import { AppShell } from './components/layout/AppShell';
import { AuthPage } from './pages/AuthPage';
import type { AppRoute } from './types';

// Lazy-load route pages so initial mobile/PWA load stays lightweight
const DashboardPage = lazy(() => import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })));
const ExplorerPage = lazy(() => import('./pages/ExplorerPage').then((m) => ({ default: m.ExplorerPage })));
const MultiplayerPage = lazy(() => import('./pages/MultiplayerPage').then((m) => ({ default: m.MultiplayerPage })));
const ProfilePage = lazy(() => import('./pages/ProfilePage').then((m) => ({ default: m.ProfilePage })));
const BusinessPortalPage = lazy(() => import('./pages/BusinessPortalPage').then((m) => ({ default: m.BusinessPortalPage })));
const ControlPortalPage = lazy(() => import('./pages/ControlPortalPage').then((m) => ({ default: m.ControlPortalPage })));
const LegalPage = lazy(() => import('./pages/LegalPage').then((m) => ({ default: m.LegalPage })));

function RouteFallback() {
  return (
    <div className="eb-panel rounded-2xl p-8 text-center text-sm text-cyan-200 font-mono animate-pulse">
      Loading module...
    </div>
  );
}

function getNormalizedPath(): string {
  const path = window.location.pathname.replace(/\/+$/, '');
  return path || '/';
}

function EarthboundRouter() {
  const { user, loading, logout } = useAuth();
  const [entered, setEntered] = useState(false);
  const [route, setRoute] = useState<AppRoute>('dashboard');
  const [pathname, setPathname] = useState<string>(() => getNormalizedPath());

  useEffect(() => {
    const onPopState = () => setPathname(getNormalizedPath());
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  const navigatePath = (target: '/' | '/privacy' | '/delete-account', openAuth = false) => {
    if (window.location.pathname !== target) {
      window.history.pushState({}, '', target);
    }
    setPathname(target);
    if (openAuth) {
      setEntered(true);
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  if (pathname === '/privacy' || pathname === '/delete-account') {
    return (
      <Suspense fallback={<RouteFallback />}>
        <LegalPage
          view={pathname === '/privacy' ? 'privacy' : 'delete-account'}
          onNavigatePath={navigatePath}
        />
      </Suspense>
    );
  }

  if (loading) {
    return (
      <div className="min-h-[100dvh] flex flex-col items-center justify-center bg-[#030712] text-slate-200 gap-4">
        <img
          src="/assets/earthbound-emblem.jpg"
          alt="Loading EARTHBOUND"
          className="w-16 h-16 rounded-2xl border border-cyan-300/40 eb-spin-slow"
        />
        <span className="font-mono text-xs tracking-[0.2em] uppercase text-cyan-200">
          Initializing EARTHBOUND...
        </span>
      </div>
    );
  }

  if (!user) {
    if (!entered) {
      return <SplashScreen onEnter={() => setEntered(true)} />;
    }
    return <AuthPage onBackToSplash={() => setEntered(false)} onOpenLegal={(path) => navigatePath(path)} />;
  }

  return (
    <AppShell route={route} onNavigate={setRoute} user={user} onLogout={() => void logout()}>
      <Suspense fallback={<RouteFallback />}>
        {route === 'dashboard' && <DashboardPage onNavigate={setRoute} />}
        {route === 'explorer' && <ExplorerPage />}
        {route === 'multiplayer' && <MultiplayerPage />}
        {route === 'profile' && <ProfilePage />}
        {route === 'business' && <BusinessPortalPage />}
        {route === 'control' && <ControlPortalPage />}
      </Suspense>
    </AppShell>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <EarthboundRouter />
      </AuthProvider>
    </ToastProvider>
  );
}
