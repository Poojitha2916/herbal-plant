try:
    import tensorflow as tf
    print(f"TF Version: {tf.__version__}")
    import keras
    print(f"Keras Version: {keras.__version__}")
    print("SUCCESS: Both loaded")
except Exception as e:
    print(f"FAILED: {e}")
