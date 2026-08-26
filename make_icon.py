# Converts the generated JPG icon to ICO format for the exe
from PIL import Image
import os

src = r"C:\Users\MSI\.gemini\antigravity\brain\27dc0673-f954-475c-b501-0668bab58a2f\securelink_icon_1787753110422.jpg"
dst = os.path.join(os.path.dirname(__file__), "assets", "icon.ico")

try:
    img = Image.open(src).convert("RGBA")
    img = img.resize((256, 256), Image.LANCZOS)
    img.save(dst, format="ICO", sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
    print(f"Icon saved to {dst}")
except Exception as e:
    print(f"Warning: could not save icon: {e}")
