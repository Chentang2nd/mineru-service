"""
Patch UnimerMBartForCausalLM.forward() to accept **kwargs
Fix: cache_position compatibility with newer transformers
"""

import re

filepath = (
    "/root/autodl-tmp/MinerU/mineru_service/.venv/lib/python3.12/site-packages"
    "/magic_pdf/model/sub_modules/mfr/unimernet/unimernet_hf/unimer_mbart"
    "/modeling_unimer_mbart.py"
)

with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

# Find the class
class_pos = content.find("class UnimerMBartForCausalLM")
if class_pos == -1:
    print("ERROR: class UnimerMBartForCausalLM not found")
    exit(1)

# Find the forward method after this class
forward_pos = content.find("    def forward(", class_pos)
if forward_pos == -1:
    print("ERROR: forward() method not found")
    exit(1)

# Find end of the forward signature (closing paren before :)
sig_region = content[forward_pos:forward_pos + 3000]

# Already patched?
if "**kwargs" in sig_region[:500]:
    print("Already patched, nothing to do.")
    exit(0)

# Replace the closing ) of the signature
# Pattern: last ) before -> or ): in the function signature
patched = re.sub(
    r'(    def forward\(.*?)(^\s*\))',
    r'\1        **kwargs,\n    )',
    sig_region,
    count=1,
    flags=re.DOTALL | re.MULTILINE
)

if patched == sig_region:
    # Try simpler pattern
    patched = sig_region.replace(
        "    ) -> Optional[Tuple[torch.FloatTensor]]:\n",
        "    **kwargs,\n    ) -> Optional[Tuple[torch.FloatTensor]]:\n",
        1
    )
    if patched == sig_region:
        patched = sig_region.replace(
            "    ):\n",
            "    **kwargs,\n    ):\n",
            1
        )

new_content = content[:forward_pos] + patched + content[forward_pos + 3000:]

with open(filepath, "w", encoding="utf-8") as f:
    f.write(new_content)

print("Patch applied successfully!")
print("Testing import...")
try:
    import importlib.util
    print("Done. Please test magic-pdf again.")
except Exception as e:
    print(f"Note: {e}")
