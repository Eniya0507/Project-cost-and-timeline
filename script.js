// ── Auth ──
function checkAuth() {
  if (!sessionStorage.getItem('ppcat_user')) {
    window.location.href = 'login.html';
    return;
  }
  const u = JSON.parse(sessionStorage.getItem('ppcat_user'));
  const topbar  = document.getElementById('topbarName');
  const sidebar = document.getElementById('sidebarName');
  if (topbar)  topbar.textContent  = u.name;
  if (sidebar) sidebar.textContent = u.name;
}

function handleLogin() {
  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value;
  const errU = document.getElementById('err-username');
  const errP = document.getElementById('err-password');
  const errL = document.getElementById('err-login');

  errU.textContent = ''; errP.textContent = ''; errL.textContent = '';
  document.getElementById('username').classList.remove('invalid');
  document.getElementById('password').classList.remove('invalid');

  let valid = true;
  if (!username) { errU.textContent = 'Username is required.'; document.getElementById('username').classList.add('invalid'); valid = false; }
  if (!password) { errP.textContent = 'Password is required.'; document.getElementById('password').classList.add('invalid'); valid = false; }
  if (!valid) return;

  const match = getUsers().find(u => u.username === username && u.password === password);
  if (!match) { errL.textContent = 'Invalid username or password.'; return; }

  sessionStorage.setItem('ppcat_user', JSON.stringify({ username: match.username, name: match.name }));
  window.location.href = 'index.html';
}

function logout() {
  sessionStorage.removeItem('ppcat_user');
  localStorage.removeItem('ppcat');
  window.location.href = 'login.html';
}

function togglePassword() {
  const pwd = document.getElementById('password');
  const icon = document.getElementById('togglePwd');
  if (pwd.type === 'password') { pwd.type = 'text'; icon.classList.replace('fa-eye', 'fa-eye-slash'); }
  else { pwd.type = 'password'; icon.classList.replace('fa-eye-slash', 'fa-eye'); }
}

function toggleRegPassword() {
  const pwd = document.getElementById('reg-password');
  const icon = document.getElementById('toggleRegPwd');
  if (pwd.type === 'password') { pwd.type = 'text'; icon.classList.replace('fa-eye', 'fa-eye-slash'); }
  else { pwd.type = 'password'; icon.classList.replace('fa-eye-slash', 'fa-eye'); }
}

function handleRegister() {
  const name     = document.getElementById('reg-name').value.trim();
  const username = document.getElementById('reg-username').value.trim();
  const email    = document.getElementById('reg-email').value.trim();
  const password = document.getElementById('reg-password').value;
  const confirm  = document.getElementById('reg-confirm').value;

  ['reg-name','reg-username','reg-email','reg-password','reg-confirm'].forEach(id => {
    document.getElementById(id).classList.remove('invalid');
    document.getElementById('err-' + id).textContent = '';
  });
  document.getElementById('err-register').textContent = '';
  document.getElementById('msg-register').textContent = '';

  let valid = true;
  if (!name)     { document.getElementById('err-reg-name').textContent = 'Full name is required.';         document.getElementById('reg-name').classList.add('invalid');     valid = false; }
  if (!username) { document.getElementById('err-reg-username').textContent = 'Username is required.';     document.getElementById('reg-username').classList.add('invalid'); valid = false; }
  if (!email || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
                   document.getElementById('err-reg-email').textContent = 'Enter a valid email address.'; document.getElementById('reg-email').classList.add('invalid');    valid = false; }
  if (password.length < 6) { document.getElementById('err-reg-password').textContent = 'Password must be at least 6 characters.'; document.getElementById('reg-password').classList.add('invalid'); valid = false; }
  if (password !== confirm) { document.getElementById('err-reg-confirm').textContent = 'Passwords do not match.'; document.getElementById('reg-confirm').classList.add('invalid'); valid = false; }
  if (!valid) return;

  const users = getUsers();
  if (users.find(u => u.username === username)) {
    document.getElementById('err-register').textContent = 'Username already exists. Choose another.';
    document.getElementById('reg-username').classList.add('invalid');
    return;
  }

  users.push({ username, password, name, email });
  saveUsers(users);

  document.getElementById('msg-register').textContent = '✓ Account created! Redirecting to login...';
  setTimeout(() => window.location.href = 'login.html', 1500);
}

