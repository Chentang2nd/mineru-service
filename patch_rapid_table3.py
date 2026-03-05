"""
Patch rapid_table/utils/utils.py (third fix)
Fix: invalid index to scalar variable in filter_ocr_result
dt_boxes must be shape (N, 4) not (4,) for iteration to work
"""

filepath = (
    "/root/autodl-tmp/MinerU/mineru_service/.venv/lib/python3.12/site-packages"
    "/rapid_table/utils/utils.py"
)

with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

print("=== Current bboxes area ===")
idx = content.find("bboxes = np.array")
print(content[idx:idx+400])
print("===")

old = (
    "        min_coords = bboxes.min(axis=0)\n"
    "        max_coords = bboxes.max(axis=0)"
)
new = (
    "        min_coords = bboxes.min(axis=0).reshape(1, -1)\n"
    "        max_coords = bboxes.max(axis=0).reshape(1, -1)"
)

if old in content:
    content = content.replace(old, new, 1)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patch applied successfully!")
else:
    print("Pattern not found. Showing full format_ocr_results function:")
    func_pos = content.find("def format_ocr_results")
    print(content[func_pos:func_pos+700])
