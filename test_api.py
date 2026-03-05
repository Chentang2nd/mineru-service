"""
MinerU API 测试脚本
用于验证服务是否正常工作
"""

import requests
import sys
from pathlib import Path


def test_health(base_url: str):
    """测试健康检查"""
    print("=" * 60)
    print("1. 测试健康检查...")
    print("=" * 60)

    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        response.raise_for_status()

        data = response.json()
        print(f"✅ 服务状态: {data['status']}")
        print(f"   GPU 可用: {data['gpu_available']}")
        print(f"   GPU 型号: {data['gpu_name']}")
        print(f"   服务版本: {data['version']}")
        print(f"   运行时间: {data['uptime']:.2f} 秒")
        return True

    except Exception as e:
        print(f"❌ 健康检查失败: {e}")
        return False


def test_parse(base_url: str, pdf_path: str):
    """测试 PDF 解析"""
    print("\n" + "=" * 60)
    print("2. 测试 PDF 解析...")
    print("=" * 60)

    if not Path(pdf_path).exists():
        print(f"❌ 文件不存在: {pdf_path}")
        return False

    try:
        with open(pdf_path, "rb") as f:
            files = {"file": (Path(pdf_path).name, f, "application/pdf")}
            data = {
                "extract_tables": "true",
                "extract_formulas": "true",
                "extract_images": "false",
                "language": "auto"
            }

            print(f"上传文件: {pdf_path}")
            print("解析中，请稍候...")

            response = requests.post(
                f"{base_url}/api/v1/parse",
                files=files,
                data=data,
                timeout=300
            )

            response.raise_for_status()

        result = response.json()

        if result.get("success"):
            print("✅ 解析成功!")
            print(f"   文件名: {result['file_name']}")
            print(f"   总页数: {result['metadata']['total_pages']}")
            print(f"   表格数: {result['metadata']['tables_count']}")
            print(f"   公式数: {result['metadata']['formulas_count']}")
            print(f"   处理时间: {result['metadata']['processing_time']:.2f} 秒")
            print(f"\n   Markdown 内容长度: {len(result['markdown_content'])} 字符")

            # 显示前 500 字符
            preview = result['markdown_content'][:500]
            print(f"\n   内容预览:\n{preview}...")

            return True
        else:
            print(f"❌ 解析失败: {result.get('error', 'Unknown error')}")
            return False

    except requests.exceptions.Timeout:
        print("❌ 请求超时（超过 5 分钟）")
        return False
    except Exception as e:
        print(f"❌ 解析失败: {e}")
        return False


def test_metrics(base_url: str):
    """测试监控指标"""
    print("\n" + "=" * 60)
    print("3. 测试监控指标...")
    print("=" * 60)

    try:
        response = requests.get(f"{base_url}/metrics", timeout=5)
        response.raise_for_status()

        metrics = response.json()
        print("✅ 监控指标:")
        print(f"   GPU 可用: {metrics['gpu_available']}")
        if metrics['gpu_available']:
            print(f"   GPU 使用率: {metrics['gpu_utilization']}%")
            print(f"   GPU 内存使用: {metrics['gpu_memory_used']} MB / {metrics['gpu_memory_total']} MB")
        print(f"   已处理文件: {metrics['total_files_processed']}")
        print(f"   已处理页数: {metrics['total_pages_processed']}")
        return True

    except Exception as e:
        print(f"❌ 获取监控指标失败: {e}")
        return False


def main():
    """主函数"""
    # 默认配置
    base_url = "http://localhost:8000"
    pdf_path = None

    # 解析命令行参数
    if len(sys.argv) > 1:
        base_url = sys.argv[1]
    if len(sys.argv) > 2:
        pdf_path = sys.argv[2]

    print("\n🔬 MinerU Service API 测试")
    print(f"服务地址: {base_url}\n")

    # 测试 1: 健康检查
    health_ok = test_health(base_url)

    if not health_ok:
        print("\n❌ 服务不可用，请检查服务是否已启动")
        sys.exit(1)

    # 测试 2: PDF 解析（如果提供了测试文件）
    parse_ok = True
    if pdf_path:
        parse_ok = test_parse(base_url, pdf_path)
    else:
        print("\n⚠️  跳过 PDF 解析测试（未提供测试文件）")
        print("   提示: python test_api.py <base_url> <pdf_path>")

    # 测试 3: 监控指标
    metrics_ok = test_metrics(base_url)

    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    print(f"健康检查: {'✅ 通过' if health_ok else '❌ 失败'}")
    if pdf_path:
        print(f"PDF 解析:  {'✅ 通过' if parse_ok else '❌ 失败'}")
    print(f"监控指标: {'✅ 通过' if metrics_ok else '❌ 失败'}")

    if health_ok and parse_ok and metrics_ok:
        print("\n🎉 所有测试通过！服务运行正常")
        sys.exit(0)
    else:
        print("\n⚠️  部分测试失败，请检查日志")
        sys.exit(1)


if __name__ == "__main__":
    main()
