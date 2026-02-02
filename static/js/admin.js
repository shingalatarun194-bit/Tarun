/**
 * Farm Intel - Admin dashboard CRUD and logs
 */
(function () {
  const api = window.FarmIntel.api;

  FarmIntel.requireAuth(function (user) {
    if (user.role !== 'admin') {
      window.location.href = '/';
      return;
    }
    document.getElementById('admin-welcome').textContent = 'Welcome, ' + (user.name || user.email) + ' (Admin).';
  });

  function escapeHtml(s) {
    if (s == null) return '';
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  // ---- Crops ----
  function loadCrops() {
    api.get('/api/crops').then(api.json).then(function (list) {
      const tbody = document.getElementById('table-crops');
      tbody.innerHTML = list.map(function (c) {
        return '<tr><td>' + c.id + '</td><td>' + escapeHtml(c.name) + '</td><td>' + escapeHtml(c.season) + '</td><td><button class="btn btn-sm btn-outline-farm me-1" data-id="' + c.id + '">Edit</button><button class="btn btn-sm btn-danger btn-del-crop" data-id="' + c.id + '">Delete</button></td></tr>';
      }).join('');
      tbody.querySelectorAll('.btn-outline-farm').forEach(function (btn) {
        btn.addEventListener('click', function () { editCrop(parseInt(btn.dataset.id, 10)); });
      });
      tbody.querySelectorAll('.btn-del-crop').forEach(function (btn) {
        btn.addEventListener('click', function () { if (confirm('Delete?')) deleteCrop(parseInt(btn.dataset.id, 10)); });
      });
    }).catch(function () { document.getElementById('table-crops').innerHTML = '<tr><td colspan="4">Error loading</td></tr>'; });
  }
  function editCrop(id) {
    api.get('/api/crops/' + id).then(api.json).then(function (c) {
      document.getElementById('crop-id').value = c.id;
      document.getElementById('crop-name').value = c.name || '';
      document.getElementById('crop-desc').value = c.description || '';
      document.getElementById('crop-season').value = c.season || '';
      document.getElementById('crop-days').value = c.growing_period_days || '';
      document.getElementById('crop-water').value = c.water_requirements || '';
      document.getElementById('crop-fertilizer-ids').value = (c.fertilizers || []).map(function (f) { return f.id; }).join(',');
    });
  }
  function deleteCrop(id) {
    api.delete('/api/crops/' + id).then(function (r) { if (r.ok) loadCrops(); }).catch(function () { alert('Delete failed'); });
  }
  document.getElementById('form-crop').addEventListener('submit', function (e) {
    e.preventDefault();
    const id = document.getElementById('crop-id').value;
    const payload = {
      name: document.getElementById('crop-name').value,
      description: document.getElementById('crop-desc').value,
      season: document.getElementById('crop-season').value,
      growing_period_days: document.getElementById('crop-days').value || null,
      water_requirements: document.getElementById('crop-water').value || null,
      fertilizer_ids: (document.getElementById('crop-fertilizer-ids').value || '').split(',').map(function (x) { return parseInt(x.trim(), 10); }).filter(Boolean)
    };
    const req = id ? api.put('/api/crops/' + id, payload) : api.post('/api/crops', payload);
    req.then(function (r) { if (r.ok) { document.getElementById('form-crop').reset(); document.getElementById('crop-id').value = ''; loadCrops(); } }).catch(function (err) { alert(err.message || 'Save failed'); });
  });
  document.getElementById('crop-clear').addEventListener('click', function () { document.getElementById('form-crop').reset(); document.getElementById('crop-id').value = ''; });

  // ---- Fertilizers ----
  function loadFertilizers() {
    api.get('/api/fertilizers').then(api.json).then(function (list) {
      const tbody = document.getElementById('table-fertilizers');
      tbody.innerHTML = list.map(function (f) {
        return '<tr><td>' + f.id + '</td><td>' + escapeHtml(f.name) + '</td><td>' + escapeHtml(f.type) + '</td><td>' + escapeHtml(f.npk_ratio) + '</td><td><button class="btn btn-sm btn-outline-farm me-1" data-id="' + f.id + '">Edit</button><button class="btn btn-sm btn-danger btn-del-f" data-id="' + f.id + '">Delete</button></td></tr>';
      }).join('');
      tbody.querySelectorAll('.btn-outline-farm').forEach(function (btn) { btn.addEventListener('click', function () { editFertilizer(parseInt(btn.dataset.id, 10)); }); });
      tbody.querySelectorAll('.btn-del-f').forEach(function (btn) { btn.addEventListener('click', function () { if (confirm('Delete?')) deleteFertilizer(parseInt(btn.dataset.id, 10)); }); });
    }).catch(function () { document.getElementById('table-fertilizers').innerHTML = '<tr><td colspan="5">Error</td></tr>'; });
  }
  function editFertilizer(id) {
    api.get('/api/fertilizers/' + id).then(api.json).then(function (f) {
      document.getElementById('fertilizer-id').value = f.id;
      document.getElementById('fertilizer-name').value = f.name || '';
      document.getElementById('fertilizer-type').value = f.type || '';
      document.getElementById('fertilizer-npk').value = f.npk_ratio || '';
      document.getElementById('fertilizer-usage').value = f.usage_instructions || '';
    });
  }
  function deleteFertilizer(id) {
    api.delete('/api/fertilizers/' + id).then(function (r) { if (r.ok) loadFertilizers(); }).catch(function () { alert('Delete failed'); });
  }
  document.getElementById('form-fertilizer').addEventListener('submit', function (e) {
    e.preventDefault();
    const id = document.getElementById('fertilizer-id').value;
    const payload = { name: document.getElementById('fertilizer-name').value, type: document.getElementById('fertilizer-type').value, npk_ratio: document.getElementById('fertilizer-npk').value, usage_instructions: document.getElementById('fertilizer-usage').value };
    const req = id ? api.put('/api/fertilizers/' + id, payload) : api.post('/api/fertilizers', payload);
    req.then(function (r) { if (r.ok) { document.getElementById('form-fertilizer').reset(); document.getElementById('fertilizer-id').value = ''; loadFertilizers(); } }).catch(function (err) { alert(err.message || 'Save failed'); });
  });
  document.getElementById('fertilizer-clear').addEventListener('click', function () { document.getElementById('form-fertilizer').reset(); document.getElementById('fertilizer-id').value = ''; });

  // ---- Schemes ----
  function loadSchemes() {
    api.get('/api/schemes').then(api.json).then(function (list) {
      const tbody = document.getElementById('table-schemes');
      tbody.innerHTML = list.map(function (s) {
        return '<tr><td>' + s.id + '</td><td>' + escapeHtml(s.name) + '</td><td>' + (s.deadline || '') + '</td><td><button class="btn btn-sm btn-outline-farm me-1" data-id="' + s.id + '">Edit</button><button class="btn btn-sm btn-danger btn-del-s" data-id="' + s.id + '">Delete</button></td></tr>';
      }).join('');
      tbody.querySelectorAll('.btn-outline-farm').forEach(function (btn) { btn.addEventListener('click', function () { editScheme(parseInt(btn.dataset.id, 10)); }); });
      tbody.querySelectorAll('.btn-del-s').forEach(function (btn) { btn.addEventListener('click', function () { if (confirm('Delete?')) deleteScheme(parseInt(btn.dataset.id, 10)); }); });
    }).catch(function () { document.getElementById('table-schemes').innerHTML = '<tr><td colspan="4">Error</td></tr>'; });
  }
  function editScheme(id) {
    api.get('/api/schemes/' + id).then(api.json).then(function (s) {
      document.getElementById('scheme-id').value = s.id;
      document.getElementById('scheme-name').value = s.name || '';
      document.getElementById('scheme-desc').value = s.description || '';
      document.getElementById('scheme-eligibility').value = s.eligibility || '';
      document.getElementById('scheme-benefits').value = s.benefits || '';
      document.getElementById('scheme-deadline').value = (s.deadline || '').toString().slice(0, 10);
      document.getElementById('scheme-link').value = s.link || '';
    });
  }
  function deleteScheme(id) {
    api.delete('/api/schemes/' + id).then(function (r) { if (r.ok) loadSchemes(); }).catch(function () { alert('Delete failed'); });
  }
  document.getElementById('form-scheme').addEventListener('submit', function (e) {
    e.preventDefault();
    const id = document.getElementById('scheme-id').value;
    const payload = { name: document.getElementById('scheme-name').value, description: document.getElementById('scheme-desc').value, eligibility: document.getElementById('scheme-eligibility').value, benefits: document.getElementById('scheme-benefits').value, deadline: document.getElementById('scheme-deadline').value || null, link: document.getElementById('scheme-link').value || null };
    const req = id ? api.put('/api/schemes/' + id, payload) : api.post('/api/schemes', payload);
    req.then(function (r) { if (r.ok) { document.getElementById('form-scheme').reset(); document.getElementById('scheme-id').value = ''; loadSchemes(); } }).catch(function (err) { alert(err.message || 'Save failed'); });
  });
  document.getElementById('scheme-clear').addEventListener('click', function () { document.getElementById('form-scheme').reset(); document.getElementById('scheme-id').value = ''; });

  // ---- Market prices ----
  function loadPrices() {
    api.get('/api/market-prices').then(api.json).then(function (list) {
      const tbody = document.getElementById('table-prices');
      tbody.innerHTML = list.map(function (p) {
        return '<tr><td>' + p.id + '</td><td>' + escapeHtml(p.crop_name || p.crop_id) + '</td><td>' + escapeHtml(p.market_name) + '</td><td>' + p.price_per_kg + '</td><td>' + (p.record_date || '') + '</td><td><button class="btn btn-sm btn-outline-farm me-1" data-id="' + p.id + '">Edit</button><button class="btn btn-sm btn-danger btn-del-p" data-id="' + p.id + '">Delete</button></td></tr>';
      }).join('');
      tbody.querySelectorAll('.btn-outline-farm').forEach(function (btn) { btn.addEventListener('click', function () { editPrice(parseInt(btn.dataset.id, 10)); }); });
      tbody.querySelectorAll('.btn-del-p').forEach(function (btn) { btn.addEventListener('click', function () { if (confirm('Delete?')) deletePrice(parseInt(btn.dataset.id, 10)); }); });
    }).catch(function () { document.getElementById('table-prices').innerHTML = '<tr><td colspan="6">Error</td></tr>'; });
  }
  function editPrice(id) {
    api.get('/api/market-prices/' + id).then(api.json).then(function (p) {
      document.getElementById('price-id').value = p.id;
      document.getElementById('price-crop-id').value = p.crop_id || '';
      document.getElementById('price-market').value = p.market_name || '';
      document.getElementById('price-value').value = p.price_per_kg || '';
      document.getElementById('price-date').value = (p.record_date || '').toString().slice(0, 10);
      document.getElementById('price-source').value = p.source || '';
    });
  }
  function deletePrice(id) {
    api.delete('/api/market-prices/' + id).then(function (r) { if (r.ok) loadPrices(); }).catch(function () { alert('Delete failed'); });
  }
  document.getElementById('form-price').addEventListener('submit', function (e) {
    e.preventDefault();
    const id = document.getElementById('price-id').value;
    const payload = { crop_id: parseInt(document.getElementById('price-crop-id').value, 10), market_name: document.getElementById('price-market').value || 'Local', price_per_kg: parseFloat(document.getElementById('price-value').value), record_date: document.getElementById('price-date').value || undefined, source: document.getElementById('price-source').value || null };
    if (id) {
      api.put('/api/market-prices/' + id, { market_name: payload.market_name, price_per_kg: payload.price_per_kg, record_date: payload.record_date, source: payload.source }).then(function (r) { if (r.ok) { document.getElementById('form-price').reset(); document.getElementById('price-id').value = ''; loadPrices(); } }).catch(function (err) { alert(err.message || 'Save failed'); });
    } else {
      api.post('/api/market-prices', payload).then(function (r) { if (r.ok) { document.getElementById('form-price').reset(); document.getElementById('price-id').value = ''; loadPrices(); } }).catch(function (err) { alert(err.message || 'Save failed'); });
    }
  });
  document.getElementById('price-clear').addEventListener('click', function () { document.getElementById('form-price').reset(); document.getElementById('price-id').value = ''; });

  // ---- Agro services ----
  function loadAgro() {
    api.get('/api/agro-services').then(api.json).then(function (list) {
      const tbody = document.getElementById('table-agro');
      tbody.innerHTML = list.map(function (a) {
        return '<tr><td>' + a.id + '</td><td>' + escapeHtml(a.name) + '</td><td>' + escapeHtml(a.type) + '</td><td>' + escapeHtml(a.district) + '</td><td>' + escapeHtml(a.phone) + '</td><td><button class="btn btn-sm btn-outline-farm me-1" data-id="' + a.id + '">Edit</button><button class="btn btn-sm btn-danger btn-del-a" data-id="' + a.id + '">Delete</button></td></tr>';
      }).join('');
      tbody.querySelectorAll('.btn-outline-farm').forEach(function (btn) { btn.addEventListener('click', function () { editAgro(parseInt(btn.dataset.id, 10)); }); });
      tbody.querySelectorAll('.btn-del-a').forEach(function (btn) { btn.addEventListener('click', function () { if (confirm('Delete?')) deleteAgro(parseInt(btn.dataset.id, 10)); }); });
    }).catch(function () { document.getElementById('table-agro').innerHTML = '<tr><td colspan="6">Error</td></tr>'; });
  }
  function editAgro(id) {
    api.get('/api/agro-services/' + id).then(api.json).then(function (a) {
      document.getElementById('agro-id').value = a.id;
      document.getElementById('agro-name').value = a.name || '';
      document.getElementById('agro-type').value = a.type || '';
      document.getElementById('agro-contact').value = a.contact_person || '';
      document.getElementById('agro-phone').value = a.phone || '';
      document.getElementById('agro-address').value = a.address || '';
      document.getElementById('agro-district').value = a.district || '';
    });
  }
  function deleteAgro(id) {
    api.delete('/api/agro-services/' + id).then(function (r) { if (r.ok) loadAgro(); }).catch(function () { alert('Delete failed'); });
  }
  document.getElementById('form-agro').addEventListener('submit', function (e) {
    e.preventDefault();
    const id = document.getElementById('agro-id').value;
    const payload = { name: document.getElementById('agro-name').value, type: document.getElementById('agro-type').value, contact_person: document.getElementById('agro-contact').value, phone: document.getElementById('agro-phone').value, address: document.getElementById('agro-address').value, district: document.getElementById('agro-district').value };
    const req = id ? api.put('/api/agro-services/' + id, payload) : api.post('/api/agro-services', payload);
    req.then(function (r) { if (r.ok) { document.getElementById('form-agro').reset(); document.getElementById('agro-id').value = ''; loadAgro(); } }).catch(function (err) { alert(err.message || 'Save failed'); });
  });
  document.getElementById('agro-clear').addEventListener('click', function () { document.getElementById('form-agro').reset(); document.getElementById('agro-id').value = ''; });

  // ---- Admin logs ----
  function loadLogs() {
    api.get('/api/admin/logs').then(api.json).then(function (list) {
      const tbody = document.getElementById('table-logs');
      tbody.innerHTML = list.map(function (l) {
        return '<tr><td>' + (l.created_at || '') + '</td><td>' + escapeHtml(l.admin_name) + '</td><td>' + escapeHtml(l.action) + '</td><td>' + escapeHtml(l.entity_type) + ' #' + (l.entity_id || '') + '</td><td>' + escapeHtml(l.details) + '</td></tr>';
      }).join('');
    }).catch(function () { document.getElementById('table-logs').innerHTML = '<tr><td colspan="5">Error or no logs</td></tr>'; });
  }

  // Load all on tab show
  document.querySelectorAll('#adminTabs a[data-bs-toggle="tab"]').forEach(function (tab) {
    tab.addEventListener('shown.bs.tab', function (ev) {
      if (ev.target.getAttribute('href') === '#crud-crops') loadCrops();
      if (ev.target.getAttribute('href') === '#crud-fertilizers') loadFertilizers();
      if (ev.target.getAttribute('href') === '#crud-schemes') loadSchemes();
      if (ev.target.getAttribute('href') === '#crud-prices') loadPrices();
      if (ev.target.getAttribute('href') === '#crud-agro') loadAgro();
      if (ev.target.getAttribute('href') === '#admin-logs') loadLogs();
    });
  });
  loadCrops();
})();