// ── Validation helpers ──
function setError(id, msg) {
  const el = document.getElementById(id);
  const err = document.getElementById('err-' + id);
  if (el) el.classList.toggle('invalid', !!msg);
  if (err) err.textContent = msg || '';
}

function clearErrors() {
  ['projectType','teamSize','complexity','features','experience','projectSize',
   'area','materialCost','components','researchTitle'].forEach(id => setError(id, ''));
  const e2 = document.getElementById('err-researchTitle2');
  if (e2) e2.textContent = '';
}

// ── Show/hide fields based on project type ──
function switchProjectType() {
  const type = document.getElementById('projectType').value;
  document.querySelectorAll('.type-fields').forEach(el => el.style.display = 'none');
  if (type) {
    const section = document.getElementById('fields-' + type);
    if (section) section.style.display = 'block';
    if (type === 'hardware') {
      const container = document.getElementById('componentsContainer');
      if (container && container.children.length === 0) addComponent();
    }
    // Reset research prediction state when switching types
    if (type !== 'research') window._researchPrediction = null;
  }
}

// ── Research: auto-predict resources, duration, cost from title + inputs ──
function recommendResearch() {
  const title      = document.getElementById('researchTitle').value.trim();
  const complexity = document.getElementById('complexity').value || 'Medium';
  const teamSize   = document.getElementById('teamSize').value || 1;

  if (!title) { setError('researchTitle', 'Enter a project title first.'); return; }
  if (!complexity) { alert('Please select a complexity level first.'); return; }
  setError('researchTitle', '');

  fetch('http://localhost:5000/api/recommend-research', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, complexity, teamSize: parseInt(teamSize) })
  })
  .then(res => res.json())
  .then(data => {
    if (!data.success) throw new Error(data.message);

    // Show confidence badge
    const badge = document.getElementById('researchRecommendBadge');
    const tag   = document.getElementById('researchConfidenceTag');
    const kws   = document.getElementById('researchMatchedKws');
    badge.style.display = 'block';
    tag.textContent = data.confidence + ' Confidence';
    tag.className   = 'confidence-tag conf-' + data.confidence.toLowerCase();
    kws.textContent = data.matchedKeywords.length
      ? 'Matched: ' + data.matchedKeywords.join(', ')
      : 'No keywords matched — showing generic resources';

    // Show predicted output panel
    const panel = document.getElementById('researchPredictedPanel');
    panel.style.display = 'block';
    document.getElementById('researchOutDuration').textContent = data.duration + ' days';
    document.getElementById('researchOutCost').textContent     = '₹' + data.cost.toLocaleString('en-IN');

    // Render resource tags
    const list = document.getElementById('researchResourcesList');
    list.innerHTML = data.resources
      .map(r => `<li style="display:flex;align-items:center;gap:6px;background:#f0f7f0;border:1px solid #c8e6c9;border-radius:8px;padding:5px 12px;font-size:0.82rem;color:#1b5e20;">
        <i class="fa-solid fa-circle-check" style="color:#2e7d32;"></i> ${r.name}
        ${r.cost > 0 ? '<span style="color:#888;font-size:0.75rem;">₹' + r.cost.toLocaleString('en-IN') + '</span>' : ''}
      </li>`).join('');

    // Store prediction data for form submission
    window._researchPrediction = data;
  })
  .catch(err => alert('Research prediction failed: ' + err.message));
}

// ── Hardware: recommend components from project title ──
function recommendComponents() {
  const title = document.getElementById('projectTitle').value.trim();
  if (!title) { setError('projectTitle', 'Enter a project title first.'); return; }
  setError('projectTitle', '');

  fetch('http://localhost:5000/api/recommend', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title })
  })
  .then(res => res.json())
  .then(data => {
    if (!data.success) throw new Error(data.message);

    // Show confidence badge
    const badge = document.getElementById('recommendBadge');
    const tag   = document.getElementById('confidenceTag');
    const kws   = document.getElementById('matchedKws');
    badge.style.display = 'block';
    tag.textContent     = data.confidence + ' Confidence';
    tag.className       = 'confidence-tag conf-' + data.confidence.toLowerCase();
    kws.textContent     = data.matchedKeywords.length
      ? 'Matched: ' + data.matchedKeywords.join(', ')
      : 'No keywords matched — showing generic starter kit';

    // Fill component rows
    const container = document.getElementById('componentsContainer');
    container.innerHTML = '';
    data.components.forEach(c => addComponent(c.name, c.unitCost, c.quantity));
    updateMaterialTotal();
  })
  .catch(err => alert('Recommendation failed: ' + err.message));
}

