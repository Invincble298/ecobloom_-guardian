# ============================================================
# EcoBloom Guardian — Microbe Recommendation Engine
# File: backend/services/microbe_recommender.py
# ============================================================

# This is our internal microbe database — built from published
# research on plastic-degrading microorganisms.
# Each entry contains the conditions that organism thrives in.
# When your ML teammate is ready, this can be replaced with
# a similarity search model — the route stays identical.

MICROBE_DATABASE = [
    {
        "name": "Ideonella sakaiensis",
        "plastic_types": ["PET"],
        "temp_min": 15, "temp_max": 42,
        "ph_min": 6.0, "ph_max": 8.5,
        "oxygen": "aerobic",       # needs oxygen
        "efficiency": 0.92,        # how well it degrades (0–1)
        "notes": "Primary PET degrader, produces PETase enzyme"
    },
    {
        "name": "Pseudomonas putida",
        "plastic_types": ["PE", "PVC", "PS"],
        "temp_min": 10, "temp_max": 42,
        "ph_min": 5.5, "ph_max": 9.0,
        "oxygen": "aerobic",
        "efficiency": 0.78,
        "notes": "Highly adaptable, degrades multiple plastic types"
    },
    {
        "name": "Bacillus subtilis",
        "plastic_types": ["PE", "PP", "PET"],
        "temp_min": 15, "temp_max": 55,
        "ph_min": 6.0, "ph_max": 8.5,
        "oxygen": "facultative",   # works with or without oxygen
        "efficiency": 0.71,
        "notes": "Spore-forming, survives harsh environments"
    },
    {
        "name": "Rhodococcus ruber",
        "plastic_types": ["PE", "PS"],
        "temp_min": 10, "temp_max": 40,
        "ph_min": 6.0, "ph_max": 9.0,
        "oxygen": "aerobic",
        "efficiency": 0.75,
        "notes": "Effective against polyethylene biofilms"
    },
    {
        "name": "Aspergillus tubingensis",
        "plastic_types": ["PU", "PVC"],
        "temp_min": 20, "temp_max": 45,
        "ph_min": 4.5, "ph_max": 8.0,
        "oxygen": "aerobic",
        "efficiency": 0.68,
        "notes": "Fungal degrader, works in humid conditions"
    },
    {
        "name": "Pestalotiopsis microspora",
        "plastic_types": ["PU"],
        "temp_min": 18, "temp_max": 40,
        "ph_min": 5.0, "ph_max": 8.0,
        "oxygen": "anaerobic",     # works WITHOUT oxygen
        "efficiency": 0.85,
        "notes": "Rare anaerobic plastic degrader, found in Amazon"
    },
    {
        "name": "Klebsiella pneumoniae",
        "plastic_types": ["HDPE", "LDPE", "PE"],
        "temp_min": 20, "temp_max": 45,
        "ph_min": 6.0, "ph_max": 8.5,
        "oxygen": "facultative",
        "efficiency": 0.66,
        "notes": "Common in soil and water environments"
    },
    {
        "name": "Streptomyces species",
        "plastic_types": ["PE", "PP", "PU", "PS"],
        "temp_min": 15, "temp_max": 40,
        "ph_min": 6.0, "ph_max": 9.0,
        "oxygen": "aerobic",
        "efficiency": 0.73,
        "notes": "Soil bacteria, broad plastic degradation range"
    },
]

# Plastic type aliases — handles user input variations
# e.g. user types "plastic bottle" → maps to "PET"
PLASTIC_ALIASES = {
    "plastic bottle": "PET",
    "bottle": "PET",
    "polyethylene terephthalate": "PET",
    "polyethylene": "PE",
    "polypropylene": "PP",
    "polystyrene": "PS",
    "styrofoam": "PS",
    "polyurethane": "PU",
    "foam": "PU",
    "pvc": "PVC",
    "polyvinyl chloride": "PVC",
    "hdpe": "HDPE",
    "ldpe": "LDPE",
    "high density polyethylene": "HDPE",
    "low density polyethylene": "LDPE",
    "pet": "PET",
    "pe": "PE",
    "pp": "PP",
    "ps": "PS",
    "pu": "PU",
}


