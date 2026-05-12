"""
PPCAT Hardware Component Recommender
Recommends components, quantities, and costs based on project title keywords.
To extend: add new keywords to KEYWORD_RULES and new components to COMPONENT_DB.
"""

# ── Research Resource Database: name → cost (INR) ───────────────────────────
RESEARCH_RESOURCE_DB = {
    "Python":                  0,
    "Scikit-learn":            0,
    "TensorFlow":              0,
    "PyTorch":                 0,
    "GPU":                  5000,
    "Dataset":              2000,
    "Cloud Computing":      3000,
    "Pandas":                  0,
    "Visualization Tools":  1500,
    "Microscope":          10000,
    "Lab Equipment":        8000,
    "Chemicals":            3000,
    "Survey Tools":         1000,
    "Medical Dataset":      4000,
    "Analysis Software":    2500,
    "Questionnaire Tools":   500,
    "Data Collection Tools": 800,
    "Sensors":              2000,
    "Microcontroller":      1500,
    "Cloud Platform":       3000,
    "R Language":              0,
    "MATLAB":               5000,
    "Statistical Tools":    1000,
    "Literature Database":  2000,
    "Simulation Software":  4000,
}

# ── Research keyword rules: keyword → list of resource names ─────────────────
RESEARCH_KEYWORD_RULES = {
    "ai":                ["Python", "GPU", "Dataset", "Cloud Computing", "TensorFlow"],
    "artificial intelligence": ["Python", "GPU", "Dataset", "Cloud Computing", "TensorFlow"],
    "machine learning":  ["Python", "Scikit-learn", "Dataset", "GPU"],
    "deep learning":     ["Python", "TensorFlow", "PyTorch", "GPU", "Dataset", "Cloud Computing"],
    "neural network":    ["Python", "TensorFlow", "GPU", "Dataset"],
    "nlp":               ["Python", "Dataset", "Cloud Computing", "TensorFlow"],
    "natural language":  ["Python", "Dataset", "Cloud Computing", "TensorFlow"],
    "computer vision":   ["Python", "TensorFlow", "GPU", "Dataset", "Camera Module"],
    "data":              ["Python", "Pandas", "Visualization Tools", "Dataset"],
    "data science":      ["Python", "Pandas", "Scikit-learn", "Visualization Tools", "Dataset"],
    "analytics":         ["Python", "Pandas", "Visualization Tools", "Statistical Tools"],
    "biology":           ["Microscope", "Lab Equipment", "Chemicals", "Analysis Software"],
    "biomedical":        ["Microscope", "Lab Equipment", "Medical Dataset", "Analysis Software"],
    "chemistry":         ["Lab Equipment", "Chemicals", "Analysis Software"],
    "health":            ["Survey Tools", "Medical Dataset", "Analysis Software", "Statistical Tools"],
    "healthcare":        ["Survey Tools", "Medical Dataset", "Analysis Software", "Python"],
    "medical":           ["Medical Dataset", "Analysis Software", "Statistical Tools"],
    "clinical":          ["Medical Dataset", "Survey Tools", "Statistical Tools"],
    "survey":            ["Questionnaire Tools", "Data Collection Tools", "Statistical Tools"],
    "social":            ["Survey Tools", "Questionnaire Tools", "Statistical Tools"],
    "iot research":      ["Sensors", "Microcontroller", "Cloud Platform", "Python"],
    "iot":               ["Sensors", "Microcontroller", "Cloud Platform"],
    "environment":       ["Sensors", "Lab Equipment", "Data Collection Tools", "Python"],
    "climate":           ["Sensors", "Dataset", "Simulation Software", "Python"],
    "simulation":        ["Simulation Software", "Python", "MATLAB", "Cloud Computing"],
    "statistics":        ["R Language", "Statistical Tools", "Dataset", "Visualization Tools"],
    "economics":         ["R Language", "Statistical Tools", "Dataset", "Visualization Tools"],
    "literature":        ["Literature Database", "Survey Tools", "Analysis Software"],
    "review":            ["Literature Database", "Survey Tools", "Analysis Software"],
}

