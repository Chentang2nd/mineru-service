"""
Patch magic_pdf rapid_table.py
Fix: 'RapidTableOutput' object has no attribute 'pred_html'
     correct attribute is 'pred_htmls' (plural)
"""

filepath = (
    "/root/autodl-tmp/MinerU/mineru_service/.venv/lib/python3.12/site-packages"
    "/magic_pdf/model/sub_modules/table/rapidtable/rapid_table.py"
)

with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

old = "html_code = table_results.pred_html\n"
new = "html_code = table_results.pred_htmls[0] if isinstance(table_results.pred_htmls, list) else table_results.pred_htmls\n"

if old in content:
    content = content.replace(old, new, 1)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patch applied successfully!")
else:
    print("Pattern not found. Showing pred_html area:")
    idx = content.find("pred_html")
    print(repr(content[max(0, idx-50):idx+100]))
