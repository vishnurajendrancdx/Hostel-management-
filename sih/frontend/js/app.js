import { api } from './api.js';
import { ui } from './ui.js';
import { sound } from './sound.js';
import { studentView } from './views/studentView.js';
import { parentView } from './views/parentView.js';
import { rcView } from './views/rcView.js';
import { wardenView } from './views/wardenView.js';
import { gatekeeperView } from './views/gatekeeperView.js';
import { messStaffView } from './views/messStaffView.js';
import { adminView } from './views/adminView.js';

class App {
  constructor() {
    this.currentUser = null;
    this.currentView = null;
  }

  async init() {
    window.addEventListener('auth:unauthorized', () => {
      this.switchRole('STUDENT');
    });

    // Check if session exists; else default to Student demo login
    if (!api.token) {
      await api.demoSwitch('STUDENT');
    }

    try {
      this.currentUser = await api.getMe();
    } catch (e) {
      await api.demoSwitch('STUDENT');
      this.currentUser = await api.getMe();
    }

    this.updateHeaderUI();
    await this.mountViewForRole(this.currentUser.role);
    await this.refreshNotificationCount();
  }

  updateHeaderUI() {
    const nameEl = document.getElementById('header-user-name');
    const roleEl = document.getElementById('header-user-role');
    const avatarEl = document.getElementById('header-user-avatar');

    if (nameEl) nameEl.textContent = this.currentUser.full_name;
    if (roleEl) roleEl.textContent = this.currentUser.role.replace('_', ' ');
    if (avatarEl) avatarEl.src = this.currentUser.avatar_url || 'https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=150';

    // Highlight active demo button in top bar
    document.querySelectorAll('.demo-role-btn').forEach(btn => {
      btn.classList.remove('active');
      if (btn.dataset.role === this.currentUser.role) {
        btn.classList.add('active');
      }
    });
  }

  async switchRole(roleName, customEmail = null) {
    try {
      if (customEmail) {
        await api.login(customEmail, 'password123');
      } else {
        await api.demoSwitch(roleName);
      }
      this.currentUser = await api.getMe();
      sound.playSuccess();
      ui.toast(`Switched persona to: ${this.currentUser.full_name} (${this.currentUser.role})`, 'info');
      this.updateHeaderUI();
      await this.mountViewForRole(this.currentUser.role);
      await this.refreshNotificationCount();
    } catch (err) {
      sound.playError();
      ui.toast(`Switch failed: ${err.message}`, 'danger');
    }
  }

  async mountViewForRole(role) {
    const container = document.getElementById('main-view-container');
    if (!container) return;

    if (role === 'STUDENT') {
      this.currentView = studentView;
    } else if (role === 'PARENT') {
      this.currentView = parentView;
    } else if (role === 'RC') {
      this.currentView = rcView;
    } else if (role === 'WARDEN') {
      this.currentView = wardenView;
    } else if (role === 'GATEKEEPER') {
      this.currentView = gatekeeperView;
    } else if (role === 'MESS_STAFF') {
      this.currentView = messStaffView;
    } else if (role === 'ADMIN') {
      this.currentView = adminView;
    } else {
      this.currentView = studentView;
    }

    await this.currentView.render(container);
  }

  async refreshNotificationCount() {
    try {
      const notifs = await api.getNotifications();
      const unread = notifs.filter(n => !n.is_read).length;
      const countEl = document.getElementById('notif-badge-count');
      if (countEl) {
        countEl.textContent = unread;
        countEl.style.display = unread > 0 ? 'inline-block' : 'none';
      }
    } catch (e) {}
  }

  async openNotificationDrawer() {
    try {
      const notifs = await api.getNotifications();
      const listHtml = notifs.length === 0 ? `
        <div style="text-align: center; padding: 24px; color: var(--text-muted);">No notifications.</div>
      ` : `
        <div style="display: flex; flex-direction: column; gap: 8px;">
          ${notifs.map(n => `
            <div style="background: ${n.is_read ? 'rgba(15, 23, 42, 0.4)' : 'rgba(99, 102, 241, 0.15)'}; border-left: 3px solid ${n.priority === 'CRITICAL' ? 'var(--danger)' : n.priority === 'WARNING' ? 'var(--warning)' : 'var(--info)'}; padding: 10px 12px; border-radius: 6px; font-size: 0.82rem;">
              <div style="display: flex; justify-content: space-between; font-weight: 700; color: #fff; margin-bottom: 2px;">
                <span>${n.title}</span>
                <span style="font-size: 0.7rem; color: var(--text-muted);">${ui.formatDate(n.created_at)}</span>
              </div>
              <div style="color: var(--text-muted); font-size: 0.78rem;">${n.message}</div>
            </div>
          `).join('')}
        </div>
      `;

      ui.showModal(
        '🔔 Notifications & Alerts',
        listHtml,
        `
          <button class="btn btn-secondary btn-sm" onclick="window.app.markAllRead()">Mark All Read</button>
          <button class="btn btn-primary btn-sm" onclick="ui.closeModal()">Close</button>
        `
      );
    } catch (err) {
      ui.toast('Failed to load notifications', 'danger');
    }
  }

  async markAllRead() {
    try {
      await api.markAllNotificationsRead();
      ui.toast('Notifications marked as read', 'info');
      await this.refreshNotificationCount();
      ui.closeModal();
    } catch (e) {}
  }
}

export const app = new App();
window.app = app;

document.addEventListener('DOMContentLoaded', () => {
  app.init();
});