// ── Hardware: add a component row (optionally pre-filled) ──
function addComponent(name = '', cost = '', qty = 1) {
  const container = document.getElementById('componentsContainer');
  const row = document.createElement('div');
  row.className = 'component-row';
  row.innerHTML = `
    <input type="text"   class="comp-name" placeholder="Component name" value="${name}">
    <input type="number" class="comp-cost" placeholder="Unit cost (₹)" min="0" value="${cost}" oninput="updateMaterialTotal()">
    <input type="number" class="comp-qty"  placeholder="Qty" min="1" style="width:80px;" value="${qty}" oninput="updateMaterialTotal()">
    <button type="button" class="btn-remove" onclick="this.parentElement.remove(); updateMaterialTotal();">
      <i class="fa-solid fa-trash"></i>
    </button>`;
  container.appendChild(row);
}

// ── Hardware: recalculate and display total material cost ──
function updateMaterialTotal() {
  let total = 0;
  document.querySelectorAll('.component-row').forEach(row => {
    const cost = parseFloat(row.querySelector('.comp-cost').value) || 0;
    const qty  = parseInt(row.querySelector('.comp-qty').value)   || 0;
    total += cost * qty;
  });
  const box = document.getElementById('materialTotal');
  const val = document.getElementById('materialTotalVal');
  if (box && val) {
    box.style.display = total > 0 ? 'block' : 'none';
    val.textContent   = '₹' + total.toLocaleString('en-IN');
  }
}

// ── Page 1: validate & go to roles ──
function validateForm() {
  clearErrors();
  const type       = document.getElementById('projectType').value;
  const teamSize   = document.getElementById('teamSize').value;
  const complexity = document.getElementById('complexity').value;
  let valid = true;

  if (!type)                      { setError('projectType', 'Select a project type.'); valid = false; }
  if (!teamSize || teamSize < 1)  { setError('teamSize', 'Enter a valid team size.'); valid = false; }
  if (!complexity)                { setError('complexity', 'Select complexity.'); valid = false; }

  // Type-specific validation
  if (type === 'software') {
    const features   = document.getElementById('features').value;
    const experience = document.getElementById('experience').value;
    const projSize   = document.getElementById('projectSize').value;
    if (!features || features < 1)          { setError('features', 'Enter number of features.'); valid = false; }
    if (experience === '' || experience < 0) { setError('experience', 'Enter valid experience.'); valid = false; }
    if (!projSize)                           { setError('projectSize', 'Select a project size.'); valid = false; }
  }
  if (type === 'hardware') {
    const rows = document.querySelectorAll('.component-row');
    if (rows.length === 0) { setError('components', 'Add at least one component.'); valid = false; }
    else {
      rows.forEach(row => {
        if (!row.querySelector('.comp-name').value.trim() ||
            !row.querySelector('.comp-cost').value ||
            !row.querySelector('.comp-qty').value) {
          setError('components', 'Fill in all component fields.'); valid = false;
        }
      });
    }
  }
  if (type === 'construction') {
    const area = document.getElementById('area').value;
    const mat  = document.getElementById('materialCost').value;
    if (!area || area < 1)  { setError('area', 'Enter a valid area.'); valid = false; }
    if (!mat  || mat  < 1)  { setError('materialCost', 'Enter material cost.'); valid = false; }
  }
  if (type === 'research') {
    const title = document.getElementById('researchTitle').value.trim();
    if (!title) { setError('researchTitle', 'Enter a project title.'); valid = false; }
    if (!window._researchPrediction) {
      const e2 = document.getElementById('err-researchTitle2');
      if (e2) e2.textContent = 'Click Auto-Recommend to generate prediction first.';
      valid = false;
    }
  }

  if (!valid) return;

  // Build payload based on type
  const payload = { projectType: type, teamSize, complexity };

  if (type === 'software') {
    payload.features    = document.getElementById('features').value;
    payload.experience  = document.getElementById('experience').value;
    payload.projectSize = document.getElementById('projectSize').value;
  }
  if (type === 'hardware') {
    payload.components = Array.from(document.querySelectorAll('.component-row')).map(row => ({
      name:     row.querySelector('.comp-name').value.trim(),
      cost:     row.querySelector('.comp-cost').value,
      quantity: row.querySelector('.comp-qty').value
    }));
  }
  if (type === 'construction') {
    payload.area         = document.getElementById('area').value;
    payload.materialCost = document.getElementById('materialCost').value;
  }
  if (type === 'research') {
    payload.title    = document.getElementById('researchTitle').value.trim();
    // Pass auto-predicted values so backend can use them directly
    if (window._researchPrediction) {
      payload.duration  = window._researchPrediction.duration;
      payload.toolCost  = window._researchPrediction.totalResourceCost;
      payload.researchResources = window._researchPrediction.resources.map(r => r.name);
    }
  }

  localStorage.setItem('ppcat', JSON.stringify(payload));
  window.location.href = 'roles.html';
}