def normalise_plastic_type(plastic_input: str) -> str:
    """
    Converts user-entered plastic type to a standard code.
    Case-insensitive — "PET", "pet", "Pet" all work.
    """
    cleaned = plastic_input.strip().lower()
    return PLASTIC_ALIASES.get(cleaned, plastic_input.upper())
    # If not found in aliases, just uppercase it and try anyway


def score_microbe(microbe: dict, plastic_type: str,
                  temperature: float = None,
                  ph: float = None) -> float:
    """
    Calculates a match score (0.0 to 1.0) between a microbe
    and the given conditions.

    Scoring logic:
    - Plastic type match is mandatory (score = 0 if no match)
    - Temperature within range adds to score
    - pH within range adds to score
    - Base score is the microbe's efficiency rating

    Args:
        microbe: one entry from MICROBE_DATABASE
        plastic_type: normalised plastic code e.g. "PET"
        temperature: optional float in Celsius
        ph: optional float

    Returns:
        float score between 0.0 and 1.0
    """

    # Plastic type must match — if not, this microbe is irrelevant
    if plastic_type not in microbe["plastic_types"]:
        return 0.0

    # Start with the microbe's base efficiency as the score
    score = microbe["efficiency"]

    # Bonus if temperature is within ideal range
    if temperature is not None:
        if microbe["temp_min"] <= temperature <= microbe["temp_max"]:
            score += 0.05   # small bonus for ideal temperature
        else:
            # Penalise if temperature is outside range
            # The further outside, the bigger the penalty
            temp_distance = min(
                abs(temperature - microbe["temp_min"]),
                abs(temperature - microbe["temp_max"])
            )
            score -= min(temp_distance * 0.01, 0.20)
            # Cap penalty at -0.20 so score doesn't go very negative

    # Bonus if pH is within ideal range
    if ph is not None:
        if microbe["ph_min"] <= ph <= microbe["ph_max"]:
            score += 0.05
        else:
            ph_distance = min(
                abs(ph - microbe["ph_min"]),
                abs(ph - microbe["ph_max"])
            )
            score -= min(ph_distance * 0.05, 0.15)

    # Clamp final score between 0 and 1
    return round(max(0.0, min(score, 1.0)), 4)


def get_recommendations(plastic_type: str,
                        temperature: float = None,
                        ph: float = None,
                        top_n: int = 3) -> dict:
    """
    Main function called by the API route.
    Scores all microbes and returns the top N matches.

    Args:
        plastic_type: raw user input e.g. "PET", "bottle", "pvc"
        temperature: optional ambient temperature in Celsius
        ph: optional pH of environment
        top_n: how many recommendations to return (default 3)

    Returns:
        dict with recommendations, scores, and conditions checked
    """

    # Normalise the plastic type first
    normalised_type = normalise_plastic_type(plastic_type)

    # Score every microbe in our database
    scored = []
    for microbe in MICROBE_DATABASE:
        score = score_microbe(microbe, normalised_type, temperature, ph)
        if score > 0:    # only include microbes that can handle this plastic
            scored.append({
                "name": microbe["name"],
                "score": score,
                "efficiency": microbe["efficiency"],
                "oxygen_requirement": microbe["oxygen"],
                "notes": microbe["notes"],
                "temp_range": f"{microbe['temp_min']}–{microbe['temp_max']}°C",
                "ph_range": f"{microbe['ph_min']}–{microbe['ph_max']}",
            })

    # Sort by score descending — best match first
    scored.sort(key=lambda x: x["score"], reverse=True)

    # Take top N results
    top_matches = scored[:top_n]

    # Build conditions_matched summary for the response
    conditions_checked = {
        "plastic_type_input": plastic_type,
        "plastic_type_normalised": normalised_type,
        "temperature_provided": temperature is not None,
        "ph_provided": ph is not None,
        "total_microbes_evaluated": len(MICROBE_DATABASE),
        "compatible_microbes_found": len(scored),
    }

    return {
        "recommendations": top_matches,
        "conditions": conditions_checked,
        "confidence_score": top_matches[0]["score"] if top_matches else 0.0
    }