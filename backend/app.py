from flask import Flask, request, jsonify, send_from_directory, make_response
from flask_cors import CORS
from model import predict_cost_and_time, PREDICTORS
from recommender import recommend_components, recommend_research, research_prediction
import json, os
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT

# Serve frontend files from the parent folder (ppcat/)
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), '..')

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
CORS(app)

USERS_FILE = os.path.join(os.path.dirname(__file__), 'users.json')


def load_users():
    if not os.path.exists(USERS_FILE):
        default = [{"username": "admin", "password": "admin123", "name": "Administrator"}]
        save_users(default)
        return default
    with open(USERS_FILE, 'r') as f:
        return json.load(f)


def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=2)


# ── Serve frontend ─────────────────────────────────

@app.route('/')
def index():
    return send_from_directory(FRONTEND_DIR, 'login.html')

@app.route('/<path:filename>')
def static_files(filename):
    return send_from_directory(FRONTEND_DIR, filename)


# ── Auth ───────────────────────────────────────────

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')
    users = load_users()
    match = next((u for u in users if u['username'] == username and u['password'] == password), None)
    if not match:
        return jsonify({'success': False, 'message': 'Invalid username or password.'}), 401
    return jsonify({'success': True, 'name': match['name'], 'username': match['username']})


@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    name     = data.get('name', '').strip()
    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not name or not username or not password:
        return jsonify({'success': False, 'message': 'All fields are required.'}), 400
    if len(password) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters.'}), 400

    users = load_users()
    if any(u['username'] == username for u in users):
        return jsonify({'success': False, 'message': 'Username already exists.'}), 409

    users.append({'username': username, 'password': password, 'name': name})
    save_users(users)
    return jsonify({'success': True, 'message': 'Account created successfully.'})


HISTORY_FILE = os.path.join(os.path.dirname(__file__), 'history.json')


def load_history():
    """Load history from disk. Returns a list (latest first)."""
    if not os.path.exists(HISTORY_FILE):
        return []
    with open(HISTORY_FILE, 'r') as f:
        return json.load(f)


def save_history(history):
    """Persist history list to disk."""
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history, f, indent=2)


# ── Prediction ─────────────────────────────────────

# Required fields per project type
REQUIRED_FIELDS = {
    'software':     ['teamSize', 'complexity', 'experience', 'features'],
    'hardware':     ['teamSize', 'complexity', 'components'],
    'construction': ['teamSize', 'complexity', 'area', 'materialCost'],
    'research':     ['teamSize', 'complexity', 'title'],
}

@app.route('/api/predict', methods=['POST'])
def predict():
    data = request.get_json()

    project_type = data.get('projectType', '').lower()
    if not project_type:
        return jsonify({'success': False, 'message': 'Missing field: projectType'}), 400
    if project_type not in PREDICTORS:
        return jsonify({'success': False, 'message': f'Unknown project type: {project_type}'}), 400

    for field in REQUIRED_FIELDS.get(project_type, []):
        if field not in data:
            return jsonify({'success': False, 'message': f'Missing field: {field}'}), 400

    try:
        result = predict_cost_and_time(project_type, data)

        # Persist entry to history file (latest first)
        from datetime import datetime
        history = load_history()
        history.insert(0, {
            'title':     data.get('title', data.get('projectTitle', project_type.capitalize() + ' Project')),
            'type':      project_type.capitalize(),
            'cost':      result.get('cost', {}).get('formatted', '—'),
            'duration':  str(result.get('timeline', {}).get('days', '—')) + ' days',
            'risk':      result.get('risk', '—'),
            'timestamp': datetime.now().strftime('%d %b %Y, %I:%M %p'),
        })
        save_history(history)

        return jsonify({'success': True, **result})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/history', methods=['GET'])
def get_history():
    """Returns the persisted project history list (latest first)."""
    return jsonify({'success': True, 'history': load_history()})


