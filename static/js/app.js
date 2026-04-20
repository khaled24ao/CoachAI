/**
 * CoachAI - Single Page Application
 * Vanilla JavaScript - No frameworks
 */

// ===================================
// Configuration
// ===================================

const CONFIG = {
  API_BASE: '/api/v1',
  TOKEN_KEY: 'coachai_token',
  USER_KEY: 'coachai_user',
  MAX_RETRIES: 1,
  REQUEST_TIMEOUT: 30000,
};

// ===================================
// State Management
// ===================================

const state = {
  user: null,
  token: null,
  currentPage: 'auth',
  insightsUnread: 0,
  chatHistory: [],
  isLoading: false,
};

// ===================================
// DOM Elements (cached)
// ===================================

const elements = {};

function cacheElements() {
  elements.authPage = document.getElementById('auth-page');
  elements.mainLayout = document.getElementById('main-layout');
  elements.loadingOverlay = document.getElementById('loading-overlay');

  // Auth
  elements.loginForm = document.getElementById('login-form');
  elements.registerForm = document.getElementById('register-form');
  elements.loginError = document.getElementById('login-error');
  elements.registerError = document.getElementById('register-error');
  elements.tabBtns = document.querySelectorAll('.tab-btn');

  // Sidebar
  elements.sidebar = document.getElementById('sidebar');
  elements.sidebarToggle = document.getElementById('sidebar-toggle');
  elements.navItems = document.querySelectorAll('.nav-item');
  elements.logoutBtn = document.getElementById('logout-btn');
  elements.insightsBadge = document.getElementById('insights-badge');

  // Pages
  elements.dashboardPage = document.getElementById('dashboard-page');
  elements.chatPage = document.getElementById('chat-page');
  elements.goalsPage = document.getElementById('goals-page');
  elements.checkinPage = document.getElementById('checkin-page');
  elements.insightsPage = document.getElementById('insights-page');

  // Dashboard
  elements.greeting = document.getElementById('greeting');
  elements.streakCount = document.getElementById('streak-count');
  elements.todayMood = document.getElementById('today-mood');
  elements.todayEnergy = document.getElementById('today-energy');
  elements.checkinPrompt = document.getElementById('checkin-prompt');
  elements.checkinDone = document.getElementById('checkin-done');
  elements.quickCheckinBtn = document.getElementById('quick-checkin-btn');
  elements.goalsLoading = document.getElementById('goals-loading');
  elements.goalsEmpty = document.getElementById('goals-empty');
  elements.goalsList = document.getElementById('goals-list');
  elements.insightLoading = document.getElementById('insight-loading');
  elements.insightEmpty = document.getElementById('insight-empty');
  elements.insightCard = document.getElementById('insight-card');

  // Goals
  elements.goalForm = document.getElementById('goal-form');
  elements.goalsListPage = document.getElementById('goals-list-page');

  // Check-in
  elements.checkinForm = document.getElementById('checkin-form');
  elements.moodSlider = document.getElementById('mood-slider');
  elements.moodValue = document.getElementById('mood-value');
  elements.energySlider = document.getElementById('energy-slider');
  elements.energyValue = document.getElementById('energy-value');

  // Chat
  elements.chatMessages = document.getElementById('chat-messages');
  elements.chatInput = document.getElementById('chat-input');
  elements.chatSend = document.getElementById('chat-send');
  elements.chatLoading = document.getElementById('chat-loading');

  // Insights
  elements.insightsList = document.getElementById('insights-list');
  elements.insightsEmpty = document.getElementById('insights-empty');

  // Toast
  elements.toast = document.getElementById('toast');
}

// ===================================
// Utility Functions
// ===================================

function showLoading(show = true) {
  state.isLoading = show;
  elements.loadingOverlay.classList.toggle('hidden', !show);
}

function showToast(message, type = 'info') {
  const toast = elements.toast;
  toast.textContent = message;
  toast.className = `toast show ${type}`;

  setTimeout(() => {
    toast.classList.remove('show');
  }, 3000);
}

