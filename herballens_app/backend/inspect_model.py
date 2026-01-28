
import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'  # Suppress TF logs

import tensorflow as tf
from tensorflow import keras

def inspect():
    model_path = 'backend/herbal_model.keras'
    if not os.path.exists(model_path):
        model_path = 'herbal_model.keras' # Try local if relative fails
        if not os.path.exists(model_path):
            print(f"Model not found.")
            return

    try:
        model = keras.models.load_model(model_path)
        print("SUCCESS: Model loaded.")
        
        rescaling_found = False
        for layer in model.layers:
            if 'rescaling' in layer.name.lower():
                print(f"FOUND: {layer.name} with scale {layer.scale if hasattr(layer, 'scale') else 'unknown'}")
                rescaling_found = True
        
        if not rescaling_found:
            print("RESULT: No Rescaling layer found.")

        print(f"INPUT_SHAPE: {model.input_shape}")
        
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    inspect()