# Base duration per domain keyword (days)
_DOMAIN_DURATION = {
    "ai": 90, "artificial intelligence": 90, "machine learning": 90,
    "deep learning": 90, "neural network": 90, "nlp": 75, "natural language": 75,
    "computer vision": 90, "data science": 60, "data": 60, "analytics": 60,
    "biology": 75, "biomedical": 90, "chemistry": 60, "health": 60,
    "healthcare": 75, "medical": 75, "clinical": 75, "survey": 30,
    "social": 45, "iot research": 60, "iot": 60, "environment": 60,
    "climate": 75, "simulation": 90, "statistics": 45, "economics": 60,
    "literature": 30, "review": 30,
}

# Complexity multipliers for duration and cost
_COMPLEXITY_MULT = {"Low": 1.0, "Medium": 1.15, "High": 1.30}


def research_prediction(title: str, team_size: int, complexity: str = "Medium") -> dict:
    """
    Auto-predict research resources, duration, and cost from title + inputs.

    Duration logic:
      - Pick the highest base duration among matched domain keywords (default 60).
      - Apply complexity multiplier: High +30%, Medium +15%, Low no change.

    Cost formula:
      cost = (duration × team_size × 2000 + 5000) × complexity_multiplier

    Args:
        title:     Project title string.
        team_size: Number of team members.
        complexity: "Low" | "Medium" | "High".

    Returns:
        {
          resources:        [{name, cost}],
          totalResourceCost: int,
          duration:          int  (days),
          cost:              int  (INR),
          confidence:        "High" | "Medium" | "Low",
          matchedKeywords:   [str]
        }
    """
    title_lower  = title.lower()
    matched_kws  = []
    resource_names = []

    # Longest-phrase-first matching to avoid partial overlaps
    sorted_rules = sorted(RESEARCH_KEYWORD_RULES.items(), key=lambda x: len(x[0]), reverse=True)
    for keyword, resources in sorted_rules:
        if keyword in title_lower:
            matched_kws.append(keyword)
            for r in resources:
                if r not in resource_names:
                    resource_names.append(r)

    # Fallback generic resources when no keyword matches
    if not resource_names:
        resource_names = ["Python", "Dataset", "Analysis Software", "Survey Tools"]

    resource_list      = [{"name": r, "cost": RESEARCH_RESOURCE_DB.get(r, 1000)} for r in resource_names]
    total_resource_cost = sum(r["cost"] for r in resource_list)

    # Duration: highest base among matched keywords, default 60 if none matched
    base_duration = max((_DOMAIN_DURATION.get(k, 60) for k in matched_kws), default=60)
    multiplier    = _COMPLEXITY_MULT.get(complexity, 1.15)
    duration      = round(base_duration * multiplier)

    # Effort-based cost: labour + fixed resource overhead
    cost = round((duration * team_size * 2000 + 5000) * multiplier)

    confidence = "High" if len(matched_kws) >= 2 else "Medium" if len(matched_kws) == 1 else "Low"

    return {
        "resources":         resource_list,
        "totalResourceCost": total_resource_cost,
        "duration":          duration,
        "cost":              cost,
        "confidence":        confidence,
        "matchedKeywords":   matched_kws,
    }


# Keep old name as alias so nothing else breaks
def recommend_research(title: str, complexity: str = "Medium") -> dict:
    return research_prediction(title, 1, complexity)