function formatTimeOfDay() {
  const hour = new Date().getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 17) return 'Good afternoon';
  return 'Good evening';
}

function formatDate(dateStr) {
  return new Date(dateStr).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  });
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

function capitalize(str) {
  return str.charAt(0).toUpperCase() + str.slice(1);
}

function calculateStreak(checkins) {
  if (!checkins || checkins.length === 0) return 0;
  const dates = new Set(checkins.map(c => c.checkin_date));
  let streak = 0;
  let current = new Date();
  current.setHours(0, 0, 0, 0);
  while (true) {
    const dateStr = current.toISOString().split('T')[0];
    if (dates.has(dateStr)) {
      streak++;
      current.setDate(current.getDate() - 1);
    } else {
      break;
    }
  }
  return streak;
}

// ===================================
// API Client
// ===================================

async function apiRequest(endpoint, options = {}) {
  const url = `${CONFIG.API_BASE}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  if (state.token && !endpoint.includes('/auth/')) {
    headers['Authorization'] = `Bearer ${state.token}`;
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), CONFIG.REQUEST_TIMEOUT);

  try {
    const response = await fetch(url, {
      ...options,
      headers,
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    const data = await response.json();

    if (!response.ok) {
      const errorMsg = data?.error?.message || 'Request failed';
      throw new Error(errorMsg);
    }

    return data;
  } catch (error) {
    clearTimeout(timeoutId);

    if (error.name === 'AbortError') {
      throw new Error('Request timeout');
    }

    if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
      throw new Error('Network error - check your connection');
    }

    throw error;
  }
}

// ===================================
// Authentication
// ===================================

async function register(username, email, password) {
  const data = await apiRequest('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ username, email, password }),
  });

  return data;
}

async function login(email, password) {
  const data = await apiRequest('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });

  return data;
}

async function getCurrentUser() {
  const data = await apiRequest('/auth/me', { method: 'GET' });
  return data.data.user;
}

function storeAuth(token, user) {
  state.token = token;
  state.user = user;
  localStorage.setItem(CONFIG.TOKEN_KEY, token);
  localStorage.setItem(CONFIG.USER_KEY, JSON.stringify(user));
}

function clearAuth() {
  state.token = null;
  state.user = null;
  localStorage.removeItem(CONFIG.TOKEN_KEY);
  localStorage.removeItem(CONFIG.USER_KEY);
}

function restoreAuth() {
  const token = localStorage.getItem(CONFIG.TOKEN_KEY);
  const userStr = localStorage.getItem(CONFIG.USER_KEY);

  if (token && userStr) {
    try {
      state.token = token;
      state.user = JSON.parse(userStr);
      return true;
    } catch (e) {
      clearAuth();
    }
  }
  return false;
}

// ===================================
// Dashboard
// ===================================

async function loadDashboard() {
  try {
    // Load all required data in parallel
    const [userRes, goalsRes, insightsRes, checkinRes, historyRes] = await Promise.all([
      apiRequest('/auth/me'),
      apiRequest('/goals?status=active'),
      apiRequest('/insights?unread=true'),
      apiRequest('/checkin/today'),
      apiRequest('/checkin/history?limit=30'),
    ]);

    state.user = userRes.data.user;

    // Update greeting
    elements.greeting.textContent = `${formatTimeOfDay()}, ${state.user.username}!`;

    // Calculate streak from history
    const streak = calculateStreak(historyRes?.data?.checkins || []);
    elements.streakCount.textContent = streak;

    // Load goals (dashboard shows first 3 only)
    const allGoals = goalsRes.data.goals || [];
    renderGoals(allGoals.slice(0, 3));

    // Load insights
    renderInsights(insightsRes.data.insights || []);
    updateInsightsBadge(insightsRes.data.unread_count || 0);

    // Check-in status
    if (checkinRes.data.exists) {
      elements.checkinPrompt.classList.add('hidden');
      elements.checkinDone.classList.remove('hidden');
      const mood = checkinRes.data.checkin?.mood;
      const energy = checkinRes.data.checkin?.energy;
      if (mood) elements.todayMood.textContent = `${mood}/5`;
      if (energy) elements.todayEnergy.textContent = `${energy}/5`;
    } else {
      elements.checkinPrompt.classList.remove('hidden');
      elements.checkinDone.classList.add('hidden');
    }

  } catch (error) {
    console.error('Dashboard load error:', error);
    showToast('Failed to load dashboard', 'error');
  }
}

function renderGoals(goals) {
  if (goals.length === 0) {
    elements.goalsLoading.classList.add('hidden');
    elements.goalsEmpty.classList.remove('hidden');
    elements.goalsList.classList.add('hidden');
    return;
  }

  elements.goalsLoading.classList.add('hidden');
  elements.goalsEmpty.classList.add('hidden');
  elements.goalsList.classList.remove('hidden');

  elements.goalsList.innerHTML = goals.map(goal => `
    <div class="goal-card" data-id="${goal.id}">
      <div class="goal-info">
        <h3>${escapeHtml(goal.title)}</h3>
        <div class="goal-meta">
          <span class="goal-category">${getCategoryIcon(goal.category)} ${capitalize(goal.category)}</span>
          <span class="goal-status status-${goal.status}">${goal.status}</span>
        </div>
      </div>
      <div class="goal-actions">
        <button class="btn-icon" onclick="deleteGoal(${goal.id})" title="Delete">🗑️</button>
      </div>
    </div>
  `).join('');
}

function renderGoalsPage(goals) {
  if (goals.length === 0) {
    elements.goalsListPage.innerHTML = '<div class="empty-state"><p>No active goals. Create one above!</p></div>';
    return;
  }
  elements.goalsListPage.innerHTML = goals.map(goal => `
    <div class="goal-card" data-id="${goal.id}">
      <div class="goal-info">
        <h3>${escapeHtml(goal.title)}</h3>
        <div class="goal-meta">
          <span class="goal-category">${getCategoryIcon(goal.category)} ${capitalize(goal.category)}</span>
          <span class="goal-status status-${goal.status}">${goal.status}</span>
        </div>
      </div>
      <div class="goal-actions">
        <button class="btn-icon" onclick="deleteGoal(${goal.id})" title="Delete">🗑️</button>
      </div>
    </div>
  `).join('');
}

function getCategoryIcon(category) {
  const icons = {
    health: '🏃',
    career: '💼',
    learning: '📚',
    personal: '🌟',
  };
  return icons[category] || '🎯';
}

function renderInsights(insights) {
  if (insights.length === 0) {
    elements.insightLoading.classList.add('hidden');
    elements.insightEmpty.classList.remove('hidden');
    elements.insightCard.classList.add('hidden');
    return;
  }

  elements.insightLoading.classList.add('hidden');
  elements.insightEmpty.classList.add('hidden');

  // Show latest insight
  const latest = insights[0];
  elements.insightCard.classList.remove('hidden');
  elements.insightCard.innerHTML = `
    <div class="insight-type">${latest.insight_type}</div>
    <div class="insight-content">${escapeHtml(latest.content)}</div>
    <div class="insight-date">${formatDate(latest.created_at)}</div>
  `;

  // Render all in insights page
  elements.insightsList.innerHTML = insights.map(insight => `
    <div class="insight-card" data-id="${insight.id}">
      <div class="insight-type">${insight.insight_type}</div>
      <div class="insight-content">${escapeHtml(insight.content)}</div>
      <div class="insight-date">${formatDate(insight.created_at)}</div>
    </div>
  `).join('');
}

function updateInsightsBadge(count) {
  state.insightsUnread = count;
  elements.insightsBadge.textContent = count;
  elements.insightsBadge.classList.toggle('hidden', count === 0);
}

// ===================================
// Goals Management
// ===================================

async function createGoal(formData) {
  try {
    const data = await apiRequest('/goals', {
      method: 'POST',
      body: JSON.stringify(formData),
    });

    showToast('Goal created successfully!', 'success');
    elements.goalForm.reset();

    // Refresh dashboard if visible
    if (!elements.dashboardPage.classList.contains('hidden')) {
      loadDashboard();
    }
    // Refresh goals page if visible
    if (!elements.goalsPage.classList.contains('hidden')) {
      loadGoals();
    }

    return data.data.goal;
  } catch (error) {
    showToast(error.message || 'Failed to create goal', 'error');
    throw error;
  }
}

async function deleteGoal(goalId) {
  if (!confirm('Are you sure you want to delete this goal?')) return;

  try {
    await apiRequest(`/goals/${goalId}`, { method: 'DELETE' });
    showToast('Goal deleted', 'success');

    if (!elements.dashboardPage.classList.contains('hidden')) {
      loadDashboard();
    }
    if (!elements.goalsPage.classList.contains('hidden')) {
      loadGoals();
    }
  } catch (error) {
    showToast(error.message || 'Failed to delete goal', 'error');
  }
}

async function loadGoals() {
  try {
    const data = await apiRequest('/goals?status=active');
    renderGoalsPage(data.data.goals || []);
  } catch (error) {
    console.error('Failed to load goals:', error);
  }
}

// ===================================
// Check-in
// ===================================

function setupSliders() {
  elements.moodSlider.addEventListener('input', (e) => {
    elements.moodValue.textContent = e.target.value;
  });

  elements.energySlider.addEventListener('input', (e) => {
    elements.energyValue.textContent = e.target.value;
  });
}

async function submitCheckin(formData) {
  try {
    const data = await apiRequest('/checkin', {
      method: 'POST',
      body: JSON.stringify({
        mood: parseInt(formData.mood),
        energy: parseInt(formData.energy),
        wins: formData.wins || '',
        challenges: formData.challenges || '',
        tomorrow_plan: formData.tomorrow_plan || '',
      }),
    });

    showToast('Check-in recorded!', 'success');
    elements.checkinForm.reset();
    elements.moodValue.textContent = '3';
    elements.energyValue.textContent = '3';
    elements.moodSlider.value = 3;
    elements.energySlider.value = 3;

    // Update dashboard if visible
    if (!elements.dashboardPage.classList.contains('hidden')) {
      loadDashboard();
    }

    // Refresh insights as new one may have been created
    loadInsights();

    return data.data.checkin;
  } catch (error) {
    showToast(error.message || 'Failed to save check-in', 'error');
    throw error;
  }
}

async function loadTodayCheckin() {
  try {
    const data = await apiRequest('/checkin/today');
    if (data.data.exists) {
      const checkin = data.data.checkin;
      elements.moodSlider.value = checkin.mood;
      elements.energySlider.value = checkin.energy;
      elements.moodValue.textContent = checkin.mood;
      elements.energyValue.textContent = checkin.energy;
    }
  } catch (error) {
    console.error('Failed to load today check-in:', error);
  }
}

// ===================================
// Insights
// ===================================

async function loadInsights() {
  try {
    const data = await apiRequest('/insights');
    renderInsights(data.data.insights || []);
    updateInsightsBadge(data.data.unread_count || 0);
  } catch (error) {
    console.error('Failed to load insights:', error);
  }
}

async function markInsightRead(insightId) {
  try {
    await apiRequest(`/insights/${insightId}/read`, { method: 'POST' });
    state.insightsUnread = Math.max(0, state.insightsUnread - 1);
    updateInsightsBadge(state.insightsUnread);
  } catch (error) {
    console.error('Failed to mark insight read:', error);
  }
}

// ===================================
// Chat (Streaming)
// ===================================

function appendMessage(role, content) {
  const messageDiv = document.createElement('div');
  messageDiv.className = `message ${role}`;
  messageDiv.textContent = content;
  elements.chatMessages.appendChild(messageDiv);
  elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;

  state.chatHistory.push({ role, content });
}

async function sendChatMessage(message) {
  // Add user message
  appendMessage('user', message);

  // Show loading
  elements.chatSend.disabled = true;
  elements.chatLoading.classList.remove('hidden');

  try {
    const response = await fetch(`${CONFIG.API_BASE}/coach/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${state.token}`,
      },
      body: JSON.stringify({ message }),
    });

    if (!response.ok) {
      throw new Error('Chat request failed');
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let assistantMessage = '';
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message assistant';
    elements.chatMessages.appendChild(messageDiv);

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split('\n');

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data === '[DONE]') break;
          if (data.startsWith('[ERROR]')) {
            throw new Error(data);
          }
          assistantMessage += data;
          messageDiv.textContent = assistantMessage;
          elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
        }
      }
    }

    state.chatHistory.push({ role: 'assistant', content: assistantMessage });

  } catch (error) {
    console.error('Chat error:', error);
    showToast('Failed to get response from coach', 'error');
    appendMessage('assistant', 'Sorry, I encountered an error. Please try again.');
  } finally {
    elements.chatSend.disabled = false;
    elements.chatLoading.classList.add('hidden');
    elements.chatInput.value = '';
    elements.chatInput.focus();
  }
}

// ===================================
// Daily & Weekly Coaching
// ===================================

async function loadDailyCoaching() {
  try {
    const data = await apiRequest('/coach/daily');
    showToast('Daily coaching loaded', 'success');
    // Could display in modal or dedicated section
  } catch (error) {
    showToast(error.message, 'error');
  }
}

async function loadWeeklyReview() {
  try {
    const data = await apiRequest('/coach/weekly');
    showToast('Weekly review loaded', 'success');
    // Display review
  } catch (error) {
    showToast(error.message, 'error');
  }
}

// ===================================
// Navigation & Routing
// ===================================

function navigateTo(pageName) {
  // Update state
  state.currentPage = pageName;

  // Hide all pages
  document.querySelectorAll('.page').forEach(page => {
    page.classList.add('hidden');
  });

  // Show selected page
  const targetPage = document.getElementById(`${pageName}-page`);
  if (targetPage) {
    targetPage.classList.remove('hidden');
  }

  // Update nav items
  elements.navItems.forEach(item => {
    item.classList.toggle('active', item.dataset.page === pageName);
  });

  // Update URL without reload
  window.history.pushState({ page: pageName }, '', `#${pageName}`);

  // Load page-specific data
  switch (pageName) {
    case 'dashboard':
      loadDashboard();
      break;
    case 'goals':
      loadGoals();
      break;
    case 'checkin':
      loadTodayCheckin();
      break;
    case 'insights':
      loadInsights();
      break;
  }
}

