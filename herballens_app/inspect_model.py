import os
import tensorflow as tf
import keras

print("DEBUG: Loading model...")
base_path = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(base_path, 'backend', 'herbal_model.keras')

if not os.path.exists(model_path):
    # Try just 'herbal_model.keras' in case we are already in backend
    model_path = os.path.join(base_path, 'herbal_model.keras')

if os.path.exists(model_path):
    try:
        model = keras.models.load_model(model_path, compile=False)
        print(f"Model loaded from: {model_path}")
        print("\n--- Model Summary (First 10 layers) ---")
        for i, layer in enumerate(model.layers[:10]):
            print(f"Layer {i}: {layer.name} ({layer.__class__.__name__})")
            if hasattr(layer, 'offset') or hasattr(layer, 'scale'):
                print(f"   Offset: {getattr(layer, 'offset', 'N/A')}, Scale: {getattr(layer, 'scale', 'N/A')}")
        
        print("\nInput shape:", model.input_shape)
    except Exception as e:
        print(f"Error loading model: {e}")
else:
    print(f"Model not found at: {model_path}")