// ── Page 2: init roles page — pre-select type from localStorage ──
function initRolesPage() {
  const data = JSON.parse(localStorage.getItem('ppcat') || '{}');
  const sel  = document.getElementById('projectType');
  if (sel && data.projectType) {
    sel.value = data.projectType.toLowerCase();
  }
  showRoles();
}

// ── Page 2: generate role fields from team size + project type ──
function showRoles() {
  const data = JSON.parse(localStorage.getItem('ppcat') || '{}');
  const teamSize = parseInt(data.teamSize) || 0;
  const container = document.getElementById('rolesContainer');
  if (!container) return;
  container.innerHTML = '';

  const type = document.getElementById('projectType') ? document.getElementById('projectType').value : '';

  const subtitle = document.getElementById('rolesSubtitle');
  if (subtitle) subtitle.textContent = `Assign names to ${teamSize} predefined role${teamSize !== 1 ? 's' : ''}`;

  if (!teamSize) {
    container.innerHTML = '<p style="color:#e53935;font-size:0.85rem;">No team size found. Please go back and fill in project details.</p>';
    return;
  }

  if (!type) {
    container.innerHTML = '<p style="color:#888;font-size:0.85rem;"><i class="fa-solid fa-circle-info"></i> Select a project type to generate roles.</p>';
    return;
  }

  const roleMap = {
    software:     ['Project Manager','Frontend Developer','Backend Developer','UI/UX Designer','Tester','DevOps Engineer','Database Admin','Business Analyst','Scrum Master','Security Engineer'],
    hardware:     ['Project Manager','Hardware Engineer','PCB Designer','Firmware Developer','QA Tester','Procurement Lead','Systems Integrator','Technical Writer','Safety Officer','Lab Technician'],
    construction: ['Project Manager','Civil Engineer','Site Supervisor','Architect','Safety Officer','Structural Engineer','Quantity Surveyor','Electrical Engineer','Plumbing Engineer','Quality Inspector'],
    research:     ['Principal Investigator','Research Assistant','Data Analyst','Documentation Lead','Reviewer','Lab Technician','Statistician','Field Researcher','Ethics Officer','Report Writer'],
    business:     ['Project Manager','Marketing Specialist','Financial Analyst','Content Creator','Sales Coordinator','HR Manager','Operations Lead','Brand Strategist','Customer Success','Legal Advisor']
  };

  const roles = roleMap[type] || [];
  const grid = document.createElement('div');
  grid.className = 'roles-grid';

  for (let i = 0; i < teamSize; i++) {
    const role = roles[i] || `Member ${i + 1}`;
    grid.innerHTML += `
      <div class="role-card">
        <label><i class="fa-solid fa-user-tie"></i> ${role}</label>
        <input type="text" placeholder="Enter name">
      </div>`;
  }

  container.appendChild(grid);
}

