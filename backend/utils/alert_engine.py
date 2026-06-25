# ============================================================
# EcoBloom Guardian — Alert Engine
# File: backend/utils/alert_engine.py
# ============================================================

def generate_alert(risk_score: float) -> dict:
    """
    Takes a risk score (0.0 to 1.0) from the ML model
    and returns a risk category and alert message.

    This function is the single source of truth for alert logic.
    Both the /predict route and any future notification system
    call this same function — never duplicate this logic.

    Args:
        risk_score: float between 0.0 and 1.0

    Returns:
        dict with keys: risk_category, alert_message, color_code
    """

    if risk_score < 0.25:
        return {
            "risk_category": "Low",
            "alert_message": (
                "Water quality is within normal parameters. "
                "No algal bloom activity detected. "
                "Continue routine monitoring."
            ),
            "color_code": "#2ECC71"   # green
        }

    elif risk_score < 0.50:
        return {
            "risk_category": "Medium",
            "alert_message": (
                "Elevated nutrient levels detected. "
                "Conditions are becoming favourable for algal growth. "
                "Increase monitoring frequency and check upstream sources."
            ),
            "color_code": "#F39C12"   # orange
        }

    elif risk_score < 0.75:
        return {
            "risk_category": "High",
            "alert_message": (
                "High bloom risk detected. "
                "Water parameters indicate active algal growth conditions. "
                "Issue advisory to local authorities. "
                "Restrict water use for irrigation and recreation."
            ),
            "color_code": "#E74C3C"   # red
        }

    else:
        return {
            "risk_category": "Critical",
            "alert_message": (
                "CRITICAL: Harmful algal bloom imminent or active. "
                "Immediate action required. "
                "Halt all water abstraction. "
                "Notify environmental protection agency. "
                "Deploy remediation response team."
            ),
            "color_code": "#8E44AD"   # purple
        }


def get_mock_prediction(input_data: dict) -> float:
    """
    Generates a realistic mock risk score from input values.
    Used ONLY until the ML teammate delivers the real .pkl model.
    This is deleted and replaced with the real model call later.

    Logic mirrors what the ML model will do:
    higher organic carbon + turbidity + pH = higher risk score.
    """
    score = 0.1   # baseline low risk

    ph = input_data.get("ph", 7.0)
    organic_carbon = input_data.get("organic_carbon", 10.0)
    turbidity = input_data.get("turbidity", 3.0)
    nitrate = input_data.get("nitrate", 0.0)
    phosphate = input_data.get("phosphate", 0.0)
    temperature = input_data.get("temperature", 20.0)

    # Each condition adds to the risk score
    if ph and ph > 7.5:
        score += 0.15
    if organic_carbon and organic_carbon > 15:
        score += 0.20
    if turbidity and turbidity > 4:
        score += 0.15
    if nitrate and nitrate > 5:
        score += 0.20
    if phosphate and phosphate > 0.5:
        score += 0.15
    if temperature and temperature > 25:
        score += 0.10

    # Clamp between 0 and 1
    return min(round(score, 4), 1.0)