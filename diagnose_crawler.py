#!/usr/bin/env python3
"""
診斷 NightCrawler 類別的方法

用途: 查看 NightCrawler 有哪些可用的方法
"""
import sys
import os

# 修正 import 路徑
sys.path.insert(0, '/app')
sys.path.insert(0, '/app/src')

print("="*60)
print("NightCrawler 方法診斷")
print("="*60)

try:
    # 嘗試多種 import 方式
    print("\n1. 嘗試 import night_crawler...")
    
    try:
        from src.night_crawler import NightCrawler, get_night_crawler
        print("   ✅ 從 src.night_crawler import 成功")
    except:
        try:
            from night_crawler import NightCrawler, get_night_crawler
            print("   ✅ 從 night_crawler import 成功")
        except Exception as e:
            print(f"   ❌ Import 失敗: {e}")
            sys.exit(1)
    
    # 2. 取得實例
    print("\n2. 創建 NightCrawler 實例...")
    try:
        crawler = get_night_crawler()
        print("   ✅ 實例創建成功")
    except Exception as e:
        print(f"   ❌ 創建失敗: {e}")
        crawler = NightCrawler()
        print("   ⚠️  使用直接初始化")
    
    # 3. 列出所有方法
    print("\n3. 可用的方法:")
    print("-" * 60)
    
    all_methods = [m for m in dir(crawler) if not m.startswith('_')]
    
    # 分類方法
    download_methods = []
    update_methods = []
    run_methods = []
    other_methods = []
    
    for method in all_methods:
        if 'download' in method.lower():
            download_methods.append(method)
        elif 'update' in method.lower():
            update_methods.append(method)
        elif 'run' in method.lower():
            run_methods.append(method)
        elif callable(getattr(crawler, method)):
            other_methods.append(method)
    
    if download_methods:
        print("\n📥 下載相關方法:")
        for m in download_methods:
            print(f"   - {m}")
    
    if update_methods:
        print("\n🔄 更新相關方法:")
        for m in update_methods:
            print(f"   - {m}")
    
    if run_methods:
        print("\n🚀 執行相關方法:")
        for m in run_methods:
            print(f"   - {m}")
    
    if other_methods:
        print("\n🔧 其他方法:")
        for m in other_methods[:10]:  # 只顯示前 10 個
            print(f"   - {m}")
    
    # 4. 檢查常見的方法
    print("\n4. 檢查常見方法:")
    print("-" * 60)
    
    common_methods = [
        'download_price_data',
        'download_chips_data', 
        'download_margin_data',
        'download_revenue_data',
        'update_price',
        'update_chips',
        'update_margin',
        'update_revenue',
        'run_full_update',
        'run_night_update',
        'night_download',
        'full_download',
    ]
    
    for method in common_methods:
        if hasattr(crawler, method):
            print(f"   ✅ {method}")
        else:
            print(f"   ❌ {method}")
    
    # 5. 查看方法簽名
    print("\n5. 關鍵方法的簽名:")
    print("-" * 60)
    
    import inspect
    
    for method_name in all_methods:
        if any(keyword in method_name.lower() for keyword in ['download', 'update', 'run']):
            if callable(getattr(crawler, method_name)):
                try:
                    sig = inspect.signature(getattr(crawler, method_name))
                    print(f"   {method_name}{sig}")
                except:
                    print(f"   {method_name}(...)")
    
    print("\n" + "="*60)
    print("診斷完成!")
    print("="*60)

except Exception as e:
    print(f"\n❌ 診斷失敗: {e}")
    import traceback
    traceback.print_exc()
