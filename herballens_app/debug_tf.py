import tensorflow as tf
print(f"tensorflow dir: {dir(tf)}")
try:
    print(f"version: {tf.__version__}")
except AttributeError:
    print("No __version__ attribute")

import keras
print(f"keras version: {keras.__version__}")
