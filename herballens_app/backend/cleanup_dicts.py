
import json
import ast

# Load the file content
import os
base_dir = os.path.dirname(os.path.abspath(__file__))
app_py_path = os.path.join(base_dir, 'app.py')
with open(app_py_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Extract SYNONYMS
start_syn = content.find('SYNONYMS = {')
end_syn = content.find('}', start_syn) + 1
syn_str = content[start_syn + 11:end_syn]
# Manual parsing since it's a huge dictionary and might have issues with literal_eval if not perfectly formatted
# But it looks like a standard python dict literal.

# Actually, it's safer to just parse it line by line
syn_lines = content[start_syn:end_syn].split('\n')
synonyms_dict = {}
for line in syn_lines:
    line = line.strip()
    if ':' in line and line.startswith('"'):
        try:
            key_part, val_part = line.split(':', 1)
            key = key_part.strip().strip('"')
            # remove trailing comma
            val_part = val_part.strip()
            if val_part.endswith(','):
                val_part = val_part[:-1]
            val = ast.literal_eval(val_part)
            if key not in synonyms_dict:
                synonyms_dict[key] = set()
            for v in val:
                synonyms_dict[key].add(v.lower())
        except:
            continue

# Clean up synonyms: remove key from its own synonyms, remove duplicates
cleaned_synonyms = {}
for k, v in synonyms_dict.items():
    v.discard(k.lower())
    cleaned_synonyms[k] = sorted(list(v))

# Sort by key
cleaned_synonyms = dict(sorted(cleaned_synonyms.items()))

print("--- CLEANED SYNONYMS ---")
print("SYNONYMS = {")
for k, v in cleaned_synonyms.items():
    print(f'    "{k}": {json.dumps(v)},')
print("}")

# Now for FALLBACK_REMEDIES
start_rem = content.find('FALLBACK_REMEDIES = {')
end_rem = content.rfind('}', 0, content.find('SERIOUS_CONDITIONS')) + 1
# This might be tricky because it's nested. Let's find the matching closing brace.
rem_section = content[start_rem:end_rem]
rem_lines = rem_section.split('\n')
remedies_dict = {}
for line in rem_lines:
    line = line.strip()
    if ':' in line and line.startswith('"'):
        try:
            # Format: "key": {"plants": [...], "rec": "..."}
            key_part, val_part = line.split(':', 1)
            key = key_part.strip().strip('"')
            val_part = val_part.strip()
            if val_part.endswith(','):
                val_part = val_part[:-1]
            val = ast.literal_eval(val_part)
            remedies_dict[key] = val # Keep the latest one if duplicate
        except:
            continue

# Sort by key
remedies_dict = dict(sorted(remedies_dict.items()))

print("\n--- CLEANED FALLBACK_REMEDIES ---")
print("FALLBACK_REMEDIES = {")
for k, v in remedies_dict.items():
    print(f'    "{k}": {json.dumps(v)},')
print("}")