# ── Component database: name → unit cost (INR) ────────────────────────────────
COMPONENT_DB = {
    "Arduino Uno":          500,
    "Raspberry Pi":        3500,
    "ESP8266 WiFi Module":  250,
    "ESP32":                600,
    "DC Motor":             300,
    "Servo Motor":          250,
    "Stepper Motor":        450,
    "BLDC Motor":          1200,
    "Motor Driver (L298N)": 180,
    "IR Sensor":            120,
    "Ultrasonic Sensor":    150,
    "Temperature Sensor":   100,
    "Humidity Sensor":      150,
    "Gas Sensor":           200,
    "Soil Moisture Sensor": 120,
    "Rain Sensor":          100,
    "Flame Sensor":         130,
    "PIR Motion Sensor":    180,
    "GPS Module":          1200,
    "GSM Module":           800,
    "Bluetooth Module":     200,
    "Camera Module":        900,
    "Flight Controller":   2500,
    "ESC (Electronic Speed Controller)": 600,
    "Propeller":            150,
    "LiPo Battery":        1500,
    "Li-ion Battery":       800,
    "9V Battery":            50,
    "Solar Panel":         1800,
    "Relay Module":         120,
    "LCD Display":          250,
    "OLED Display":         350,
    "LED":                   10,
    "Buzzer":                30,
    "Push Button":           15,
    "Potentiometer":         40,
    "Resistor Pack":         50,
    "Capacitor Pack":        60,
    "Breadboard":           120,
    "Jumper Wires":          80,
    "PCB Board":            200,
    "Power Supply (5V)":    350,
    "Voltage Regulator":     80,
    "RFID Module":          350,
    "Fingerprint Sensor":  1200,
    "Load Cell":            400,
    "HX711 Amplifier":      150,
    "Stepper Driver (A4988)": 120,
    "Encoder":              300,
    "Gyroscope (MPU6050)":  250,
    "Accelerometer":        200,
    "Barometric Sensor":    300,
    "Water Pump":           400,
    "Solenoid Valve":       500,
    "Fan":                  200,
    "Heat Sink":             80,
    "3D Printed Frame":     800,
    "Metal Chassis":       1200,
}

