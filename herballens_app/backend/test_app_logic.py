
import sys
import os

# Add backend to path so we can import app
sys.path.append(os.path.join(os.getcwd(), 'backend'))

try:
    from app import get_herbal_remedy_fallback, SYNONYMS, FALLBACK_REMEDIES
    
    print("Testing get_herbal_remedy_fallback with 'cold'...")
    response = get_herbal_remedy_fallback("cold")
    print("-" * 20)
    print(response)
    print("-" * 20)
    
    if "Ginger" in response or "Tulsi" in response:
        print("SUCCESS: Found cold remedies.")
    else:
        print("FAILURE: Cold remedies not found.")
        
    print("\nTesting get_herbal_remedy_fallback with 'cough'...")
    response = get_herbal_remedy_fallback("cough")
    print("-" * 20)
    print(response)
    print("-" * 20)
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
