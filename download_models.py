"""
MinerU 模型下载脚本
在服务器上运行：python download_models.py
"""

import os

MODEL_DIR = "/root/.magic-pdf/models"
os.makedirs(MODEL_DIR, exist_ok=True)

print("=" * 60)
print("MinerU 模型下载脚本")
print(f"模型保存目录: {MODEL_DIR}")
print("=" * 60)

# 优先使用 ModelScope（国内服务器速度快）
try:
    from modelscope import snapshot_download
    print("\n使用 ModelScope 下载（推荐，国内速度快）...\n")

    print("[1/2] 下载 PDF-Extract-Kit-1.0 模型包...")
    snapshot_download(
        model_id='OpenDataLab/PDF-Extract-Kit-1.0',
        cache_dir=MODEL_DIR,
        local_dir=f"{MODEL_DIR}/PDF-Extract-Kit-1.0"
    )
    print("  PDF-Extract-Kit-1.0 下载完成")

    print("\n[2/2] 下载 layoutreader 模型...")
    snapshot_download(
        model_id='ppaanngggg/layoutreader',
        cache_dir=MODEL_DIR,
        local_dir=f"{MODEL_DIR}/layoutreader"
    )
    print("  layoutreader 下载完成")

except ImportError:
    print("ModelScope 未安装，切换到 HuggingFace...\n")
    print("提示：在中国服务器上建议先安装 modelscope：pip install modelscope\n")

    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        print("正在安装 huggingface_hub...")
        os.system("pip install huggingface_hub")
        from huggingface_hub import snapshot_download

    print("[1/2] 下载 PDF-Extract-Kit-1.0 模型包...")
    snapshot_download(
        repo_id='opendatalab/PDF-Extract-Kit-1.0',
        local_dir=f"{MODEL_DIR}/PDF-Extract-Kit-1.0",
        local_dir_use_symlinks=False
    )
    print("  PDF-Extract-Kit-1.0 下载完成")

    print("\n[2/2] 下载 layoutreader 模型...")
    snapshot_download(
        repo_id='hantian/layoutreader',
        local_dir=f"{MODEL_DIR}/layoutreader",
        local_dir_use_symlinks=False
    )
    print("  layoutreader 下载完成")

print("\n" + "=" * 60)
print("所有模型下载完成！")
print(f"模型目录: {MODEL_DIR}")
print("=" * 60)

# 验证关键文件
import os
kit_dir = f"{MODEL_DIR}/PDF-Extract-Kit-1.0"
if os.path.exists(kit_dir):
    print(f"\n✅ PDF-Extract-Kit-1.0 目录存在")
    for item in os.listdir(kit_dir):
        print(f"   - {item}")
else:
    print(f"\n❌ 警告: {kit_dir} 不存在，请检查下载是否成功")
