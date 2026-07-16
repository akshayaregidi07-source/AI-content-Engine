import os
path = r"c:\THE AKKI FILES\TechVest AI\AI Content Generation\content_engine\app.py"
content = open(path, encoding="utf-8-sig").read()
open(path, "w", encoding="utf-8").write(content)
print("BOM removed from app.py")