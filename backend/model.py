"""
PPCAT ML Prediction Model
Loads trained RandomForest models and uses them to predict
cost and duration for each project type.
"""

import joblib
import os
import numpy as np

# ── Load all trained models at startup ────────────────────────────────────────
MODELS_DIR = os.path.join(os.path.dirname(__file__), 'models')

def _load(ptype, kind):
    """Load a saved .pkl model file."""
    return joblib.load(os.path.join(MODELS_DIR, f'{ptype}_{kind}.pkl'))

# Cache models in memory so they are loaded only once
_MODELS = {}
for _t in ['software', 'hardware', 'construction', 'research']:
    _MODELS[_t] = {
        'cost':     _load(_t, 'cost'),
        'days':     _load(_t, 'days'),
        'features': _load(_t, 'features'),
    }

# ── Shared encoders ────────────────────────────────────────────────────────────
COMPLEXITY_ENC = {'Low': 0, 'Medium': 1, 'High': 2}
SIZE_ENC       = {'Small': 0, 'Medium': 1, 'Large': 2}

def _enc_complexity(c): return COMPLEXITY_ENC.get(c, 1)
def _enc_size(s):       return SIZE_ENC.get(s, 1)

def calculate_risk(complexity: str, team_size: int, duration: int) -> dict:
    """
    Determine risk level and reason from complexity, team size, and duration.

    Rules (evaluated in priority order):
      1. High complexity + team_size <= 3  → High Risk
      2. High complexity + duration > 80   → High Risk
      3. Medium complexity + team_size <= 3 → Medium Risk
      4. Medium complexity + duration > 80  → Medium Risk
      5. Any complexity + duration > 80     → Medium Risk
      6. Otherwise                          → Low Risk

    Returns:
        { risk_level: str, reason: str }
    """
    reasons = []
    level   = 'Low'

    if complexity == 'High' and team_size <= 3:
        level = 'High'
        reasons.append('high complexity with a small team')
    elif complexity == 'High' and duration > 80:
        level = 'High'
        reasons.append('high complexity over a long duration')
    elif complexity == 'Medium' and team_size <= 3:
        level = 'Medium'
        reasons.append('medium complexity with a small team')
    elif complexity == 'Medium' and duration > 80:
        level = 'Medium'
        reasons.append('medium complexity project exceeds 80 days')
    elif duration > 80:
        level = 'Medium'
        reasons.append('project duration exceeds 80 days')

    # Secondary escalation: long duration always bumps Low → Medium
    if level == 'Low' and duration > 80:
        level = 'Medium'
        reasons.append('duration exceeds 80 days')

    if not reasons:
        reasons.append('low complexity, adequate team size, and short duration')

    return {
        'risk_level': level,
        'reason':     'Risk is ' + level + ' due to ' + '; '.join(reasons) + '.'
    }


def _risk(complexity, team_size, duration=30, experience=None):
    """Thin wrapper kept for backward compatibility — returns just the level string."""
    return calculate_risk(complexity, team_size, duration)['risk_level']

def _predict(ptype, feature_values):
    """Run ML prediction. Uses numpy array — models retrained without feature names."""
    m = _MODELS[ptype]
    X = np.array(feature_values, dtype=float).reshape(1, -1)
    cost = max(0, round(m['cost'].predict(X)[0]))
    days = max(1, round(m['days'].predict(X)[0]))
    return cost, days


# ── SOFTWARE ───────────────────────────────────────────────────────────────────
def predict_software(data):
    """
    Features: team_size, complexity_enc, experience, features, size_enc
    ML model predicts actual_cost and actual_days from dataset.
    """
    team_size    = int(data['teamSize'])
    complexity   = data['complexity']
    experience   = int(data['experience'])
    features     = int(data['features'])
    project_size = data.get('projectSize', 'Medium')

    feature_values = [
        team_size,
        _enc_complexity(complexity),
        experience,
        features,
        _enc_size(project_size),
    ]

    total_cost, duration_days = _predict('software', feature_values)

    # Cost breakdown (proportional estimates from domain knowledge)
    labour   = round(total_cost * 0.65)
    overhead = round(total_cost * 0.15)
    base     = total_cost - labour - overhead
    risk     = calculate_risk(complexity, team_size, duration_days)

    return {
        'cost': {
            'total': total_cost, 'labour': labour,
            'base': base, 'overhead': overhead,
            'formatted': f'Rs.{total_cost:,}'
        },
        'timeline': {
            'days': duration_days,
            'weeks': round(duration_days / 5, 1),
            'months': round(duration_days / 22, 1)
        },
        'risk':       risk['risk_level'],
        'riskReason': risk['reason'],
        'summary': {
            'projectType': 'Software', 'projectSize': project_size,
            'teamSize': team_size, 'complexity': complexity,
            'experience': experience, 'features': features
        }
    }


