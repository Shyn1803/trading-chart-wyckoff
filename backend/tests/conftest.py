import os

# Test không gọi nguồn volume bên ngoài.
os.environ["GOLD_VOLUME_URL"] = ""