@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    """Returns summary statistics from the persisted history file."""
    history = load_history()
    total = len(history)
    costs = []
    for p in history:
        try:
            costs.append(float(str(p['cost']).replace('Rs.', '').replace(',', '').strip()))
        except (ValueError, TypeError):
            pass
    durations = []
    for p in history:
        try:
            durations.append(float(str(p['duration']).replace('days', '').strip()))
        except (ValueError, TypeError):
            pass

    avg_cost     = round(sum(costs) / len(costs)) if costs else 0
    avg_duration = round(sum(durations) / len(durations), 1) if durations else 0
    high_risk    = sum(1 for p in history if p.get('risk') == 'High')

    return jsonify({
        'success':      True,
        'total':        total,
        'avg_cost':     avg_cost,
        'avg_duration': avg_duration,
        'high_risk':    high_risk,
        'history':      history,
    })


@app.route('/api/history/clear', methods=['DELETE'])
def clear_history():
    """Clears the persisted project history file."""
    save_history([])
    return jsonify({'success': True, 'message': 'History cleared.'})


@app.route('/api/types', methods=['GET'])
def get_types():
    """Returns supported project types."""
    return jsonify({'types': list(PREDICTORS.keys())})


@app.route('/api/recommend', methods=['POST'])
def recommend():
    """Returns recommended hardware components based on project title."""
    data  = request.get_json()
    title = data.get('title', '').strip()
    if not title:
        return jsonify({'success': False, 'message': 'Project title is required.'}), 400
    result = recommend_components(title)
    return jsonify({'success': True, **result})


@app.route('/api/recommend-research', methods=['POST'])
def recommend_research_route():
    """Auto-predicts research resources, duration, and cost from title + team size + complexity."""
    data       = request.get_json()
    title      = data.get('title', '').strip()
    complexity = data.get('complexity', 'Medium')
    team_size  = int(data.get('teamSize', 1))
    if not title:
        return jsonify({'success': False, 'message': 'Project title is required.'}), 400
    result = research_prediction(title, team_size, complexity)
    return jsonify({'success': True, **result})


# ── PDF Report ────────────────────────────────────

def _style(name, **kwargs):
    """Create a ParagraphStyle extending the named base style."""
    base = getSampleStyleSheet()[name]
    return ParagraphStyle(name + '_custom', parent=base, **kwargs)


