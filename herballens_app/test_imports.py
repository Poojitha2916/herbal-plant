
print("Starting import test...")
try:
    import tensorflow as tf
    print(f"TensorFlow version: {tf.__version__}")
    import keras
    print(f"Keras version: {keras.__version__}")
    print("All imports successful!")
except Exception as e:
    print(f"Import Error: {e}")
    import traceback
    traceback.print_exc()