# ── Keyword rules: keyword → list of (component_name, quantity) ───────────────
# Each entry maps a keyword found in the project title to recommended components.
# Quantities use simple rules: motors=2-4, sensors=2-5, controllers=1, battery=1.
KEYWORD_RULES = {
    # ── Robotics ──
    "robot": [
        ("Arduino Uno", 1), ("DC Motor", 4), ("Motor Driver (L298N)", 2),
        ("Ultrasonic Sensor", 2), ("IR Sensor", 2), ("9V Battery", 2),
        ("Jumper Wires", 1), ("Breadboard", 1),
    ],
    "line following": [
        ("Arduino Uno", 1), ("DC Motor", 2), ("Motor Driver (L298N)", 1),
        ("IR Sensor", 3), ("9V Battery", 1), ("Breadboard", 1),
    ],
    "arm": [
        ("Arduino Uno", 1), ("Servo Motor", 6), ("Potentiometer", 3),
        ("9V Battery", 1), ("Breadboard", 1),
    ],
    "humanoid": [
        ("Arduino Uno", 2), ("Servo Motor", 12), ("Gyroscope (MPU6050)", 1),
        ("Li-ion Battery", 2), ("PCB Board", 1),
    ],
    "obstacle": [
        ("Arduino Uno", 1), ("DC Motor", 2), ("Motor Driver (L298N)", 1),
        ("Ultrasonic Sensor", 3), ("9V Battery", 1),
    ],

    # ── Drone / UAV ──
    "drone": [
        ("Flight Controller", 1), ("BLDC Motor", 4),
        ("ESC (Electronic Speed Controller)", 4), ("Propeller", 4),
        ("GPS Module", 1), ("LiPo Battery", 1), ("Camera Module", 1),
    ],
    "uav": [
        ("Flight Controller", 1), ("BLDC Motor", 4),
        ("ESC (Electronic Speed Controller)", 4), ("Propeller", 4),
        ("GPS Module", 1), ("LiPo Battery", 2),
    ],
    "quadcopter": [
        ("Flight Controller", 1), ("BLDC Motor", 4),
        ("ESC (Electronic Speed Controller)", 4), ("Propeller", 8),
        ("LiPo Battery", 1), ("3D Printed Frame", 1),
    ],

    # ── Home Automation / IoT ──
    "home automation": [
        ("Raspberry Pi", 1), ("Relay Module", 4), ("ESP8266 WiFi Module", 2),
        ("PIR Motion Sensor", 2), ("LCD Display", 1), ("Power Supply (5V)", 1),
    ],
    "smart home": [
        ("Raspberry Pi", 1), ("ESP32", 2), ("Relay Module", 4),
        ("Temperature Sensor", 2), ("PIR Motion Sensor", 2), ("Power Supply (5V)", 1),
    ],
    "iot": [
        ("ESP32", 1), ("Temperature Sensor", 2), ("Humidity Sensor", 1),
        ("Relay Module", 2), ("Power Supply (5V)", 1),
    ],
    "automation": [
        ("Arduino Uno", 1), ("Relay Module", 4), ("PIR Motion Sensor", 2),
        ("LCD Display", 1), ("Power Supply (5V)", 1),
    ],

    # ── Weather / Environment ──
    "weather": [
        ("Arduino Uno", 1), ("Temperature Sensor", 2), ("Humidity Sensor", 1),
        ("Barometric Sensor", 1), ("LCD Display", 1), ("9V Battery", 1),
    ],
    "environment": [
        ("Arduino Uno", 1), ("Temperature Sensor", 2), ("Gas Sensor", 1),
        ("Soil Moisture Sensor", 2), ("LCD Display", 1),
    ],
    "air quality": [
        ("Arduino Uno", 1), ("Gas Sensor", 3), ("Temperature Sensor", 1),
        ("OLED Display", 1), ("Buzzer", 1),
    ],

    # ── Agriculture / Smart Farming ──
    "agriculture": [
        ("Arduino Uno", 1), ("Soil Moisture Sensor", 4), ("Temperature Sensor", 2),
        ("Water Pump", 2), ("Relay Module", 2), ("Solar Panel", 1),
    ],
    "irrigation": [
        ("Arduino Uno", 1), ("Soil Moisture Sensor", 3), ("Water Pump", 2),
        ("Solenoid Valve", 2), ("Relay Module", 2), ("9V Battery", 1),
    ],
    "greenhouse": [
        ("Raspberry Pi", 1), ("Temperature Sensor", 3), ("Humidity Sensor", 2),
        ("Soil Moisture Sensor", 4), ("Water Pump", 1), ("Fan", 2), ("Relay Module", 4),
    ],

    # ── Security / Surveillance ──
    "security": [
        ("Raspberry Pi", 1), ("Camera Module", 2), ("PIR Motion Sensor", 3),
        ("Buzzer", 1), ("GSM Module", 1), ("Power Supply (5V)", 1),
    ],
    "surveillance": [
        ("Raspberry Pi", 1), ("Camera Module", 2), ("PIR Motion Sensor", 4),
        ("GSM Module", 1), ("Power Supply (5V)", 1),
    ],
    "rfid": [
        ("Arduino Uno", 1), ("RFID Module", 2), ("LCD Display", 1),
        ("Buzzer", 1), ("Relay Module", 1),
    ],
    "fingerprint": [
        ("Arduino Uno", 1), ("Fingerprint Sensor", 1), ("LCD Display", 1),
        ("Relay Module", 1), ("Buzzer", 1),
    ],

    # ── Solar / Energy ──
    "solar": [
        ("Solar Panel", 2), ("Arduino Uno", 1), ("Voltage Regulator", 2),
        ("Li-ion Battery", 2), ("LCD Display", 1),
    ],
    "energy": [
        ("Arduino Uno", 1), ("Voltage Regulator", 2), ("Solar Panel", 1),
        ("Li-ion Battery", 1), ("LCD Display", 1),
    ],

    # ── Health / Medical ──
    "health": [
        ("Arduino Uno", 1), ("Temperature Sensor", 1), ("Humidity Sensor", 1),
        ("OLED Display", 1), ("Buzzer", 1), ("GSM Module", 1),
    ],
    "heart rate": [
        ("Arduino Uno", 1), ("OLED Display", 1), ("Buzzer", 1), ("9V Battery", 1),
    ],
    "patient": [
        ("Raspberry Pi", 1), ("Temperature Sensor", 2), ("GSM Module", 1),
        ("OLED Display", 1), ("Buzzer", 1),
    ],

    # ── Vehicle / Transport ──
    "vehicle": [
        ("Arduino Uno", 1), ("GPS Module", 1), ("GSM Module", 1),
        ("Ultrasonic Sensor", 2), ("LCD Display", 1), ("Li-ion Battery", 1),
    ],
    "car": [
        ("Arduino Uno", 1), ("DC Motor", 4), ("Motor Driver (L298N)", 2),
        ("Ultrasonic Sensor", 2), ("Bluetooth Module", 1), ("Li-ion Battery", 1),
    ],
    "tracking": [
        ("Arduino Uno", 1), ("GPS Module", 1), ("GSM Module", 1),
        ("Li-ion Battery", 1), ("LED", 2),
    ],

    # ── Weight / Load ──
    "weight": [
        ("Arduino Uno", 1), ("Load Cell", 2), ("HX711 Amplifier", 1),
        ("LCD Display", 1), ("9V Battery", 1),
    ],
    "scale": [
        ("Arduino Uno", 1), ("Load Cell", 4), ("HX711 Amplifier", 2),
        ("OLED Display", 1), ("9V Battery", 1),
    ],
}