@app.route('/api/download-report', methods=['POST'])
def download_report():
    """
    Accepts JSON: { result: <ppcat_result>, input: <ppcat> }
    Generates and streams a professional PDF report.
    """
    body = request.get_json()
    if not body or not body.get('result'):
        return jsonify({'success': False, 'message': 'No prediction data provided.'}), 400

    result = body['result']          # prediction output (cost, timeline, risk, summary)
    inp    = body.get('input', {})   # original form input (projectType, teamSize, etc.)

    # ── Styles ──────────────────────────────────────────────────────────────
    DARK   = colors.HexColor('#0f3460')
    PURPLE = colors.HexColor('#533483')
    LIGHT  = colors.HexColor('#f0f2f8')
    GREEN  = colors.HexColor('#2e7d32')
    RED    = colors.HexColor('#c62828')
    AMBER  = colors.HexColor('#e65100')

    risk_color = {'High': RED, 'Medium': AMBER, 'Low': GREEN}

    title_style    = _style('Title',   fontSize=20, textColor=DARK,   spaceAfter=4,  alignment=TA_CENTER)
    sub_style      = _style('Normal',  fontSize=9,  textColor=colors.grey, alignment=TA_CENTER, spaceAfter=2)
    h2_style       = _style('Heading2', fontSize=12, textColor=DARK,  spaceBefore=14, spaceAfter=6, fontName='Helvetica-Bold')
    body_style     = _style('Normal',  fontSize=9,  textColor=colors.HexColor('#333333'), leading=14)
    footer_style   = _style('Normal',  fontSize=8,  textColor=colors.grey, alignment=TA_CENTER)
    suggest_style  = _style('Normal',  fontSize=9,  textColor=colors.HexColor('#444444'), leading=14, leftIndent=10)

    # ── Build story ─────────────────────────────────────────────────────────
    buf   = BytesIO()
    doc   = SimpleDocTemplate(buf, pagesize=A4,
                              leftMargin=2*cm, rightMargin=2*cm,
                              topMargin=2*cm,  bottomMargin=2*cm)
    story = []

    # Header banner (coloured table acting as a banner)
    banner = Table([[Paragraph('Project Cost and Timeline Report', title_style)],
                    [Paragraph('Generated by Project Predictor System (PPCAT)', sub_style)]],
                   colWidths=[doc.width])
    banner.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT),
        ('ROUNDEDCORNERS', [6]),
        ('TOPPADDING',    (0,0), (-1,-1), 14),
        ('BOTTOMPADDING', (0,0), (-1,-1), 14),
        ('LEFTPADDING',   (0,0), (-1,-1), 16),
        ('RIGHTPADDING',  (0,0), (-1,-1), 16),
    ]))
    story += [banner, Spacer(1, 0.4*cm)]

    # ── Section helper ───────────────────────────────────────────────────────
    def section(title):
        story.append(Paragraph(title, h2_style))
        story.append(HRFlowable(width='100%', thickness=1, color=LIGHT, spaceAfter=6))

    # ── 1. Project Details ───────────────────────────────────────────────────
    section('1.  Project Details')
    summary = result.get('summary', {})
    details = [
        ['Field', 'Value'],
        ['Project Type',  summary.get('projectType', inp.get('projectType', '—')).capitalize()],
        ['Project Title', summary.get('title', inp.get('title', inp.get('projectTitle', '—')))],
        ['Team Size',     str(summary.get('teamSize', inp.get('teamSize', '—')))],
        ['Complexity',    summary.get('complexity', inp.get('complexity', '—'))],
    ]
    # Add type-specific detail rows
    if summary.get('projectSize'):  details.append(['Project Size',  summary['projectSize']])
    if summary.get('features'):     details.append(['Features',      str(summary['features'])])
    if summary.get('experience'):   details.append(['Experience (yrs)', str(summary['experience'])])
    if summary.get('area'):         details.append(['Area',           str(summary['area'])])
    if summary.get('components'):   details.append(['Components',     str(summary['components'])])

    t = Table(details, colWidths=[6*cm, doc.width - 6*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND',   (0,0), (-1,0),  DARK),
        ('TEXTCOLOR',    (0,0), (-1,0),  colors.white),
        ('FONTNAME',     (0,0), (-1,0),  'Helvetica-Bold'),
        ('FONTSIZE',     (0,0), (-1,-1), 9),
        ('BACKGROUND',   (0,1), (-1,-1), colors.white),
        ('ROWBACKGROUNDS',(0,1),(-1,-1), [colors.white, LIGHT]),
        ('GRID',         (0,0), (-1,-1), 0.4, colors.HexColor('#d0d4e8')),
        ('LEFTPADDING',  (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING',   (0,0), (-1,-1), 6),
        ('BOTTOMPADDING',(0,0), (-1,-1), 6),
        ('FONTNAME',     (0,1), (0,-1),  'Helvetica-Bold'),
    ]))
    story += [t, Spacer(1, 0.3*cm)]

    # ── 2. Prediction Results ────────────────────────────────────────────────
    section('2.  Prediction Results')
    cost     = result.get('cost', {})
    timeline = result.get('timeline', {})
    risk_lvl = result.get('risk', 'Low')
    r_color  = risk_color.get(risk_lvl, GREEN)

    pred_data = [
        ['Metric', 'Value'],
        ['Estimated Total Cost',    cost.get('formatted', '—')],
        ['Estimated Duration',      f"{timeline.get('days','—')} days  ({timeline.get('months','—')} months)"],
        ['Risk Level',              risk_lvl],
        ['Risk Reason',             result.get('riskReason', '—')],
    ]
    pt = Table(pred_data, colWidths=[6*cm, doc.width - 6*cm])
    pt.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,0),  PURPLE),
        ('TEXTCOLOR',     (0,0), (-1,0),  colors.white),
        ('FONTNAME',      (0,0), (-1,0),  'Helvetica-Bold'),
        ('FONTSIZE',      (0,0), (-1,-1), 9),
        ('BACKGROUND',    (0,1), (-1,-1), colors.white),
        ('ROWBACKGROUNDS',(0,1), (-1,-1), [colors.white, LIGHT]),
        ('GRID',          (0,0), (-1,-1), 0.4, colors.HexColor('#d0d4e8')),
        ('LEFTPADDING',   (0,0), (-1,-1), 8),
        ('RIGHTPADDING',  (0,0), (-1,-1), 8),
        ('TOPPADDING',    (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('FONTNAME',      (0,1), (0,-1),  'Helvetica-Bold'),
        # Colour the risk level cell
        ('TEXTCOLOR',     (1,3), (1,3),   r_color),
        ('FONTNAME',      (1,3), (1,3),   'Helvetica-Bold'),
    ]))
    story += [pt, Spacer(1, 0.3*cm)]

    # ── 3. Cost Breakdown ────────────────────────────────────────────────────
    section('3.  Cost Breakdown')
    cost_keys = [('base','Base Cost'), ('labour','Labour Cost'),
                 ('material','Material Cost'), ('tools','Resource / Tool Cost'),
                 ('overhead','Overhead')]
    cb_rows = [['Cost Component', 'Amount (Rs.)', '% of Total']]
    total = cost.get('total', 1) or 1
    for key, label in cost_keys:
        val = cost.get(key)
        if val:
            cb_rows.append([label, f'Rs.{val:,}', f'{round(val/total*100)}%'])
    cb_rows.append(['TOTAL', cost.get('formatted','—'), '100%'])

    ct = Table(cb_rows, colWidths=[8*cm, 5*cm, doc.width-13*cm])
    ct.setStyle(TableStyle([
        ('BACKGROUND',    (0,0),  (-1,0),   DARK),
        ('TEXTCOLOR',     (0,0),  (-1,0),   colors.white),
        ('FONTNAME',      (0,0),  (-1,0),   'Helvetica-Bold'),
        ('FONTSIZE',      (0,0),  (-1,-1),  9),
        ('ROWBACKGROUNDS',(0,1),  (-1,-2),  [colors.white, LIGHT]),
        ('BACKGROUND',    (0,-1), (-1,-1),  colors.HexColor('#e8f0fe')),
        ('FONTNAME',      (0,-1), (-1,-1),  'Helvetica-Bold'),
        ('GRID',          (0,0),  (-1,-1),  0.4, colors.HexColor('#d0d4e8')),
        ('LEFTPADDING',   (0,0),  (-1,-1),  8),
        ('RIGHTPADDING',  (0,0),  (-1,-1),  8),
        ('TOPPADDING',    (0,0),  (-1,-1),  6),
        ('BOTTOMPADDING', (0,0),  (-1,-1),  6),
        ('ALIGN',         (1,0),  (-1,-1),  'RIGHT'),
    ]))
    story += [ct, Spacer(1, 0.3*cm)]

    # ── 4. Timeline Phases ───────────────────────────────────────────────────
    section('4.  Timeline Phases')
    days      = timeline.get('days', 0)
    planning  = round(days * 0.15)
    execution = round(days * 0.60)
    testing   = days - planning - execution
    tl_rows = [
        ['Phase', 'Days', 'Description'],
        ['Planning',  str(planning),  'Requirements, architecture, and planning'],
        ['Execution', str(execution), 'Core development and implementation'],
        ['Testing',   str(testing),   'QA, bug fixes, and validation'],
        ['Total',     str(days),      f"{timeline.get('months','—')} months"],
    ]
    tlt = Table(tl_rows, colWidths=[4*cm, 3*cm, doc.width-7*cm])
    tlt.setStyle(TableStyle([
        ('BACKGROUND',    (0,0),  (-1,0),   DARK),
        ('TEXTCOLOR',     (0,0),  (-1,0),   colors.white),
        ('FONTNAME',      (0,0),  (-1,0),   'Helvetica-Bold'),
        ('FONTSIZE',      (0,0),  (-1,-1),  9),
        ('ROWBACKGROUNDS',(0,1),  (-1,-2),  [colors.white, LIGHT]),
        ('BACKGROUND',    (0,-1), (-1,-1),  colors.HexColor('#e8f0fe')),
        ('FONTNAME',      (0,-1), (-1,-1),  'Helvetica-Bold'),
        ('GRID',          (0,0),  (-1,-1),  0.4, colors.HexColor('#d0d4e8')),
        ('LEFTPADDING',   (0,0),  (-1,-1),  8),
        ('RIGHTPADDING',  (0,0),  (-1,-1),  8),
        ('TOPPADDING',    (0,0),  (-1,-1),  6),
        ('BOTTOMPADDING', (0,0),  (-1,-1),  6),
        ('ALIGN',         (1,0),  (1,-1),   'CENTER'),
    ]))
    story += [tlt, Spacer(1, 0.3*cm)]

    # ── 5. Recommended Team Roles ────────────────────────────────────────────
    section('5.  Recommended Team Roles')
    role_map = {
        'software':     ['Project Manager','Frontend Developer','Backend Developer','UI/UX Designer',
                         'Tester','DevOps Engineer','Database Admin','Business Analyst',
                         'Scrum Master','Security Engineer'],
        'hardware':     ['Project Manager','Hardware Engineer','PCB Designer','Firmware Developer',
                         'QA Tester','Procurement Lead','Systems Integrator','Technical Writer',
                         'Safety Officer','Lab Technician'],
        'construction': ['Project Manager','Civil Engineer','Site Supervisor','Architect',
                         'Safety Officer','Structural Engineer','Quantity Surveyor',
                         'Electrical Engineer','Plumbing Engineer','Quality Inspector'],
        'research':     ['Principal Investigator','Research Assistant','Data Analyst',
                         'Documentation Lead','Reviewer','Lab Technician','Statistician',
                         'Field Researcher','Ethics Officer','Report Writer'],
    }
    ptype      = inp.get('projectType', summary.get('projectType', '')).lower()
    team_size  = int(inp.get('teamSize', summary.get('teamSize', 0)) or 0)
    all_roles  = role_map.get(ptype, [])
    roles      = all_roles[:team_size] if team_size else all_roles

    role_rows = [['#', 'Role']]
    for i, r in enumerate(roles, 1):
        role_rows.append([str(i), r])

    rt = Table(role_rows, colWidths=[1.5*cm, doc.width-1.5*cm])
    rt.setStyle(TableStyle([
        ('BACKGROUND',    (0,0),  (-1,0),   DARK),
        ('TEXTCOLOR',     (0,0),  (-1,0),   colors.white),
        ('FONTNAME',      (0,0),  (-1,0),   'Helvetica-Bold'),
        ('FONTSIZE',      (0,0),  (-1,-1),  9),
        ('ROWBACKGROUNDS',(0,1),  (-1,-1),  [colors.white, LIGHT]),
        ('GRID',          (0,0),  (-1,-1),  0.4, colors.HexColor('#d0d4e8')),
        ('LEFTPADDING',   (0,0),  (-1,-1),  8),
        ('RIGHTPADDING',  (0,0),  (-1,-1),  8),
        ('TOPPADDING',    (0,0),  (-1,-1),  5),
        ('BOTTOMPADDING', (0,0),  (-1,-1),  5),
        ('ALIGN',         (0,0),  (0,-1),   'CENTER'),
    ]))
    story += [rt, Spacer(1, 0.3*cm)]

    # ── 6. Recommended Tools / Resources (research only) ────────────────────
    resources = inp.get('researchResources', [])
    if resources:
        section('6.  Recommended Tools & Resources')
        for res in resources:
            story.append(Paragraph(f'• {res}', body_style))
        story.append(Spacer(1, 0.3*cm))

    # ── 7. Suggestions ───────────────────────────────────────────────────────
    section('7.  Suggestions')
    suggestions = []
    if risk_lvl == 'High':
        suggestions += [
            'Consider reducing project complexity to lower risk.',
            'Increase team size to distribute workload more effectively.',
            'Break the project into smaller, manageable phases.',
        ]
    elif risk_lvl == 'Medium':
        suggestions += [
            'Review scope and consider simplifying certain features.',
            'Ensure adequate team coverage for critical phases.',
        ]
    else:
        suggestions.append('Project parameters look healthy. Maintain current team structure and scope.')

    if team_size and team_size < 3:
        suggestions.append('A team of fewer than 3 members may face bottlenecks — consider adding at least one more member.')
    if days > 120:
        suggestions.append('Long-duration projects benefit from milestone-based reviews every 30 days.')

    for s in suggestions:
        story.append(Paragraph(f'• {s}', suggest_style))
    story.append(Spacer(1, 0.5*cm))

    # ── Footer ───────────────────────────────────────────────────────────────
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#d0d4e8')))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph('Generated by Project Predictor System (PPCAT v1.0)  |  Confidential', footer_style))

    # ── Build PDF ────────────────────────────────────────────────────────────
    doc.build(story)
    buf.seek(0)

    response = make_response(buf.read())
    response.headers['Content-Type']        = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=project_report.pdf'
    return response


if __name__ == '__main__':
    print("\n  PPCAT running at: http://localhost:5000\n")
    app.run(debug=True, port=5000)
