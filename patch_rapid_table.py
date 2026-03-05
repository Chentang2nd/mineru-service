"""
Patch rapid_table/utils/utils.py
Fix: numpy.float32 object is not iterable in format_ocr_results
"""

import re

filepath = (
    "/root/autodl-tmp/MinerU/mineru_service/.venv/lib/python3.12/site-packages"
    "/rapid_table/utils/utils.py"
)

with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

print("=== Current content of format_ocr_results area ===")
# Find the function
func_pos = content.find("def format_ocr_results")
if func_pos == -1:
    print("ERROR: function not found!")
    exit(1)
print(content[func_pos:func_pos+500])
print("===")

if "np.float32" in content[func_pos:func_pos+500] or "__iter__" in content[func_pos:func_pos+500]:
    print("Already patched or different version, skipping.")
    exit(0)

# The fix: wrap the problematic line to handle scalar scores
# Replace:
#   rec_res = list(zip(ocr_results[1], ocr_results[2]))
# With a version that handles np.float32 scalar:
old = "rec_res = list(zip(ocr_results[1], ocr_results[2]))"
new = (
    "# Handle both columnar format and per-detection format\n"
    "    _texts = ocr_results[1] if (hasattr(ocr_results[1], '__iter__') and not isinstance(ocr_results[1], str)) else [ocr_results[1]]\n"
    "    _scores = ocr_results[2] if (hasattr(ocr_results[2], '__iter__') and not isinstance(ocr_results[2], str)) else [float(ocr_results[2])]\n"
    "    rec_res = list(zip(_texts, _scores))"
)

if old not in content:
    # Try without variable name difference
    # Maybe the variable is named ocr_result (singular)
    old = "rec_res = list(zip(ocr_result[1], ocr_result[2]))"
    new = (
        "# Handle both columnar format and per-detection format\n"
        "    _texts = ocr_result[1] if (hasattr(ocr_result[1], '__iter__') and not isinstance(ocr_result[1], str)) else [ocr_result[1]]\n"
        "    _scores = ocr_result[2] if (hasattr(ocr_result[2], '__iter__') and not isinstance(ocr_result[2], str)) else [float(ocr_result[2])]\n"
        "    rec_res = list(zip(_texts, _scores))"
    )

if old in content:
    content = content.replace(old, new, 1)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patch applied successfully!")
else:
    print("Target line not found. Showing full file for manual inspection:")
    print(content[:2000])
