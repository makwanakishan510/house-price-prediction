/**
 * HOUSEPREDICT 2.0 - Centralized API Service Client
 * High-performance Vanilla JS Fetch API client connecting the frontend directly
 * to the Flask Backend and MySQL/SQLite database.
 */
(() => {
  const isDirectFlask = window.location.protocol.startsWith('http') && 
                        (window.location.port === '5000' || window.location.port === '');
  const API_BASE = isDirectFlask ? '/api' : 'http://127.0.0.1:5000/api';

  const TOKEN_KEY = 'hp_auth_token';
  const USER_KEY = 'hp_current_user';

  async function request(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;
    let token = localStorage.getItem(TOKEN_KEY);

    // Auto-authenticate as default demo role if token is missing on mutating requests
    if (!token && options.method && options.method !== 'GET' && !endpoint.startsWith('/auth/')) {
      try {
        const u = api.getUserLocal();
        const isSellerPage = location.pathname.includes('seller') || location.pathname.includes('add-property') || location.pathname.includes('manage-properties');
        const role = u ? (u.role || (isSellerPage ? 'Seller' : 'Buyer')) : (isSellerPage ? 'Seller' : 'Buyer');
        const email = (u && u.email) || (role === 'Seller' ? 'seller@example.com' : 'buyer@example.com');
        const password = role === 'Seller' ? 'SellerPass2026' : 'BuyerPass2026';
        const authRes = await fetch(`${API_BASE}/auth/login`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, password })
        });
        const authData = await authRes.json();
        if (authData && authData.token) {
          token = authData.token;
          localStorage.setItem(TOKEN_KEY, token);
          if (authData.data) localStorage.setItem(USER_KEY, JSON.stringify(authData.data));
        }
      } catch (e) {}
    }

    const u = api.getUserLocal();
    const isSeller = location.pathname.includes('seller') || location.pathname.includes('add-property') || location.pathname.includes('manage-properties');
    const roleHeader = (u && u.role) ? u.role : (isSeller ? 'Seller' : 'Buyer');

    const headers = {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      'X-Demo-Role': roleHeader,
      ...(options.headers || {})
    };

    let response;
    try {
      response = await fetch(url, {
        ...options,
        headers,
        credentials: 'include'
      });
    } catch (networkErr) {
      console.error(`[API Network Error] Connection to ${url} failed:`, networkErr);
      const connErr = new Error("Unable to connect to HOUSEPREDICT backend API at http://127.0.0.1:5000. Please ensure the Python Flask backend is running.");
      connErr.isNetworkError = true;
      throw connErr;
    }

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      const message = data.message || `Request failed with status ${response.status}`;
      const apiErr = new Error(message);
      apiErr.isApiError = true;
      apiErr.status = response.status;
      apiErr.data = data;
      throw apiErr;
    }

    return data;
  }

  const api = {
    BASE_URL: API_BASE,

    // ==========================================
    // 1. AUTHENTICATION & IDENTITY
    // ==========================================
    async login(email, password, role) {
      const payload = { email, password };
      if (role) payload.role = role;
      const res = await request('/auth/login', {
        method: 'POST',
        body: JSON.stringify(payload)
      });
      if (res && res.token) {
        localStorage.setItem(TOKEN_KEY, res.token);
      }
      if (res && res.data) {
        localStorage.setItem(USER_KEY, JSON.stringify(res.data));
      }
      return res;
    },

    async register(userData) {
      // Store registration details in temporary session storage for pre-filling login form smoothly
      try {
        sessionStorage.setItem('hp_last_registered', JSON.stringify({
          email: userData.email,
          role: userData.role || 'Buyer',
          name: userData.name
        }));
      } catch (e) {}

      const res = await request('/auth/register', {
        method: 'POST',
        body: JSON.stringify(userData)
      });
      return res;
    },

    async logout() {
      try {
        await request('/auth/logout', { method: 'POST' });
      } catch (e) {}
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    },

    async getCurrentUser() {
      try {
        const res = await request('/auth/me');
        if (res && res.data) {
          localStorage.setItem(USER_KEY, JSON.stringify(res.data));
          return res.data;
        }
      } catch (e) {
        return this.getUserLocal();
      }
      return this.getUserLocal();
    },

    getUserLocal() {
      try {
        const str = localStorage.getItem(USER_KEY);
        return str ? JSON.parse(str) : null;
      } catch (e) {
        return null;
      }
    },

    async updateProfile(profileData) {
      const res = await request('/auth/profile', {
        method: 'PUT',
        body: JSON.stringify(profileData)
      });
      if (res && res.data) {
        const current = this.getUserLocal() || {};
        const updated = { ...current, ...res.data };
        localStorage.setItem(USER_KEY, JSON.stringify(updated));
      }
      return res;
    },

    // ==========================================
    // 2. PROPERTIES (BUYER & SELLER)
    // ==========================================
    async getProperties(params = {}) {
      const cleanParams = {};
      Object.keys(params).forEach(k => {
        if (params[k] !== undefined && params[k] !== null && params[k] !== '') {
          cleanParams[k] = params[k];
        }
      });
      const query = new URLSearchParams(cleanParams).toString();
      const endpoint = query ? `/properties?${query}` : '/properties';
      return await request(endpoint);
    },

    async getProperty(id) {
      return await request(`/properties/${id}`);
    },

    async createProperty(propertyData) {
      return await request('/properties', {
        method: 'POST',
        body: JSON.stringify(propertyData)
      });
    },

    async updateProperty(id, propertyData) {
      return await request(`/properties/${id}`, {
        method: 'PUT',
        body: JSON.stringify(propertyData)
      });
    },

    async deleteProperty(id) {
      return await request(`/properties/${id}`, {
        method: 'DELETE'
      });
    },

    async uploadPropertyImage(file) {
      const token = localStorage.getItem(TOKEN_KEY);
      const formData = new FormData();
      formData.append('image', file);

      const url = `${API_BASE}/properties/upload-image`;
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: formData,
        credentials: 'include'
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.message || 'Image upload failed');
      }
      return data;
    },

    // ==========================================
    // 3. CATEGORIES
    // ==========================================
    async getCategories() {
      return await request('/categories');
    },

    async getCategory(id) {
      return await request(`/categories/${id}`);
    },

    async createCategory(catData) {
      return await request('/categories', {
        method: 'POST',
        body: JSON.stringify(catData)
      });
    },

    async updateCategory(id, catData) {
      return await request(`/categories/${id}`, {
        method: 'PUT',
        body: JSON.stringify(catData)
      });
    },

    async deleteCategory(id) {
      return await request(`/categories/${id}`, {
        method: 'DELETE'
      });
    },

    // ==========================================
    // 4. ML PRICE PREDICTION
    // ==========================================
    async predictPrice(features) {
      return await request('/predictions', {
        method: 'POST',
        body: JSON.stringify({ ...features, save_history: true })
      });
    },

    async getPredictionHistory() {
      return await request('/predictions/history');
    },

    async getPredictionDetail(id) {
      return await request(`/predictions/${id}`);
    },

    async deletePrediction(id) {
      return await request(`/predictions/${id}`, {
        method: 'DELETE'
      });
    },

    // ==========================================
    // 5. SHORTLIST
    // ==========================================
    async getShortlist() {
      return await request('/shortlist');
    },

    async addToShortlist(propertyId) {
      return await request('/shortlist', {
        method: 'POST',
        body: JSON.stringify({ property_id: propertyId })
      });
    },

    async removeFromShortlist(propertyId) {
      return await request(`/shortlist/${propertyId}`, {
        method: 'DELETE'
      });
    },

    async checkShortlistStatus(propertyId) {
      return await request(`/shortlist/status/${propertyId}`);
    },

    // ==========================================
    // 6. ENQUIRIES
    // ==========================================
    async getEnquiries(params = {}) {
      const cleanParams = {};
      Object.keys(params).forEach(k => {
        if (params[k] !== undefined && params[k] !== null && params[k] !== '') {
          cleanParams[k] = params[k];
        }
      });
      const query = new URLSearchParams(cleanParams).toString();
      const endpoint = query ? `/enquiries?${query}` : '/enquiries';
      return await request(endpoint);
    },

    async createEnquiry(enquiryData) {
      return await request('/enquiries', {
        method: 'POST',
        body: JSON.stringify(enquiryData)
      });
    },

    async updateEnquiryStatus(enquiryId, status) {
      return await request(`/enquiries/${enquiryId}/status`, {
        method: 'PUT',
        body: JSON.stringify({ status })
      });
    },

    async deleteEnquiry(enquiryId) {
      return await request(`/enquiries/${enquiryId}`, {
        method: 'DELETE'
      });
    },

    // ==========================================
    // 7. REVIEWS & RATINGS
    // ==========================================
    async getReviews(propertyId) {
      const endpoint = propertyId ? `/reviews?property_id=${propertyId}` : '/reviews';
      return await request(endpoint);
    },

    async submitReview(propertyId, rating, comment) {
      return await request('/reviews', {
        method: 'POST',
        body: JSON.stringify({ property_id: propertyId, rating, comment })
      });
    },

    // ==========================================
    // 8. PAYMENTS & TRANSACTIONS
    // ==========================================
    async createRazorpayOrder(propertyId) {
      return await request('/payments/razorpay/create-order', {
        method: 'POST',
        body: JSON.stringify({ property_id: propertyId })
      });
    },

    async verifyRazorpayPayment(verificationData) {
      return await request('/payments/razorpay/verify', {
        method: 'POST',
        body: JSON.stringify(verificationData)
      });
    },

    async getTokenPaidStatus() {
      return await request('/payments/token-paid-status');
    },

    async processDemoPayment(propertyId, paymentMethod = 'UPI (Demo)', scenario = 'success', amount = null) {
      const payload = { property_id: propertyId, payment_method: paymentMethod, scenario };
      if (amount !== null && amount !== undefined) payload.amount = amount;
      return await request('/payments/demo', {
        method: 'POST',
        body: JSON.stringify(payload)
      });
    },

    async getPaymentHistory() {
      return await request('/payments/history');
    },

    async getPaymentReceipt(paymentIdOrRef) {
      if (typeof paymentIdOrRef === 'number' || /^\d+$/.test(String(paymentIdOrRef).trim())) {
        return await request(`/payments/${paymentIdOrRef}`);
      }
      return await request(`/payments/receipt/${encodeURIComponent(paymentIdOrRef)}`);
    },

    // ==========================================
    // 9. ADMIN & REPORTING
    // ==========================================
    async getAdminDashboard() {
      return await request('/admin/dashboard');
    },

    async getAdminUsers(role) {
      const q = role ? `?role=${role}` : '';
      return await request(`/admin/users${q}`);
    },

    async getAdminCustomers(role) {
      const q = role ? `?role=${role}` : '';
      return await request(`/admin/customers${q}`);
    },

    async updateUserStatus(userId, status) {
      return await request(`/admin/users/${userId}/status`, {
        method: 'PUT',
        body: JSON.stringify({ status })
      });
    },

    async getAdminMlModels() {
      return await request('/admin/ml-models');
    },

    async getReports(type = 'properties', filters = {}) {
      const params = new URLSearchParams({ type, ...filters });
      return await request(`/reports/preview?${params.toString()}`);
    },

    async getReportSummary() {
      return await request('/reports/summary');
    },

    getReportPdfUrl(type, filters = {}) {
      const token = localStorage.getItem(TOKEN_KEY) || '';
      const cleanFilters = {};
      for (const [k, v] of Object.entries(filters)) {
        if (v !== undefined && v !== null && v !== '' && v !== 'all') {
          cleanFilters[k] = v;
        }
      }
      const params = new URLSearchParams({ type, token, ...cleanFilters });
      return `${API_BASE}/reports/pdf?${params.toString()}`;
    },

    // ==========================================
    // 10. UNIVERSAL IMAGE RESOLUTION UTILITIES
    // ==========================================
    resolvePropertyImage(imagePath, fallback) {
      const defaultFallback = 'assets/images/properties/architectural_photograph_of_a_luxury_modern_apartment_building_exterior_in.png';
      let path = (imagePath || '').trim();
      if (!path) path = fallback || defaultFallback;

      if (path.startsWith('data:') || path.startsWith('http://') || path.startsWith('https://')) {
        return path;
      }

      // Normalize slashes
      path = path.replace(/\\/g, '/');

      // Strip redundant prefixes
      while (path.startsWith('./')) path = path.slice(2);
      while (path.startsWith('/')) path = path.slice(1);

      const isPagesDir = window.location.pathname.includes('/pages/');

      if (path.startsWith('../')) {
        return isPagesDir ? path : path.replace(/^\.\.\//, '');
      }

      return isPagesDir ? `../${path}` : path;
    },

    getDefaultPropertyImage() {
      const isPagesDir = window.location.pathname.includes('/pages/');
      const base = 'assets/images/properties/architectural_photograph_of_a_luxury_modern_apartment_building_exterior_in.png';
      return isPagesDir ? `../${base}` : base;
    }
  };

  // Expose globally on window
  window.HP_API = api;
})();
