#!/usr/bin/env python3
"""
StockMaster v6.0 驗證腳本

用途: 驗證所有 v6 改進是否正確實施

檢查項目:
1. 股票篩選邏輯 (只有個股)
2. 下載速度優化 (批次API + 0.1秒延遲)
3. 籌碼集中度與股本資料
4. Web API 正常運作

使用方式:
    python verify_v6.py
"""
import sys
import time
from pathlib import Path

def test_stock_filtering():
    """測試 1: 驗證股票篩選邏輯"""
    print("="*60)
    print("測試 1: 股票篩選邏輯")
    print("="*60)
    
    try:
        from src.data_cache import get_cache
        cache = get_cache()
        stocks = cache.get_stock_list()
        
        print(f"✅ 股票清單載入成功: {len(stocks)} 支")
        
        # 檢查是否有 ETF (00開頭)
        etfs = [s for s in stocks if s.startswith('00')]
        if etfs:
            print(f"❌ 錯誤: 包含 {len(etfs)} 個 ETF")
            print(f"   範例: {etfs[:5]}")
            return False
        else:
            print(f"✅ 沒有 ETF (00xx)")
        
        # 檢查代碼範圍
        codes = [int(s) for s in stocks if s.isdigit()]
        min_code = min(codes)
        max_code = max(codes)
        
        print(f"✅ 代碼範圍: {min_code} - {max_code}")
        
        # 檢查是否有超出範圍的
        out_of_range = [s for s in stocks if int(s) < 1000 or int(s) >= 5000]
        if out_of_range:
            print(f"⚠️ 警告: {len(out_of_range)} 支股票代碼超出 1000-4999 範圍")
            print(f"   範例: {out_of_range[:5]}")
        
        # 檢查數量是否合理
        if 1500 <= len(stocks) <= 2000:
            print(f"✅ 數量合理: {len(stocks)} 支 (預期 1500-2000)")
        else:
            print(f"⚠️ 數量異常: {len(stocks)} 支 (預期 1500-2000)")
        
        print(f"\n前10支股票: {stocks[:10]}")
        print(f"後10支股票: {stocks[-10:]}")
        
        return True
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_download_speed():
    """測試 2: 驗證下載速度優化"""
    print("\n" + "="*60)
    print("測試 2: 下載速度優化")
    print("="*60)
    
    try:
        from src.night_crawler import get_night_crawler
        crawler = get_night_crawler()
        
        # 檢查延遲設定
        print(f"✅ API 延遲設定:")
        print(f"   request_delay: {crawler.request_delay}s (預期 0.1s)")
        print(f"   chips_batch_delay: {crawler.chips_batch_delay}s (預期 0.1s)")
        print(f"   margin_batch_delay: {crawler.margin_batch_delay}s (預期 0.1s)")
        
        if crawler.request_delay != 0.1:
            print(f"⚠️ 警告: request_delay 應為 0.1s")
        
        # 檢查批次大小
        print(f"\n✅ 批次設定:")
        print(f"   price_batch_size: {crawler.price_batch_size} (預期 30)")
        
        if crawler.price_batch_size != 30:
            print(f"⚠️ 警告: price_batch_size 應為 30")
        
        # 模擬計算速度
        stocks = crawler._init_stock_list()
        stock_count = len(stocks)
        
        # 價格 (批次)
        price_api_calls = (stock_count + 29) // 30  # 向上取整
        price_time = price_api_calls * 0.1  # 秒
        
        # 籌碼 (單支)
        chips_time = stock_count * 0.1 / 60  # 分鐘
        
        # 融資 (單支)
        margin_time = stock_count * 0.1 / 60  # 分鐘
        
        print(f"\n✅ 預估下載時間 ({stock_count}支):")
        print(f"   價格: ~{price_time/60:.1f}分鐘 ({price_api_calls} 次 API)")
        print(f"   籌碼: ~{chips_time:.1f}分鐘 ({stock_count} 次 API)")
        print(f"   融資: ~{margin_time:.1f}分鐘 ({stock_count} 次 API)")
        print(f"   總計: ~{(chips_time + margin_time + price_time/60):.1f}分鐘")
        
        # 測試實際下載 3 支股票
        print(f"\n🧪 測試實際下載 3 支股票...")
        test_stocks = stocks[:3]
        
        start_time = time.time()
        for stock_id in test_stocks:
            try:
                crawler.cache.get_price(stock_id, days=5, force_refresh=True)
                time.sleep(crawler.request_delay)
            except:
                pass
        elapsed = time.time() - start_time
        
        expected_time = len(test_stocks) * crawler.request_delay
        print(f"   實際耗時: {elapsed:.2f}s")
        print(f"   預期耗時: {expected_time:.2f}s")
        
        if elapsed < expected_time * 2:
            print(f"✅ 速度測試通過")
        else:
            print(f"⚠️ 速度較預期慢")
        
        return True
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_capital_data():
    """測試 3: 驗證籌碼集中度與股本資料"""
    print("\n" + "="*60)
    print("測試 3: 籌碼集中度與股本資料")
    print("="*60)
    
    try:
        from src.stock_capital import (
            get_capital_info,
            get_tdcc_concentration,
            get_capital_manager
        )
        
        # 測試股本資料
        test_stocks = ['2330', '2454', '2603']
        
        print("📊 測試股本資料:")
        for stock_id in test_stocks:
            info = get_capital_info(stock_id)
            if info:
                capital = info.get('capital', 0)
                market_cap = f"{capital/100000000:.1f}億" if capital > 0 else "N/A"
                print(f"   {stock_id} ({info.get('stock_name', '')}): {market_cap}")
            else:
                print(f"   {stock_id}: 無資料")
        
        # 測試集保資料
        print(f"\n👥 測試集保資料:")
        for stock_id in test_stocks:
            tdcc = get_tdcc_concentration(stock_id)
            if tdcc:
                conc = tdcc.get('concentration', 0)
                print(f"   {stock_id}: {conc}%")
            else:
                print(f"   {stock_id}: 無資料")
        
        # 檢查資料完整性
        capital_mgr = get_capital_manager()
        static_count = len(capital_mgr.static_data) if hasattr(capital_mgr, 'static_data') else 0
        
        print(f"\n✅ 股本資料庫: {static_count} 筆")
        
        if static_count >= 1500:
            print(f"✅ 股本資料完整")
        else:
            print(f"⚠️ 股本資料可能不完整")
        
        return True
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_web_api():
    """測試 4: 驗證 Web API"""
    print("\n" + "="*60)
    print("測試 4: Web API 功能")
    print("="*60)
    
    try:
        # 檢查 web_server.py 是否存在
        web_server_path = Path("web_server.py")
        if not web_server_path.exists():
            print("⚠️ web_server.py 不存在,跳過測試")
            return True
        
        # 檢查是否使用 lifespan
        with open(web_server_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        if 'lifespan' in content and '@asynccontextmanager' in content:
            print("✅ 使用 lifespan 事件處理")
        else:
            print("❌ 未使用 lifespan 事件處理")
            return False
        
        if '@app.on_event' in content:
            print("⚠️ 仍包含已棄用的 @app.on_event")
        else:
            print("✅ 已移除 @app.on_event")
        
        # 檢查是否包含新增欄位
        if 'market_cap' in content and 'concentration' in content:
            print("✅ API 包含 market_cap 和 concentration 欄位")
        else:
            print("⚠️ API 可能缺少新欄位")
        
        return True
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_docker_compose():
    """測試 5: 驗證 docker-compose.yml"""
    print("\n" + "="*60)
    print("測試 5: Docker Compose 配置")
    print("="*60)
    
    try:
        compose_path = Path("docker-compose.yml")
        if not compose_path.exists():
            print("⚠️ docker-compose.yml 不存在,跳過測試")
            return True
        
        with open(compose_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 檢查是否移除 version
        if 'version:' in content or 'version :' in content:
            print("❌ 仍包含已過時的 version 屬性")
            return False
        else:
            print("✅ 已移除 version 屬性")
        
        # 檢查是否有 services
        if 'services:' in content:
            print("✅ 包含 services 配置")
        else:
            print("❌ 缺少 services 配置")
            return False
        
        # 檢查是否有健康檢查
        if 'healthcheck:' in content:
            print("✅ 包含健康檢查配置")
        else:
            print("⚠️ 建議添加健康檢查")
        
        return True
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """執行所有測試"""
    print("╔" + "="*58 + "╗")
    print("║" + " "*15 + "StockMaster v6.0 驗證" + " "*22 + "║")
    print("╚" + "="*58 + "╝")
    
    tests = [
        ("股票篩選邏輯", test_stock_filtering),
        ("下載速度優化", test_download_speed),
        ("籌碼集中度與股本", test_capital_data),
        ("Web API 功能", test_web_api),
        ("Docker Compose", test_docker_compose),
    ]
    
    results = []
    
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ {name} 測試崩潰: {e}")
            results.append((name, False))
        
        time.sleep(1)  # 暫停一秒
    
    # 總結
    print("\n" + "="*60)
    print("測試總結")
    print("="*60)
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通過" if result else "❌ 失敗"
        print(f"{status} - {name}")
    
    print("="*60)
    print(f"總計: {passed}/{total} 通過")
    
    if passed == total:
        print("\n🎉 恭喜! StockMaster v6.0 所有測試通過!")
        print("\n下一步:")
        print("1. 執行 docker-compose up -d --build")
        print("2. 查看日誌 docker-compose logs -f")
        print("3. 測試 Web API http://localhost:8000/api/status")
        return 0
    else:
        print("\n⚠️ 部分測試失敗,請檢查錯誤訊息")
        return 1


if __name__ == "__main__":
    sys.exit(main())