// ── Page 2: submit roles ──
function submitRoles() {
  const data = JSON.parse(localStorage.getItem('ppcat') || '{}');
  const projectType = document.getElementById('projectType') ? document.getElementById('projectType').value : data.projectType;

  if (!projectType) { alert('Please select a project type before submitting.'); return; }
  data.projectType = projectType;
  localStorage.setItem('ppcat', JSON.stringify(data));

  fetch('http://localhost:5000/api/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  })
  .then(res => res.json())
  .then(result => {
    if (!result.success) throw new Error(result.message);
    localStorage.setItem('ppcat_result', JSON.stringify(result));
    window.location.href = 'prediction.html';
  })
  .catch(err => alert('Prediction failed: ' + err.message + '\nMake sure the backend is running on port 5000.'));
}

// ── Dashboard ──
let _dashCostChart = null, _dashDurChart = null;

function loadDashboard() {
  if (!document.getElementById('dashContent')) return;

  fetch('http://localhost:5000/api/dashboard')
    .then(r => r.json())
    .then(data => {
      const empty   = document.getElementById('dashEmpty');
      const content = document.getElementById('dashContent');
      const list    = data.history || [];

      if (!list.length) {
        empty.style.display = 'block'; content.style.display = 'none'; return;
      }
      empty.style.display = 'none'; content.style.display = 'block';

      // Stat cards
      document.getElementById('dTotal').textContent    = data.total;
      document.getElementById('dAvgCost').textContent  = 'Rs.' + data.avg_cost.toLocaleString('en-IN');
      document.getElementById('dAvgDur').textContent   = data.avg_duration + ' days';
      document.getElementById('dHighRisk').textContent = data.high_risk;
      document.getElementById('dashCount').textContent = list.length + ' record' + (list.length !== 1 ? 's' : '');

      // Chart labels & data (reverse so oldest is left)
      const reversed  = [...list].reverse();
      const labels    = reversed.map((p, i) => p.title.length > 14 ? p.title.slice(0, 13) + '…' : p.title);
      const costVals  = reversed.map(p => parseFloat(String(p.cost).replace('Rs.','').replace(/,/g,'')) || 0);
      const durVals   = reversed.map(p => parseFloat(String(p.duration).replace('days','')) || 0);
      const riskColor = p => ({ High:'#ef5350', Medium:'#ffa726', Low:'#66bb6a' }[p.risk] || '#66bb6a');

      // Cost Bar Chart
      if (_dashCostChart) _dashCostChart.destroy();
      _dashCostChart = new Chart(document.getElementById('dashCostChart'), {
        type: 'bar',
        data: {
          labels,
          datasets: [{
            label: 'Cost (Rs.)',
            data: costVals,
            backgroundColor: reversed.map(riskColor),
            borderColor:     reversed.map(riskColor),
            borderWidth: 1,
            borderRadius: 6,
            borderSkipped: false,
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: ctx => ' Rs.' + ctx.parsed.y.toLocaleString('en-IN') } }
          },
          scales: {
            y: { beginAtZero: true, ticks: { font: { size: 11 } }, grid: { color: '#f0f2f8' } },
            x: { ticks: { font: { size: 11 }, maxRotation: 35 }, grid: { display: false } }
          }
        }
      });

      // Duration Line Chart
      if (_dashDurChart) _dashDurChart.destroy();
      _dashDurChart = new Chart(document.getElementById('dashDurChart'), {
        type: 'line',
        data: {
          labels,
          datasets: [{
            label: 'Duration (days)',
            data: durVals,
            borderColor: '#533483',
            backgroundColor: 'rgba(83,52,131,0.08)',
            borderWidth: 2.5,
            pointBackgroundColor: reversed.map(riskColor),
            pointRadius: 5,
            pointHoverRadius: 7,
            tension: 0.35,
            fill: true,
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: ctx => ' ' + ctx.parsed.y + ' days' } }
          },
          scales: {
            y: { beginAtZero: true, ticks: { font: { size: 11 } }, grid: { color: '#f0f2f8' } },
            x: { ticks: { font: { size: 11 }, maxRotation: 35 }, grid: { display: false } }
          }
        }
      });

      // History table
      const riskClass = { High: 'risk-tag-high', Medium: 'risk-tag-medium', Low: 'risk-tag-low' };
      document.getElementById('dashHistBody').innerHTML = list.map((p, i) => `
        <tr class="${i % 2 === 0 ? '' : 'hist-alt'}">
          <td style="color:#aaa;font-size:0.78rem;">${i + 1}</td>
          <td><span class="hist-title">${p.title}</span></td>
          <td><span class="hist-type-tag">${p.type}</span></td>
          <td class="hist-cost">${p.cost}</td>
          <td>${p.duration}</td>
          <td><span class="risk-tag ${riskClass[p.risk] || 'risk-tag-low'}">${p.risk}</span></td>
          <td class="hist-ts">${p.timestamp}</td>
        </tr>`).join('');
    })
    .catch(() => {});
}