def recommend_components(title: str) -> dict:
    """
    Analyse the project title and return recommended components.

    Steps:
    1. Tokenise the title to lowercase words/phrases.
    2. Match against KEYWORD_RULES (longest phrase match first).
    3. Merge duplicate components by summing quantities.
    4. Look up unit cost from COMPONENT_DB.
    5. Return structured result with confidence score.

    Args:
        title: Project title string entered by the user.

    Returns:
        {
          components: [{name, quantity, unitCost, totalCost}],
          totalMaterialCost: int,
          confidence: "High" | "Medium" | "Low",
          matchedKeywords: [str]
        }
    """
    title_lower = title.lower()
    merged = {}        # component_name → quantity
    matched_kws = []

    # Sort rules by keyword length descending so "line following" matches before "line"
    sorted_rules = sorted(KEYWORD_RULES.items(), key=lambda x: len(x[0]), reverse=True)

    for keyword, components in sorted_rules:
        if keyword in title_lower:
            matched_kws.append(keyword)
            for comp_name, qty in components:
                # Merge: take the max quantity if component already added
                merged[comp_name] = max(merged.get(comp_name, 0), qty)

    # Build component list with costs
    component_list = []
    total_material = 0

    for name, qty in merged.items():
        unit_cost  = COMPONENT_DB.get(name, 200)   # default 200 if not in DB
        total_cost = unit_cost * qty
        total_material += total_cost
        component_list.append({
            "name":      name,
            "quantity":  qty,
            "unitCost":  unit_cost,
            "totalCost": total_cost,
        })

    # Confidence based on number of keyword matches
    confidence = "High" if len(matched_kws) >= 2 else "Medium" if len(matched_kws) == 1 else "Low"

    # If no match, return a generic starter kit
    if not component_list:
        component_list = [
            {"name": "Arduino Uno",   "quantity": 1, "unitCost": 500,  "totalCost": 500},
            {"name": "Breadboard",    "quantity": 1, "unitCost": 120,  "totalCost": 120},
            {"name": "Jumper Wires",  "quantity": 1, "unitCost": 80,   "totalCost": 80},
            {"name": "LED",           "quantity": 5, "unitCost": 10,   "totalCost": 50},
            {"name": "Resistor Pack", "quantity": 1, "unitCost": 50,   "totalCost": 50},
        ]
        total_material = sum(c["totalCost"] for c in component_list)
        confidence = "Low"

    return {
        "components":        component_list,
        "totalMaterialCost": total_material,
        "confidence":        confidence,
        "matchedKeywords":   matched_kws,
    }
