import React, { useCallback, useEffect, useState } from 'react';
import { Bell, Briefcase, Compass, Home, LogOut, ShieldCheck, Trophy, User as UserIcon } from 'lucide-react';
import type { AppRoute, NotificationsResponse, User } from '../../types';
import { api } from '../../services/api';
import { Button, Modal, getAvatarEmoji } from '../ui/Primitives';

const ADMIN_ROLES = new Set([
  'super_admin',
  'platform_admin',
  'mission_manager',
  'content_moderator',
  'advertiser_manager',
  'finance_manager',
  'customer_support',
  'analyst',
]);

export function AppShell({
  route,
  onNavigate,
  user,
  onLogout,
  children,
}: {
  route: AppRoute;
  onNavigate: (r: AppRoute) => void;
  user: User;
  onLogout: () => void;
  children: React.ReactNode;
}) {
  const isAdmin = ADMIN_ROLES.has(user.role);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifData, setNotifData] = useState<NotificationsResponse>({ unread_count: 0, notifications: [] });

  const loadNotifications = useCallback(async () => {
    try {
      setNotifData(await api.notifications());
    } catch {
      // ignore transient errors
    }
  }, []);

  useEffect(() => {
    void loadNotifications();
    const handler = () => void loadNotifications();
    window.addEventListener('eb-notifications-refresh', handler);
    return () => window.removeEventListener('eb-notifications-refresh', handler);
  }, [loadNotifications, route]);

  const navItems: Array<{ id: AppRoute; label: string; short: string; icon: React.ReactNode }> = [
    { id: 'dashboard', label: 'Home', short: 'Home', icon: <Home className="w-4 h-4" /> },
    { id: 'explorer', label: 'Earth Explorer', short: 'Explore', icon: <Compass className="w-4 h-4" /> },
    { id: 'multiplayer', label: 'Arena', short: 'Arena', icon: <Trophy className="w-4 h-4" /> },
    { id: 'business', label: 'Business', short: 'Business', icon: <Briefcase className="w-4 h-4" /> },
    { id: 'control', label: 'Control', short: 'Control', icon: <ShieldCheck className="w-4 h-4" /> },
    { id: 'profile', label: 'Profile', short: 'Profile', icon: <UserIcon className="w-4 h-4" /> },
  ];

  return (
    <div className="min-h-[100dvh] flex flex-col">
      <header className="sticky top-0 z-40 border-b border-sky-300/20 bg-[#040a16]/90 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
          <button
            type="button"
            onClick={() => onNavigate('dashboard')}
            className="flex items-center gap-2.5 text-left"
          >
            <img
              src="/assets/earthbound-emblem.jpg"
              alt="EARTHBOUND"
              className="w-9 h-9 rounded-lg border border-cyan-300/40 object-cover"
            />
            <div>
              <div className="font-display font-bold tracking-[0.18em] text-sm text-white leading-none">
                EARTHBOUND
              </div>
              <div className="text-[10px] font-mono text-cyan-200/80 tracking-wider mt-0.5 hidden sm:block">
                PLAYER · ARENA · BUSINESS · CONTROL
              </div>
            </div>
          </button>

          {/* Desktop Navigation */}
          <nav aria-label="Primary navigation" className="hidden lg:flex items-center gap-1">
            {navItems.map((item) => {
              const active = route === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onNavigate(item.id)}
                  aria-current={active ? 'page' : undefined}
                  className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    active
                      ? 'bg-cyan-400/15 text-cyan-200 border border-cyan-300/40'
                      : 'text-slate-300 hover:text-white hover:bg-white/5 border border-transparent'
                  }`}
                >
                  {item.icon}
                  <span>{item.label}</span>
                  {item.id === 'control' && isAdmin && (
                    <span className="w-1.5 h-1.5 rounded-full bg-amber-400" aria-hidden="true" />
                  )}
                </button>
              );
            })}
          </nav>

          {/* Right User Summary + Notifications Bell */}
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setNotifOpen(true);
                void loadNotifications();
              }}
              aria-label={`Notifications (${notifData.unread_count} unread)`}
              className="relative p-2 rounded-lg text-slate-300 hover:text-white hover:bg-white/5 transition-colors"
            >
              <Bell className="w-4 h-4" />
              {notifData.unread_count > 0 && (
                <span className="absolute top-1 right-1 min-w-[16px] h-4 rounded-full bg-[#f5c542] text-[#030712] text-[10px] font-bold flex items-center justify-center px-1">
                  {notifData.unread_count}
                </span>
              )}
            </button>

            <button
              type="button"
              onClick={() => onNavigate('profile')}
              className="flex items-center gap-2 rounded-full border border-sky-300/25 bg-[#0b162c] pl-1.5 pr-3 py-1 hover:border-cyan-300/50 transition-colors"
            >
              <span className="w-7 h-7 rounded-full bg-cyan-400/15 flex items-center justify-center text-sm">
                {getAvatarEmoji(user.profile.avatar_key)}
              </span>
              <span className="text-xs font-medium text-slate-100 hidden sm:inline">
                {user.profile.username}
              </span>
              <span className="text-[11px] font-mono text-amber-300 font-semibold">
                LVL {user.stats.level}
              </span>
            </button>

            <button
              type="button"
              onClick={onLogout}
              title="Sign out"
              aria-label="Sign out"
              className="p-2 rounded-lg text-slate-300 hover:text-white hover:bg-white/5 transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 py-6 pb-24 lg:pb-10">
        {children}
      </main>

      {/* Mobile / Tablet Bottom Navigation */}
      <nav
        aria-label="Mobile navigation"
        className="lg:hidden fixed bottom-0 left-0 right-0 z-40 border-t border-sky-300/20 bg-[#040a16]/95 backdrop-blur-md px-1 py-1.5 flex items-center justify-around"
      >
        {navItems.map((item) => {
          const active = route === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onNavigate(item.id)}
              aria-current={active ? 'page' : undefined}
              className={`flex flex-col items-center justify-center gap-0.5 px-2 py-1.5 rounded-lg min-w-[48px] text-[10px] font-medium ${
                active ? 'text-cyan-300' : 'text-slate-400'
              }`}
            >
              {item.icon}
              <span>{item.short}</span>
            </button>
          );
        })}
      </nav>

      {/* Notifications Drawer Modal */}
      <Modal
        open={notifOpen}
        onClose={() => setNotifOpen(false)}
        titleId="notifications-modal-title"
        title="Notifications"
      >
        <div className="flex flex-col gap-3 max-h-[65vh] overflow-y-auto">
          {notifData.unread_count > 0 && (
            <div className="flex justify-end">
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={async () => {
                  await api.markAllNotificationsRead();
                  await loadNotifications();
                }}
              >
                Mark all read
              </Button>
            </div>
          )}
          {notifData.notifications.length === 0 ? (
            <p className="text-sm text-slate-400">No notifications yet. Team invites, treasure unlocks, and event RSVPs appear here.</p>
          ) : (
            notifData.notifications.map((n) => (
              <div
                key={n.id}
                className={`rounded-xl border p-3 text-xs ${
                  n.read_at ? 'border-sky-300/15 bg-[#050b18]/60 text-slate-300' : 'border-cyan-300/40 bg-cyan-950/25 text-white'
                }`}
              >
                <div className="font-semibold">{n.title}</div>
                <p className="mt-0.5 text-slate-300">{n.body}</p>
                <div className="text-[10px] font-mono text-slate-400 mt-1">
                  {new Date(n.created_at).toLocaleString()}
                </div>
              </div>
            ))
          )}
        </div>
      </Modal>
    </div>
  );
}