// ── Project History ──
function loadHistory() {
  const wrap = document.getElementById('historyPanel');
  if (!wrap) return;

  fetch('http://localhost:5000/api/history')
    .then(r => r.json())
    .then(data => {
      const tbody = document.getElementById('historyBody');
      const empty = document.getElementById('historyEmpty');
      const count = document.getElementById('historyCount');
      const list  = data.history || [];

      count.textContent = list.length + ' record' + (list.length !== 1 ? 's' : '');

      // Stat cards (only present on history.html)
      const statTotal    = document.getElementById('statTotal');
      const statHighRisk = document.getElementById('statHighRisk');
      const statLowRisk  = document.getElementById('statLowRisk');
      if (statTotal)    statTotal.textContent    = list.length;
      if (statHighRisk) statHighRisk.textContent = list.filter(p => p.risk === 'High').length;
      if (statLowRisk)  statLowRisk.textContent  = list.filter(p => p.risk === 'Low').length;

      if (!list.length) {
        tbody.innerHTML = '';
        empty.style.display = 'block';
        return;
      }

      empty.style.display = 'none';
      const riskClass = { High: 'risk-tag-high', Medium: 'risk-tag-medium', Low: 'risk-tag-low' };
      // Detect if # column exists (history.html has it, prediction.html did not)
      const hasIndex = !!document.querySelector('.hist-table thead th:first-child')?.textContent.trim() === false
                       || document.querySelector('.hist-table thead')?.children[0]?.children.length > 6;
      tbody.innerHTML = list.map((p, i) => `
        <tr class="${i % 2 === 0 ? '' : 'hist-alt'}">
          <td style="color:#aaa;font-size:0.78rem;">${i + 1}</td>
          <td><span class="hist-title">${p.title}</span></td>
          <td><span class="hist-type-tag">${p.type}</span></td>
          <td class="hist-cost">${p.cost}</td>
          <td>${p.duration}</td>
          <td><span class="risk-tag ${riskClass[p.risk] || 'risk-tag-low'}">${p.risk}</span></td>
          <td class="hist-ts">${p.timestamp}</td>
        </tr>`).join('');
    })
    .catch(() => {});
}

function clearHistory() {
  if (!confirm('Clear all project history?')) return;
  fetch('http://localhost:5000/api/history/clear', { method: 'DELETE' })
    .then(r => r.json())
    .then(() => {
      loadHistory();
      loadDashboard();
    })
    .catch(() => {});
}

// ── Download PDF Report ──
function downloadReport() {
  const raw    = localStorage.getItem('ppcat_result');
  const input  = localStorage.getItem('ppcat');
  const btn    = document.getElementById('btnDownloadReport');

  // Guard: no prediction data
  if (!raw) {
    alert('No prediction data found. Please generate a prediction first.');
    return;
  }

  // Show loading state on button
  if (btn) { btn.disabled = true; btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Generating...'; }

  fetch('http://localhost:5000/api/download-report', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ result: JSON.parse(raw), input: JSON.parse(input || '{}') })
  })
  .then(res => {
    if (!res.ok) return res.json().then(e => { throw new Error(e.message); });
    return res.blob();
  })
  .then(blob => {
    // Trigger browser download
    const url  = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href     = url;
    link.download = 'project_report.pdf';
    link.click();
    URL.revokeObjectURL(url);
  })
  .catch(err => alert('Report generation failed: ' + err.message))
  .finally(() => {
    if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fa-solid fa-file-pdf"></i> Download Report'; }
  });
}

// ── Chart instances (kept so we can destroy before re-render) ──
let _pieChart = null, _barChart = null;

