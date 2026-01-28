
import sys
import os

# Mock necessary parts
SYNONYMS = {
    "cold": ["common cold", "congestion", "flu", "runny nose", "sinusitis"],
    "cough": ["bronchitis", "coughing", "dry cough", "wet cough"],
}

FALLBACK_REMEDIES = {
    "cold": {"plants": ["Ginger", "Tulsi", "Black Pepper"], "rec": "Drink decoction of Ginger, Tulsi or Black Pepper"},
    "cough": {"plants": ["Honey", "Turmeric", "Licorice (Mulethi)"], "rec": "Drink or paste of Honey, Turmeric or Licorice"},
}

SERIOUS_CONDITIONS = ["cancer", "heart attack"]
STATIC_PLANT_INFO = {}

def get_herbal_remedy_fallback(query):
    """Provides specific remedies for EACH problem detected in the user query."""
    query = query.lower().strip()
    print(f"DEBUG: get_herbal_remedy_fallback query: '{query}'")
    
    # Check for serious conditions first
    if any(condition in query for condition in SERIOUS_CONDITIONS):
        print("DEBUG: Serious condition detected")
        return (
            "⚠️ **Urgent Medical Notice**\n\n"
            "This condition requires immediate professional medical attention. "
            "Herbal remedies are not suitable for this problem. "
            "Please visit a doctor or emergency room immediately."
        )

    intro = "Here are the best herbal remedies for your query:\n\n"
    footer = "\n\n⚠️ *Note: If symptoms persist or are severe, please visit a doctor.*"
    
    results = []

    # Detect health problems
    detected_keys = []
    for key, syns in SYNONYMS.items():
        if key in query or any(syn in query for syn in syns):
            print(f"DEBUG: Detected key: {key}")
            if key not in detected_keys:
                detected_keys.append(key)
    
    # Generate remedy for EACH detected problem
    for key in detected_keys:
        remedy_data = FALLBACK_REMEDIES.get(key)
        if remedy_data:
            print(f"DEBUG: Found remedy data for {key}")
            plants_list = remedy_data.get("plants", [])
            rec = remedy_data.get("rec", "")
            
            problem_remedy = f"**For {key.capitalize()}:**\n"
            for i, plant in enumerate(plants_list, 1):
                problem_remedy += f"{i}. {plant.title()}\n"
            
            # Blank line and recommendation line
            problem_remedy += f"**Recommendation** :- {rec}"
            results.append(problem_remedy)

    # If no specific health problem detected, check for plant names
    if not results:
        for p_name, p_info in STATIC_PLANT_INFO.items():
            if p_name.lower() in query or p_name.replace("_", " ").lower() in query:
                clean_name = p_name.replace("_", " ")
                description = p_info.get('description', '').split('.')[0]
                if description:
                    description = description[0].upper() + description[1:] + "."
                results.append(f"**For {clean_name}:**\n1. {clean_name.title()}\n**Recommendation** :- {description}")
                break

    if results:
        return intro + "\n\n".join(results) + footer
    
    return "I'm sorry, I couldn't find a specific herbal remedy for that. Please consult a professional herbalist or a doctor for guidance."

if __name__ == "__main__":
    query = "I have a cold and cough"
    print(get_herbal_remedy_fallback(query))