# ── HARDWARE ───────────────────────────────────────────────────────────────────
def predict_hardware(data):
    """
    Features: team_size, complexity_enc, material_cost
    material_cost = sum(component cost * quantity)
    """
    team_size  = int(data['teamSize'])
    complexity = data['complexity']
    components = data.get('components', [])

    material_cost = sum(float(c['cost']) * int(c['quantity']) for c in components)

    feature_values = [
        team_size,
        _enc_complexity(complexity),
        material_cost,
    ]

    total_cost, duration_days = _predict('hardware', feature_values)

    labour   = round(total_cost * 0.50)
    overhead = round(total_cost * 0.08)
    risk     = calculate_risk(complexity, team_size, duration_days)

    return {
        'cost': {
            'total': total_cost, 'material': round(material_cost),
            'labour': labour, 'overhead': overhead,
            'formatted': f'Rs.{total_cost:,}'
        },
        'timeline': {
            'days': duration_days,
            'weeks': round(duration_days / 5, 1),
            'months': round(duration_days / 22, 1)
        },
        'risk':       risk['risk_level'],
        'riskReason': risk['reason'],
        'summary': {
            'projectType': 'Hardware', 'teamSize': team_size,
            'complexity': complexity, 'components': len(components),
            'materialCost': f'Rs.{material_cost:,.0f}'
        }
    }


# ── CONSTRUCTION ───────────────────────────────────────────────────────────────
def predict_construction(data):
    """
    Features: team_size, complexity_enc, area, material_cost_per_sqft
    """
    team_size          = int(data['teamSize'])
    complexity         = data['complexity']
    area               = float(data['area'])
    material_per_sqft  = float(data['materialCost'])

    feature_values = [
        team_size,
        _enc_complexity(complexity),
        area,
        material_per_sqft,
    ]

    total_cost, duration_days = _predict('construction', feature_values)

    material = round(area * material_per_sqft)
    labour   = round(total_cost * 0.30)
    overhead = round(total_cost * 0.12)
    risk     = calculate_risk(complexity, team_size, duration_days)

    return {
        'cost': {
            'total': total_cost, 'material': material,
            'labour': labour, 'overhead': overhead,
            'formatted': f'Rs.{total_cost:,}'
        },
        'timeline': {
            'days': duration_days,
            'weeks': round(duration_days / 5, 1),
            'months': round(duration_days / 22, 1)
        },
        'risk':       risk['risk_level'],
        'riskReason': risk['reason'],
        'summary': {
            'projectType': 'Construction',
            'area': f'{area:,.0f} sq ft',
            'materialCostPerSqft': f'Rs.{material_per_sqft:,.0f}',
            'teamSize': team_size, 'complexity': complexity
        }
    }


# ── RESEARCH ───────────────────────────────────────────────────────────────────
def predict_research(data):
    """
    Auto-predicts cost and duration from title + team_size + complexity.
    duration and toolCost are derived via research_prediction(), not user-supplied.
    """
    from recommender import research_prediction

    team_size  = int(data['teamSize'])
    complexity = data['complexity']
    title      = data.get('title', '')

    # Get auto-predicted values from the recommender
    rec           = research_prediction(title, team_size, complexity)
    duration_days = rec['duration']
    tool_cost     = rec['totalResourceCost']
    total_cost    = rec['cost']

    labour   = round(total_cost * 0.60)
    tools    = round(tool_cost)
    overhead = round(total_cost * 0.10)
    risk     = calculate_risk(complexity, team_size, duration_days)

    return {
        'cost': {
            'total': total_cost, 'labour': labour,
            'tools': tools, 'overhead': overhead,
            'formatted': f'Rs.{total_cost:,}'
        },
        'timeline': {
            'days': duration_days,
            'weeks': round(duration_days / 5, 1),
            'months': round(duration_days / 22, 1)
        },
        'risk':       risk['risk_level'],
        'riskReason': risk['reason'],
        'summary': {
            'projectType': 'Research',
            'title':       title or '—',
            'duration':    f'{duration_days} days',
            'teamSize':    team_size,
            'toolCost':    f'Rs.{tool_cost:,.0f}',
            'complexity':  complexity
        }
    }


# ── Router ─────────────────────────────────────────────────────────────────────
PREDICTORS = {
    'software':     predict_software,
    'hardware':     predict_hardware,
    'construction': predict_construction,
    'research':     predict_research,
}

def predict_cost_and_time(project_type, data):
    """Main entry point — routes to the correct ML predictor."""
    fn = PREDICTORS.get(project_type.lower())
    if not fn:
        raise ValueError(f'Unknown project type: {project_type}')
    return fn(data)