function handleHashChange() {
  const hash = window.location.hash.slice(1) || 'dashboard';
  if (state.token) {
    navigateTo(hash);
  } else {
    showAuth();
  }
}

// ===================================
// Auth UI
// ===================================

function showAuth() {
  elements.authPage.classList.remove('hidden');
  elements.mainLayout.classList.add('hidden');
}

function showApp() {
  elements.authPage.classList.add('hidden');
  elements.mainLayout.classList.remove('hidden');
}

function setupAuthForms() {
  // Tab switching
  elements.tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      elements.tabBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      const tab = btn.dataset.tab;
      if (tab === 'login') {
        elements.loginForm.classList.remove('hidden');
        elements.registerForm.classList.add('hidden');
        elements.loginError.classList.add('hidden');
      } else {
        elements.loginForm.classList.add('hidden');
        elements.registerForm.classList.remove('hidden');
        elements.registerError.classList.add('hidden');
      }
    });
  });

  // Login
  elements.loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('login-email').value.trim();
    const password = document.getElementById('login-password').value;

    try {
      const data = await login(email, password);
      storeAuth(data.data.access_token, data.data.user);
      showToast('Welcome back!', 'success');
      initializeApp();
    } catch (error) {
      elements.loginError.textContent = error.message;
      elements.loginError.classList.remove('hidden');
    }
  });

  // Register
  elements.registerForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('register-username').value.trim();
    const email = document.getElementById('register-email').value.trim();
    const password = document.getElementById('register-password').value;

    try {
      const data = await register(username, email, password);
      storeAuth(data.data.access_token, data.data.user);
      showToast('Account created!', 'success');
      initializeApp();
    } catch (error) {
      elements.registerError.textContent = error.message;
      elements.registerError.classList.remove('hidden');
    }
  });

  // Logout
  elements.logoutBtn.addEventListener('click', () => {
    clearAuth();
    showAuth();
    showToast('Signed out', 'info');
  });
}

