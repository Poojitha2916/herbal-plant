
import os
import tensorflow as tf
from tensorflow import keras

def inspect():
    model_path = 'backend/herbal_model.keras'
    if not os.path.exists(model_path):
        return

    try:
        model = keras.models.load_model(model_path)
        
        found = False
        for layer in model.layers:
            if 'rescaling' in layer.name.lower():
                print(f"FOUND Rescaling layer: {layer.name}")
                found = True
        
        if not found:
            print("No Rescaling layer found.")
            
        print(f"Input shape: {model.input_shape}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    inspect()
