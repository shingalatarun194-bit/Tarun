/**
 * Farm Intel - Shared navbar and footer
 */
(function () {
  const API_BASE = '';

  const navHTML = `
    <nav class="navbar navbar-expand-lg navbar-dark navbar-farm">
      <div class="container">
        <a class="navbar-brand" href="/">🌾 Farm Intel</a>
        <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav" aria-controls="navbarNav" aria-expanded="false" aria-label="Toggle navigation">
          <span class="navbar-toggler-icon"></span>
        </button>
        <div class="collapse navbar-collapse" id="navbarNav">
          <ul class="navbar-nav me-auto">
            <li class="nav-item"><a class="nav-link" href="/">Home</a></li>
            <li class="nav-item"><a class="nav-link" href="/about">About</a></li>
            <li class="nav-item"><a class="nav-link" href="/contact">Contact</a></li>
            <li class="nav-item"><a class="nav-link" href="/search">Search</a></li>
          </ul>
          <ul class="navbar-nav" id="nav-auth">
            <li class="nav-item"><a class="nav-link" href="/login">Login</a></li>
            <li class="nav-item"><a class="nav-link" href="/register">Register</a></li>
          </ul>
          <ul class="navbar-nav d-none" id="nav-user">
            <li class="nav-item"><a class="nav-link" href="/dashboard">Dashboard</a></li>
            <li class="nav-item"><a class="nav-link" href="#" id="logout-btn">Logout</a></li>
          </ul>
        </div>
      </div>
    </nav>
  `;

  const footerHTML = `
    <footer class="footer-farm">
      <div class="container text-center">
        <p class="mb-0">&copy; Farm Intel. Built for farmers.</p>
        <small><a href="/about">About</a> &middot; <a href="/contact">Contact</a></small>
      </div>
    </footer>
  `;

  function renderNav() {
    const el = document.getElementById('nav-placeholder');
    if (el) el.outerHTML = navHTML;
  }

  function renderFooter() {
    const el = document.getElementById('footer-placeholder');
    if (el) el.outerHTML = footerHTML;
  }

  function checkAuth() {
    fetch(API_BASE + '/api/me', { credentials: 'include' })
      .then(r => {
        if (r.ok) {
          document.getElementById('nav-auth').classList.add('d-none');
          document.getElementById('nav-user').classList.remove('d-none');
          const dashLink = document.querySelector('#nav-user a[href="/dashboard"]');
          if (dashLink) dashLink.textContent = 'Dashboard';
        }
      })
      .catch(() => {});
  }

  function bindLogout() {
    document.getElementById('logout-btn')?.addEventListener('click', function (e) {
      e.preventDefault();
      fetch(API_BASE + '/api/logout', { method: 'POST', credentials: 'include' })
        .then(() => { window.location.href = '/'; });
    });
  }

  function init() {
    renderNav();
    renderFooter();
    setTimeout(function () {
      checkAuth();
      bindLogout();
    }, 50);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  window.FarmIntel = window.FarmIntel || {};
  window.FarmIntel.API_BASE = API_BASE;
})();
