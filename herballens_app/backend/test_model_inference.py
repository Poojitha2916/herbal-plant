
import os
import sys
import numpy as np
from PIL import Image
import json

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

def test_prediction():
    from app import get_model, class_names, preprocess_image, preprocess_input
    
    print("Loading model...")
    model = get_model()
    if model is None:
        print("Model could not be loaded.")
        return

    print(f"Model loaded. Input shape: {model.input_shape}")
    
    # Create a fake image (random noise)
    print("Creating fake image...")
    fake_img = Image.fromarray(np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8))
    
    # Preprocess
    print("Preprocessing...")
    processed_img = preprocess_image(fake_img)
    print(f"Processed shape: {processed_img.shape}")
    print(f"Processed range: {np.min(processed_img)} to {np.max(processed_img)}")

    # Strategy 1: Raw [0-255]
    print("\nStrategy 1: Raw [0-255]")
    preds = model.predict(processed_img, verbose=0)
    result_index = int(np.argmax(preds))
    confidence = float(np.max(preds) * 100)
    plant_name = class_names.get(result_index, "Unknown Plant")
    print(f"Result: {plant_name} ({confidence:.2f}%)")

    # Strategy 2: Normalized [0-1]
    print("\nStrategy 2: Normalized [0-1]")
    preds2 = model.predict(processed_img / 255.0, verbose=0)
    result_index2 = int(np.argmax(preds2))
    confidence2 = float(np.max(preds2) * 100)
    plant_name2 = class_names.get(result_index2, "Unknown Plant")
    print(f"Result: {plant_name2} ({confidence2:.2f}%)")

    # Strategy 3: MobileNetV2 Preprocessing [-1, 1]
    print("\nStrategy 3: MobileNetV2 Preprocessing")
    preds3 = model.predict(preprocess_input(processed_img.copy()), verbose=0)
    result_index3 = int(np.argmax(preds3))
    confidence3 = float(np.max(preds3) * 100)
    plant_name3 = class_names.get(result_index3, "Unknown Plant")
    print(f"Result: {plant_name3} ({confidence3:.2f}%)")

if __name__ == "__main__":
    test_prediction()