// ===================================
// Sidebar & Navigation
// ===================================

function setupNavigation() {
  // Sidebar toggle (mobile)
  elements.sidebarToggle.addEventListener('click', () => {
    elements.sidebar.classList.toggle('collapsed');
  });

  // Nav item clicks
  elements.navItems.forEach(item => {
    item.addEventListener('click', (e) => {
      e.preventDefault();
      const page = item.dataset.page;
      navigateTo(page);
    });
  });
}

// ===================================
// Goals Page
// ===================================

function setupGoalsForm() {
  elements.goalForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const formData = {
      title: document.getElementById('goal-title').value.trim(),
      description: document.getElementById('goal-description').value.trim(),
      category: document.getElementById('goal-category').value,
      target_date: document.getElementById('goal-target').value || null,
      status: 'active',
    };

    if (!formData.title || !formData.category) {
      showToast('Please fill in required fields', 'error');
      return;
    }

    const submitBtn = elements.goalForm.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    submitBtn.textContent = 'Creating...';

    try {
      await createGoal(formData);
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = 'Add Goal';
    }
  });
}

// ===================================
// Check-in Page
// ===================================

function setupCheckinForm() {
  setupSliders();

  elements.checkinForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const formData = {
      mood: elements.moodSlider.value,
      energy: elements.energySlider.value,
      wins: document.getElementById('checkin-wins').value,
      challenges: document.getElementById('checkin-challenges').value,
      tomorrow_plan: document.getElementById('checkin-tomorrow').value,
    };

    const submitBtn = elements.checkinForm.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    submitBtn.textContent = 'Saving...';

    try {
      await submitCheckin(formData);
      navigateTo('dashboard'); // Return to dashboard
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = 'Submit Check-in';
    }
  });

  // Quick check-in button on dashboard
  elements.quickCheckinBtn?.addEventListener('click', () => {
    navigateTo('checkin');
  });
}

