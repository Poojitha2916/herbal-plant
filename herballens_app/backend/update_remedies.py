import re
import os

def update_app_py():
    # Paths
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    cleaned_path = os.path.join(backend_dir, "cleaned_output.txt")
    app_py_path = os.path.join(backend_dir, "app.py")

    if not os.path.exists(cleaned_path):
        print(f"Error: {cleaned_path} not found")
        return
    if not os.path.exists(app_py_path):
        print(f"Error: {app_py_path} not found")
        return

    # Read cleaned data
    with open(cleaned_path, 'r', encoding='utf-16') as f:
        content = f.read()

    # Extract SYNONYMS
    synonyms_match = re.search(r'SYNONYMS = \{(.*?)\}', content, re.DOTALL)
    if not synonyms_match:
        print("Error: Could not find SYNONYMS in cleaned_output.txt")
        return
    new_synonyms = "SYNONYMS = {" + synonyms_match.group(1) + "}"

    # Extract FALLBACK_REMEDIES
    fallback_match = re.search(r'FALLBACK_REMEDIES = \{(.*?)\}', content, re.DOTALL)
    if not fallback_match:
        print("Error: Could not find FALLBACK_REMEDIES in cleaned_output.txt")
        return
    new_fallback = "FALLBACK_REMEDIES = {" + fallback_match.group(1) + "}"

    # Read app.py
    with open(app_py_path, 'r', encoding='utf-8') as f:
        app_content = f.read()

    # Replace SYNONYMS in app.py
    # We look for SYNONYMS = { ... }
    app_content = re.sub(r'SYNONYMS = \{.*?\}', new_synonyms, app_content, flags=re.DOTALL)

    # Replace FALLBACK_REMEDIES in app.py
    app_content = re.sub(r'FALLBACK_REMEDIES = \{.*?\}', new_fallback, app_content, flags=re.DOTALL)

    # Write back to app.py
    with open(app_py_path, 'w', encoding='utf-8') as f:
        f.write(app_content)
    
    print("Successfully updated app.py with new SYNONYMS and FALLBACK_REMEDIES")

if __name__ == "__main__":
    update_app_py()