// ── Render Cost Pie + Timeline Bar charts from prediction data ──
function renderCharts(d) {
  // ── Cost Pie Chart ──
  const cost = d.cost;
  const pieLabels = [], pieData = [], pieColors = [];
  const costMap = [
    { key: 'base',     label: 'Base Cost',     color: '#0f3460' },
    { key: 'labour',   label: 'Labour Cost',   color: '#533483' },
    { key: 'material', label: 'Material Cost', color: '#1565c0' },
    { key: 'tools',    label: 'Resource Cost', color: '#2e7d32' },
    { key: 'overhead', label: 'Overhead',      color: '#e65100' },
  ];
  costMap.forEach(({ key, label, color }) => {
    if (cost[key] && cost[key] > 0) {
      pieLabels.push(label);
      pieData.push(cost[key]);
      pieColors.push(color);
    }
  });

  if (_pieChart) _pieChart.destroy();
  _pieChart = new Chart(document.getElementById('costPieChart'), {
    type: 'doughnut',
    data: {
      labels: pieLabels,
      datasets: [{ data: pieData, backgroundColor: pieColors, borderWidth: 2, borderColor: '#fff', hoverOffset: 8 }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: { position: 'bottom', labels: { padding: 16, font: { size: 12 }, usePointStyle: true } },
        tooltip: {
          callbacks: {
            label: ctx => ' ₹' + ctx.parsed.toLocaleString('en-IN') +
              ' (' + Math.round(ctx.parsed / cost.total * 100) + '%)'
          }
        }
      }
    }
  });

  // ── Timeline Bar Chart ──
  const days = d.timeline.days;
  const planning   = Math.round(days * 0.15);
  const execution  = Math.round(days * 0.60);
  const testing    = days - planning - execution;

  if (_barChart) _barChart.destroy();
  _barChart = new Chart(document.getElementById('timelineBarChart'), {
    type: 'bar',
    data: {
      labels: ['Planning', 'Execution', 'Testing'],
      datasets: [{
        label: 'Days',
        data: [planning, execution, testing],
        backgroundColor: ['#e8f0fe', '#ede7f6', '#e8f5e9'],
        borderColor:     ['#0f3460',  '#533483',  '#2e7d32'],
        borderWidth: 2,
        borderRadius: 8,
        borderSkipped: false,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: ctx => ' ' + ctx.parsed.y + ' days' } }
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: { stepSize: Math.ceil(days / 5), font: { size: 11 } },
          grid: { color: '#f0f2f8' }
        },
        x: { ticks: { font: { size: 12, weight: '600' } }, grid: { display: false } }
      }
    }
  });
}

