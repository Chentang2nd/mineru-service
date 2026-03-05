"""
Patch rapid_table/utils/utils.py (second fix)
Fix: operands could not be broadcast together with shapes (4,) (2,)
in format_ocr_results - bboxes.ndim==2 case (polygon format)
"""

filepath = (
    "/root/autodl-tmp/MinerU/mineru_service/.venv/lib/python3.12/site-packages"
    "/rapid_table/utils/utils.py"
)

with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

print("=== Current bboxes area ===")
idx = content.find("bboxes = np.array")
print(content[idx:idx+200])
print("===")

old = (
    "    bboxes = np.array(ocr_results[0])\n"
    "    min_coords = bboxes[..., :2].min(axis=1)\n"
    "    max_coords = bboxes[..., :2].max(axis=1)"
)
new = (
    "    bboxes = np.array(ocr_results[0])\n"
    "    if bboxes.ndim == 2:\n"
    "        # Polygon format (num_corners, 2): single bounding box\n"
    "        min_coords = bboxes.min(axis=0)\n"
    "        max_coords = bboxes.max(axis=0)\n"
    "    else:\n"
    "        # Batch format (num_boxes, num_corners, 2)\n"
    "        min_coords = bboxes[..., :2].min(axis=1)\n"
    "        max_coords = bboxes[..., :2].max(axis=1)"
)

if old in content:
    content = content.replace(old, new, 1)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patch applied successfully!")
else:
    print("Pattern not found. Already patched or different version.")
    print("Showing full format_ocr_results function:")
    func_pos = content.find("def format_ocr_results")
    print(content[func_pos:func_pos+600])
