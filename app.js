(() => {
  const routes = {
    home:'index.html', properties:'pages/properties.html', prediction:'pages/prediction.html',
    login:'pages/login.html', register:'pages/login.html#register',
    'get-started':'pages/login.html#register', 'getstarted':'pages/login.html#register',
    details:'pages/property-details.html', how:'index.html#how-it-works', about:'pages/about.html',
    'property-details':'pages/property-details.html',
    'buyer-dashboard':'pages/buyer-dashboard.html',
    'seller-dashboard':'pages/seller-dashboard.html',
    'admin-dashboard':'pages/admin-dashboard.html',
    'buyer-enquiries':'pages/buyer-enquiries.html',
    'buyer-purchases':'pages/buyer-purchases.html',
    'buyer-reviews':'pages/buyer-reviews.html',
    'buyer-viewed':'pages/buyer-viewed.html',
    'buyer-profile':'pages/buyer-profile.html',
    'seller-profile':'pages/seller-profile.html',
    'profile-settings':'pages/buyer-profile.html',
    'buyer-profile-settings':'pages/buyer-profile.html',
    'seller-profile-settings':'pages/seller-profile.html',
    'profile':'pages/buyer-profile.html',
    'admin-settings':'pages/admin-settings.html',
    'shortlist':'pages/shortlist.html',
    'compare':'pages/compare.html',
    'prediction-history':'pages/prediction-history.html'
  };
  const rootPrefix = location.pathname.includes('/pages/') ? '../' : '';
  function getCurrentUserRole() {
    try {
      const u = (window.HP_API && window.HP_API.getUserLocal()) || null;
      return (u && u.role ? u.role.toLowerCase() : 'buyer');
    } catch (e) {
      return 'buyer';
    }
  }
  function go(route) {
    if (!route) return;
    if (route === 'dashboard') {
      const role = getCurrentUserRole();
      route = role === 'seller' ? 'seller-dashboard' : role === 'admin' ? 'admin-dashboard' : 'buyer-dashboard';
    }
    if (route === 'profile' || route === 'profile-settings' || route === 'buyer-profile-settings' || route === 'seller-profile-settings') {
      const role = getCurrentUserRole();
      route = role === 'seller' ? 'seller-profile' : role === 'admin' ? 'admin-settings' : 'buyer-profile';
    }
    if (route.startsWith('#')) {
      location.hash = route.slice(1);
      return;
    }
    const [path, hash] = route.split('#');
    const mapped = routes[path] || (path && path.endsWith('.html') && !path.includes('/') ? `pages/${path}` : path);
    let target = mapped;
    if (!target) return;
    if (!target.startsWith('../') && !target.startsWith('http') && location.pathname.includes('/pages/')) {
      target = `../${target}`;
    }
    if (hash) target += `#${hash}`;
    location.href = target;
  }
  function normalizeWorkspaceLinks() {
    const path = location.pathname;
    const buyerPages = /\/(buyer-dashboard|buyer-enquiries|buyer-profile|buyer-purchases|buyer-reviews|buyer-viewed|compare|my-enquiries|my-purchases|my-reviews|prediction-history|profile|shortlist|viewed-properties)\.html$/;
    const sellerPages = /\/(add-property|manage-properties|property-enquiries|property-reviews|seller-dashboard|seller-enquiries|seller-performance|seller-price-predictions|seller-profile|seller-properties|seller-reviews|seller-transactions)\.html$/;
    const isBuyer = buyerPages.test(path);
    const isSeller = sellerPages.test(path);
    const dashboard = isBuyer ? 'buyer-dashboard.html' : isSeller ? 'seller-dashboard.html' : null;
    if (dashboard) {
      document.querySelectorAll('a[href$="admin-dashboard.html"]').forEach(link => { link.href = dashboard; });
    }
    const profilePage = isBuyer ? 'buyer-profile.html' : isSeller ? 'seller-profile.html' : null;
    if (profilePage) {
      document.querySelectorAll('a[href*="admin-settings.html"]').forEach(link => { link.href = profilePage; });
      document.querySelectorAll('a[data-path="profile-settings"], a[data-path="buyer-profile-settings"], a[data-path="seller-profile-settings"]').forEach(link => {
        link.href = profilePage;
      });
    }
    if (isBuyer) {
      document.querySelectorAll('a[href*="seller-enquiries.html"]').forEach(link => {
        if (!link.closest('.footer-col-list, .footer-links-list, .footer-col-links')) {
          link.href = 'buyer-enquiries.html';
        }
      });
      document.querySelectorAll('a[href*="seller-price-predictions.html"]').forEach(link => {
        link.href = 'prediction.html';
      });
    }
    applyConsistentUserIdentity();
  }

  function applyConsistentUserIdentity() {
    let u = null;
    try {
      if (window.HP_API && typeof window.HP_API.getUserLocal === 'function') {
        u = window.HP_API.getUserLocal();
      } else {
        const str = localStorage.getItem('hp_current_user');
        if (str) u = JSON.parse(str);
      }
    } catch (e) {}

    const path = location.pathname;
    const buyerPages = /\/(buyer-dashboard|buyer-enquiries|buyer-profile|buyer-purchases|buyer-reviews|buyer-viewed|compare|my-enquiries|my-purchases|my-reviews|prediction-history|profile|shortlist|viewed-properties)\.html$/;
    const sellerPages = /\/(add-property|manage-properties|property-enquiries|property-reviews|seller-dashboard|seller-enquiries|seller-performance|seller-price-predictions|seller-profile|seller-properties|seller-reviews|seller-transactions)\.html$/;
    const adminPages = /\/(admin-dashboard|admin-customers|admin-properties|admin-property-management|admin-categories|admin-locations|admin-location|admin-predictions|admin-prediction|admin-payments|admin-ml-model|admin-reports|admin-settings)\.html$/;

    const isBuyer = buyerPages.test(path);
    const isSeller = sellerPages.test(path);
    const isAdmin = adminPages.test(path);

    // If no user is logged in, use gentle demo display only on dashboard/workspace pages without overwriting localStorage
    if (!u || !u.name) {
      if (isBuyer) u = { user_id: 1, name: 'Rahul Patel', role: 'Buyer', email: 'buyer@example.com' };
      else if (isSeller) u = { user_id: 2, name: 'Manan', role: 'Seller', email: 'seller@example.com' };
      else if (isAdmin) u = { user_id: 1, admin_id: 1, name: 'Manan', role: 'Admin', email: 'admin@housepredict.internal' };
    }

    if (!u || !u.name) return;

    const userInitial = u.name.trim().charAt(0).toUpperCase();
    const userRole = (u.role || (isSeller ? 'Seller' : isAdmin ? 'Admin' : 'Buyer')).trim();

    // 1. Update all user-name and user-meta-name elements across the page
    document.querySelectorAll('.user-meta-name, .user-name, [data-user-name], .profile-name, #profileNameHeading').forEach(el => {
      el.textContent = u.name;
    });

    // 2. Update user avatars
    document.querySelectorAll('.user-avatar, .avatar-circle, .profile-avatar').forEach(el => {
      if (el.children.length === 0 || el.textContent.trim().length <= 2) {
        el.textContent = userInitial;
      }
    });

    // 3. Update roles in subtitles
    document.querySelectorAll('.user-meta-role, .user-role').forEach(el => {
      el.textContent = `${userRole} · Ahmedabad`;
    });

    // 4. Update profile pills in seller / admin / buyer headers
    document.querySelectorAll('.profile-pill, .user-profile-pill').forEach(pill => {
      const span = pill.querySelector('span:not(.profile-pill-dot), div > div:first-child');
      if (span) {
        span.textContent = `${u.name} · ${userRole} · Ahmedabad`;
      }
    });

    // 5. Update main greeting headers ("Good Morning, [Name]" / "Welcome Back, [Name]")
    document.querySelectorAll('.page-title, .main-title, .greeting-title').forEach(titleEl => {
      const txt = titleEl.textContent;
      if (/Good\s+Morning/i.test(txt)) {
        titleEl.textContent = `Good Morning, ${u.name}`;
      } else if (/Welcome/i.test(txt)) {
        titleEl.textContent = `Welcome Back, ${u.name}`;
      }
    });

    // 6. Update form input values on profile/settings pages
    document.querySelectorAll('#inputFirstName, .settings-input[type="text"], input[name="name"], input[name="full_name"]').forEach(input => {
      if (!input.dataset.userEdited) input.value = u.name;
    });
    document.querySelectorAll('#inputEmail, #modalEmailInput, .settings-input[type="email"], input[name="email"]').forEach(input => {
      if (u.email && !input.dataset.userEdited) input.value = u.email;
    });
    document.querySelectorAll('#inputPhone, .settings-input[type="tel"], input[name="phone"]').forEach(input => {
      if (u.phone && !input.dataset.userEdited) input.value = u.phone;
    });

    // 7. Update Public Navigation Bar (index.html, properties.html, prediction.html, etc.)
    const isAuthPage = path.includes('login.html');
    if (!isAuthPage && !isBuyer && !isSeller && !isAdmin) {
      let realUser = null;
      try {
        const s = localStorage.getItem('hp_current_user');
        if (s) realUser = JSON.parse(s);
      } catch (e) {}

      if (realUser && realUser.name) {
        const dashPath = (realUser.role || '').toLowerCase() === 'seller' ? 'seller-dashboard.html' :
                         (realUser.role || '').toLowerCase() === 'admin' ? 'admin-dashboard.html' : 'buyer-dashboard.html';
        const targetUrl = path.includes('/pages/') ? dashPath : `pages/${dashPath}`;
        
        document.querySelectorAll('.nav-actions, .nav-auth').forEach(navEl => {
          navEl.innerHTML = `
            <a href="${targetUrl}" class="btn-user-workspace-pill" title="Go to ${realUser.role || 'User'} Dashboard" style="display:inline-flex; align-items:center; gap:8px; padding:6px 14px; background:#eff6ff; border:1px solid #bfdbfe; border-radius:20px; color:#0369a1; font-weight:700; font-size:13px; text-decoration:none; transition:all 0.2s ease;">
              <span style="display:inline-flex; align-items:center; justify-content:center; width:22px; height:22px; border-radius:50%; background:#0284c7; color:#fff; font-size:11px; font-weight:800;">${realUser.name.charAt(0).toUpperCase()}</span>
              <span>${realUser.name}</span>
              <span style="font-size:10px; background:#e0f2fe; color:#0284c7; padding:1px 6px; border-radius:4px; text-transform:uppercase;">${realUser.role || 'User'}</span>
            </a>
          `;
        });
      }
    }
  }

  window.HP_AUTH_LOGOUT = function() {
    try {
      if (window.HP_API && typeof window.HP_API.logout === 'function') {
        window.HP_API.logout();
      }
    } catch (e) {}
    localStorage.removeItem('hp_current_user');
    localStorage.removeItem('hp_auth_token');
    sessionStorage.removeItem('hp_just_registered');
    const isPages = location.pathname.includes('/pages/');
    location.href = isPages ? 'login.html' : 'pages/login.html';
  };

  function wireCommonActions() {
    document.addEventListener('click', event => {
      const button = event.target.closest('button');
      if (!button || button.id || button.getAttribute('onclick') || button.dataset.route) return;
      const text = button.textContent.trim().toLowerCase();
      if (button.matches('.btn-sm-view')) {
        event.preventDefault();
        go('property-details.html');
      } else if (button.matches('.btn-prop-action')) {
        event.preventDefault();
        go(text === 'view' ? 'property-details.html' : 'manage-properties.html');
      } else if (button.matches('.btn-action') && text === 'view') {
        event.preventDefault();
        go('admin-customers.html');
      }
    });
  }
  normalizeWorkspaceLinks();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', normalizeWorkspaceLinks);
  }
  wireCommonActions();
  document.addEventListener('click', e => {
    if (e.target.closest('input, select, textarea, option, label')) return;
    const el=e.target.closest('[data-route]:not(form),a');
    if(!el) return;
    const href=el.getAttribute('href');
    const route=el.getAttribute('data-route');
    if(route){ e.preventDefault(); go(route); return; }
    if(href==='#' && el.dataset.demoLink){ e.preventDefault(); }
  });
  document.addEventListener('submit', e => {
    if (e.defaultPrevented) return;
    const form=e.target;
    if(form.dataset.route){ e.preventDefault(); go(form.dataset.route); }
  });
  // Convert accidental same-page placeholders to harmless demo feedback.
  document.querySelectorAll('[data-demo-link]').forEach(el => {
    el.addEventListener('click', e => { e.preventDefault(); });
  });
  // Add a lightweight keyboard-accessible skip link only; no visual redesign.
  if(!document.querySelector('.hp-skip-link')){
    const s=document.createElement('a'); s.className='hp-skip-link'; s.href='#main'; s.textContent='Skip to content';
    s.style.cssText='position:fixed;left:-9999px;top:8px;z-index:99999;padding:8px 12px;background:#fff;color:#0b1324;border-radius:6px;';
    s.addEventListener('focus',()=>s.style.left='8px'); s.addEventListener('blur',()=>s.style.left='-9999px'); document.body.prepend(s);
  }
})();