// ── Page 3: load prediction results ──
function loadPrediction() {
  const raw     = localStorage.getItem('ppcat_result');
  const loading = document.getElementById('loadingState');
  const error   = document.getElementById('errorState');
  const results = document.getElementById('resultsState');
  if (!loading) return;

  if (!raw) {
    loading.style.display = 'none'; error.style.display = 'block';
    document.getElementById('errorMsg').textContent = 'No prediction data found. Please complete the form first.';
    return;
  }

  const d = JSON.parse(raw);
  loading.style.display = 'none'; results.style.display = 'block';

  // Metric cards
  document.getElementById('r-total').textContent  = d.cost.formatted;
  document.getElementById('r-days').textContent   = d.timeline.days + ' days';
  document.getElementById('r-months').textContent = d.timeline.months + ' months';

  // Risk Analysis panel
  const riskLevel  = d.risk || 'Low';
  const riskReason = d.riskReason || '';
  const riskKey    = riskLevel.toLowerCase();

  const riskColors = {
    high:   { bg: '#ffebee', color: '#c62828', border: '#ef9a9a', icon: 'fa-triangle-exclamation' },
    medium: { bg: '#fff8e1', color: '#e65100', border: '#ffe082', icon: 'fa-circle-exclamation'   },
    low:    { bg: '#e8f5e9', color: '#2e7d32', border: '#a5d6a7', icon: 'fa-shield-halved'         },
  };
  const rc = riskColors[riskKey] || riskColors.low;

  document.getElementById('r-risk').textContent        = riskLevel;
  document.getElementById('r-risk').style.color        = rc.color;
  document.getElementById('r-risk-reason').textContent = riskReason;

  const panel = document.getElementById('riskPanel');
  panel.style.borderLeft = `4px solid ${rc.border}`;

  const badge = document.getElementById('riskBadge');
  badge.textContent   = riskLevel + ' Risk';
  badge.style.cssText = `background:${rc.bg};color:${rc.color};border:1px solid ${rc.border};padding:4px 14px;border-radius:20px;font-size:0.8rem;font-weight:700;`;

  const iconLarge = document.getElementById('riskIconLarge');
  iconLarge.style.cssText = `width:56px;height:56px;border-radius:14px;background:${rc.bg};color:${rc.color};display:flex;align-items:center;justify-content:center;font-size:1.6rem;flex-shrink:0;`;
  iconLarge.innerHTML = `<i class="fa-solid ${rc.icon}"></i>`;

  const panelIcon = document.getElementById('riskPanelIcon');
  panelIcon.style.background = `linear-gradient(135deg,${rc.color},${rc.border})`;
  panelIcon.innerHTML = `<i class="fa-solid ${rc.icon}"></i>`;

  // Render Chart.js charts
  renderCharts(d);

  // Cost breakdown legend (text list under pie chart)
  const breakdownMap = [
    { key: 'labour',   label: 'Labour Cost',   icon: 'fa-users',      color: '#533483' },
    { key: 'material', label: 'Material Cost', icon: 'fa-cubes',      color: '#1565c0' },
    { key: 'tools',    label: 'Resource Cost', icon: 'fa-flask',      color: '#2e7d32' },
    { key: 'base',     label: 'Base Cost',     icon: 'fa-list-check', color: '#0f3460' },
    { key: 'overhead', label: 'Overhead',      icon: 'fa-building',   color: '#e65100' },
  ];
  const breakdownEl = document.getElementById('breakdownBody');
  if (breakdownEl) {
    breakdownEl.innerHTML = '';
    breakdownMap.forEach(item => {
      const val = d.cost[item.key];
      if (!val) return;
      const pct = Math.round((val / d.cost.total) * 100);
      breakdownEl.innerHTML += `
        <div class="breakdown-item">
          <div class="breakdown-label"><i class="fa-solid ${item.icon}" style="color:${item.color}"></i> ${item.label}</div>
          <div class="breakdown-value">₹${val.toLocaleString('en-IN')} <span style="color:#aaa;font-weight:400;font-size:0.78rem;">(${pct}%)</span></div>
        </div>`;
    });
  }

  // Summary — render all keys from d.summary
  const summaryEl = document.getElementById('summaryBody');
  summaryEl.innerHTML = '';
  const iconMap = {
    projectType: 'fa-briefcase', projectSize: 'fa-layer-group', teamSize: 'fa-users',
    complexity: 'fa-gauge-high', experience: 'fa-star', features: 'fa-list-check',
    components: 'fa-microchip', materialCost: 'fa-cubes', area: 'fa-ruler-combined',
    duration: 'fa-calendar-days', toolCost: 'fa-flask', materialCostPerSqft: 'fa-cubes'
  };
  Object.entries(d.summary).forEach(([key, val]) => {
    const icon = iconMap[key] || 'fa-circle-info';
    const label = key.replace(/([A-Z])/g, ' $1').replace(/^./, s => s.toUpperCase());
    summaryEl.innerHTML += `<tr><td><i class="fa-solid ${icon}"></i> ${label}</td><td>${val}</td></tr>`;
  });

  // Research resources panel (only for research type)
  const inputData = JSON.parse(localStorage.getItem('ppcat') || '{}');
  const researchPanel = document.getElementById('researchResourcesPanel');
  if (researchPanel) {
    if (inputData.projectType === 'research' && inputData.researchResources && inputData.researchResources.length) {
      researchPanel.style.display = 'block';
      const list = document.getElementById('researchResourcesList');
      list.innerHTML = inputData.researchResources
        .map(r => `<li><i class="fa-solid fa-circle-check" style="color:#2e7d32;"></i> ${r}</li>`)
        .join('');
    } else {
      researchPanel.style.display = 'none';
    }
  }

  // Timeline
  const days = d.timeline.days;
  document.getElementById('tl-dev').textContent  = 'Day ' + Math.round(days * 0.7);
  document.getElementById('tl-test').textContent = 'Day ' + Math.round(days * 0.9);
  document.getElementById('tl-end').textContent  = 'Day ' + days;
}