// ===================================
// Chat Page
// ===================================

function setupChat() {
  elements.chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendChatMessage(elements.chatInput.value);
    }
  });

  elements.chatSend.addEventListener('click', () => {
    const message = elements.chatInput.value.trim();
    if (message) {
      sendChatMessage(message);
    }
  });
}

// ===================================
// Insights Page
// ===================================

function setupInsights() {
  // Event delegation for mark-as-read
  elements.insightsList.addEventListener('click', async (e) => {
    const card = e.target.closest('.insight-card');
    if (card) {
      const insightId = parseInt(card.dataset.id);
      await markInsightRead(insightId);
      card.style.opacity = '0.5';
      card.style.pointerEvents = 'none';
    }
  });
}

// ===================================
// Utilities
// ===================================

function capitalize(str) {
  return str.charAt(0).toUpperCase() + str.slice(1);
}

// ===================================
// Utilities
// ===================================

function showLoadingSkeleton() {
  elements.goalsLoading.classList.remove('hidden');
  elements.goalsEmpty.classList.add('hidden');
  elements.goalsList.classList.add('hidden');

  elements.insightLoading.classList.remove('hidden');
  elements.insightEmpty.classList.add('hidden');
  elements.insightCard.classList.add('hidden');
}

// ===================================
// App Initialization
// ===================================

function initializeApp() {
  cacheElements();
  setupAuthForms();
  setupNavigation();
  setupGoalsForm();
  setupCheckinForm();
  setupChat();
  setupInsights();

  // Check for existing auth
  if (restoreAuth()) {
    showApp();
    // Load initial page from hash or default
    const hash = window.location.hash.slice(1) || 'dashboard';
    navigateTo(hash);
  } else {
    showAuth();
  }
}

// ===================================
// Event Listeners
// ===================================

window.addEventListener('DOMContentLoaded', initializeApp);
window.addEventListener('hashchange', handleHashChange);

// Export for inline handlers
window.deleteGoal = deleteGoal;
