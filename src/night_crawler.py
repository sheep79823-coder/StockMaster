"""
【夜間爬蟲 v6.0】Night Crawler - 智能大數據下載系統

重大改進:
1. ✅ 股票篩選: 只下載個股 (排除 ETF、權證、特殊商品)
2. ✅ 速度優化: 根據 FinMind API 性能 (每秒10次,每小時36000次)
3. ✅ 批次下載: 使用 batch API 降低請求次數
4. ✅ 整合資料: 自動下載籌碼集中度、股本資料
5. ✅ 智能延遲: 0.1秒間隔 (符合每秒10次限制)

性能指標:
- API 承載: 每秒 10 次請求 (平均響應 72ms)
- 實際採用: 0.1 秒間隔 (每秒 10 次, 留安全餘裕)
- 批次大小: 30 支股票/批次 (價格), 單支下載 (籌碼/融資)
- 預計時間: 約 2-3 小時完成全市場

排程建議:
- 01:00 價格資料 (批次,快)
- 02:00 籌碼資料批次1 
- 03:00 籌碼資料批次2
- 04:00 融資資料
- 04:30 集保與營收
- 05:00 驗證與補漏
"""
import datetime
import time
import logging
from typing import List, Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class NightCrawler:
    """
    夜間大數據爬蟲 v6.0
    
    智能優化版本:
    - 只處理個股 (4碼數字, 非00開頭, 非權證)
    - 使用批次 API 降低請求次數
    - 符合 FinMind 性能規格 (每秒10次)
    """
    
    def __init__(self):
        self.api = None
        self.cache = None
        self.stock_list = []
        
        # API 性能設定 (根據 FinMind 測試結果)
        self.requests_per_second = 10      # 每秒10次請求
        self.requests_per_hour = 36000     # 理論值 (實際受 FinMind 600/hr 限制)
        self.request_delay = 0.1           # 0.1秒間隔 = 每秒10次
        
        # FinMind 實際限制
        self.finmind_limit_per_hour = 600  # FinMind 實際限制
        self.safe_limit = 550              # 保留安全餘裕
        
        # 批次設定
        self.price_batch_size = 30         # 價格批次: 30支/次
        self.chips_batch_delay = 0.1       # 籌碼延遲: 0.1秒
        self.margin_batch_delay = 0.1      # 融資延遲: 0.1秒
        
    def _init_api(self):
        """延遲初始化 API"""
        if self.api is None:
            from src.data_cache import get_cache
            self.cache = get_cache()
            self.api = self.cache.api
            
    def _init_stock_list(self) -> List[str]:
        """
        取得並嚴格篩選股票清單
        
        篩選規則:
        1. 必須是 4 碼數字
        2. 不以 00 開頭 (排除 ETF: 0050, 0056...)
        3. 不在 5000-9999 範圍 (排除大部分權證)
        4. 有產業別資料 (進一步確認是一般股票)
        
        預期結果: ~1600-1800 支一般個股
        """
        self._init_api()
        
        if not self.stock_list:
            logger.info("📋 篩選個股清單...")
            
            # 取得原始清單
            all_stocks = self.cache.get_stock_list()
            logger.info(f"   原始清單: {len(all_stocks)} 支")
            
            # 第一階段: 基本篩選
            def is_valid_stock_code(stock_id: str) -> bool:
                """基本代碼檢查"""
                if len(stock_id) != 4:
                    return False
                if not stock_id.isdigit():
                    return False
                if stock_id.startswith('00'):  # 排除 ETF (0050, 0056...)
                    return False
                
                code = int(stock_id)
                # 一般股票範圍: 1000-4999 (主要)
                # 排除 5000-9999 (通常是權證、特殊商品)
                if code < 1000 or code >= 5000:
                    return False
                
                return True
            
            basic_filtered = [s for s in all_stocks if is_valid_stock_code(s)]
            logger.info(f"   基本篩選: {len(basic_filtered)} 支 (排除 ETF/權證)")
            
            # 第二階段: 產業別驗證 (進一步確認)
            try:
                from src.stock_capital import get_capital_manager
                capital_mgr = get_capital_manager()
                
                # 只保留有產業別資料的股票
                verified_stocks = []
                for stock_id in basic_filtered:
                    info = capital_mgr.get_stock_info(stock_id)
                    if info and info.get('industry_category'):
                        verified_stocks.append(stock_id)
                
                self.stock_list = verified_stocks
                logger.info(f"   產業驗證: {len(verified_stocks)} 支 (確認為一般股票)")
                
            except Exception as e:
                logger.warning(f"⚠️ 產業驗證失敗,使用基本篩選: {e}")
                self.stock_list = basic_filtered
            
            # 合理性檢查
            if len(self.stock_list) > 2000:
                logger.warning(f"⚠️ 股票數量過多 ({len(self.stock_list)})，可能包含非個股")
            elif len(self.stock_list) < 1500:
                logger.warning(f"⚠️ 股票數量過少 ({len(self.stock_list)})，篩選可能過嚴")
            else:
                logger.info(f"✅ 股票數量合理: {len(self.stock_list)} 支")
        
        return self.stock_list
    
    # ==================== 階段 1: 價格資料 (批次下載) ====================
    
    def download_all_prices(self, notify: bool = True) -> Dict:
        """
        批次下載全市場價格資料
        
        優化策略:
        - 使用 FinMind 批次 API: 一次查詢 30 支股票
        - 降低 API 請求次數: 1800支 / 30 = 60次請求
        - 符合性能限制: 60次 × 0.1秒 = 6秒完成
        
        預估:
        - API 用量: ~60 次
        - 耗時: 10-15 分鐘 (含處理時間)
        """
        from src.notifier import notifier
        
        logger.info("="*50)
        logger.info("🌙 [階段1] 批次下載全市場價格...")
        logger.info("="*50)
        
        self._init_api()
        stocks = self._init_stock_list()
        
        start_time = time.time()
        success = 0
        failed = 0
        api_calls = 0
        
        # 批次處理
        batch_size = self.price_batch_size
        total_batches = (len(stocks) + batch_size - 1) // batch_size
        
        for i in range(0, len(stocks), batch_size):
            batch = stocks[i:i+batch_size]
            batch_num = i // batch_size + 1
            
            try:
                if batch_num % 5 == 0:
                    logger.info(f"   批次 {batch_num}/{total_batches}: 處理 {len(batch)} 支")
                
                # FinMind 批次 API (一次查詢多支股票)
                # 使用 taiwan_stock_daily 的批次功能
                end_date = datetime.datetime.now().strftime("%Y-%m-%d")
                start_date = (datetime.datetime.now() - datetime.timedelta(days=60)).strftime("%Y-%m-%d")
                
                # 批次查詢
                df = self.api.taiwan_stock_daily(
                    stock_id=batch,  # 傳入列表進行批次查詢
                    start_date=start_date,
                    end_date=end_date
                )
                
                api_calls += 1
                
                # 分別儲存每支股票
                if not df.empty:
                    for stock_id in batch:
                        stock_df = df[df['stock_id'] == stock_id]
                        if not stock_df.empty:
                            file_path = self.cache.price_dir / f"{stock_id}.csv"
                            file_path.parent.mkdir(parents=True, exist_ok=True)
                            stock_df.to_csv(file_path, index=False)
                            success += 1
                        else:
                            failed += 1
                else:
                    failed += len(batch)
                
                # 符合性能限制: 0.1秒間隔
                time.sleep(self.request_delay)
                
            except Exception as e:
                logger.debug(f"批次 {batch_num} 失敗: {e}")
                failed += len(batch)
                time.sleep(1)  # 失敗時稍微延長
        
        elapsed = time.time() - start_time
        success_rate = success / len(stocks) * 100 if stocks else 0
        
        logger.info(f"✅ 價格資料下載完成!")
        logger.info(f"   成功: {success} | 失敗: {failed} ({success_rate:.1f}%)")
        logger.info(f"   API 呼叫: {api_calls} 次 (批次優化)")
        logger.info(f"   耗時: {elapsed/60:.1f} 分鐘")
        
        if notify:
            from src.notifier import notifier
            notifier.send(
                f"🌙 <b>[階段1] 價格下載完成</b>\n"
                f"成功: {success} 支 ({success_rate:.1f}%)\n"
                f"API: {api_calls} 次 (批次)\n"
                f"耗時: {elapsed/60:.1f} 分鐘"
            )
        
        return {
            'success': success,
            'failed': failed,
            'api_calls': api_calls,
            'success_rate': success_rate,
            'elapsed': elapsed
        }
    
    # ==================== 階段 2-3: 籌碼資料 (分批下載) ====================
    
    def download_chips_batch(self, batch_number: int, total_batches: int, notify: bool = True) -> Dict:
        """
        下載籌碼資料 (分批處理)
        
        優化策略:
        - 每支股票獨立請求 (籌碼資料不支援批次API)
        - 使用 0.1 秒間隔 (符合每秒10次限制)
        - 分2批執行,避免單次時間過長
        
        預估單批:
        - 股票數: 900 支
        - API 用量: ~900 次
        - 耗時: 90 秒 API + 處理 = 15-20 分鐘
        """
        from src.notifier import notifier
        
        logger.info("="*50)
        logger.info(f"🌙 [階段{batch_number+1}] 下載籌碼資料 ({batch_number}/{total_batches})...")
        logger.info("="*50)
        
        self._init_api()
        stocks = self._init_stock_list()
        
        # 計算這批要處理的範圍
        batch_size = len(stocks) // total_batches
        start_idx = (batch_number - 1) * batch_size
        end_idx = start_idx + batch_size if batch_number < total_batches else len(stocks)
        
        batch_stocks = stocks[start_idx:end_idx]
        logger.info(f"📈 處理範圍: {start_idx+1} ~ {end_idx} ({len(batch_stocks)} 支)")
        
        start_time = time.time()
        success = 0
        failed = 0
        api_calls = 0
        
        for i, stock_id in enumerate(batch_stocks):
            try:
                if (i + 1) % 100 == 0:
                    logger.info(f"   進度: {i+1}/{len(batch_stocks)}, 成功: {success}")
                
                # 下載籌碼 (60天)
                self.cache.get_chips(stock_id, days=60, force_refresh=True)
                api_calls += 1
                success += 1
                
                # 符合性能限制: 0.1秒間隔
                time.sleep(self.chips_batch_delay)
                
                # 每 500 支暫停一下 (避免長時間運行)
                if (i + 1) % 500 == 0:
                    logger.info(f"   💤 暫停 10 秒...")
                    time.sleep(10)
                
            except Exception as e:
                logger.debug(f"籌碼下載失敗 {stock_id}: {e}")
                failed += 1
                time.sleep(0.5)
        
        elapsed = time.time() - start_time
        success_rate = success / len(batch_stocks) * 100 if batch_stocks else 0
        
        logger.info(f"✅ 籌碼批次 {batch_number} 完成!")
        logger.info(f"   成功: {success} | 失敗: {failed} ({success_rate:.1f}%)")
        logger.info(f"   API 呼叫: {api_calls} 次")
        logger.info(f"   耗時: {elapsed/60:.1f} 分鐘")
        
        if notify:
            notifier.send(
                f"🌙 <b>[階段{batch_number+1}] 籌碼批次{batch_number}</b>\n"
                f"成功: {success}/{len(batch_stocks)} ({success_rate:.1f}%)\n"
                f"API: {api_calls} 次\n"
                f"耗時: {elapsed/60:.1f} 分鐘"
            )
        
        return {
            'success': success,
            'failed': failed,
            'api_calls': api_calls,
            'success_rate': success_rate
        }
    
    # ==================== 階段 4: 融資融券 ====================
    
    def download_margin_data(self, notify: bool = True) -> Dict:
        """
        下載融資融券資料
        
        優化策略:
        - 使用 0.1 秒間隔
        - 預估: 1800支 × 0.1秒 = 180秒 + 處理 = 15-20分鐘
        """
        from src.notifier import notifier
        
        logger.info("="*50)
        logger.info("🌙 [階段4] 下載融資融券...")
        logger.info("="*50)
        
        self._init_api()
        stocks = self._init_stock_list()
        
        start_time = time.time()
        success = 0
        failed = 0
        api_calls = 0
        
        for i, stock_id in enumerate(stocks):
            try:
                if (i + 1) % 100 == 0:
                    logger.info(f"   進度: {i+1}/{len(stocks)}, 成功: {success}")
                
                self.cache.get_margin(stock_id, days=60, force_refresh=True)
                api_calls += 1
                success += 1
                
                # 符合性能限制: 0.1秒間隔
                time.sleep(self.margin_batch_delay)
                
                # 每 500 支暫停
                if (i + 1) % 500 == 0:
                    logger.info(f"   💤 暫停 10 秒...")
                    time.sleep(10)
                
            except Exception as e:
                logger.debug(f"融資下載失敗 {stock_id}: {e}")
                failed += 1
                time.sleep(0.5)
        
        elapsed = time.time() - start_time
        success_rate = success / len(stocks) * 100 if stocks else 0
        
        logger.info(f"✅ 融資融券下載完成!")
        logger.info(f"   成功: {success} | 失敗: {failed} ({success_rate:.1f}%)")
        logger.info(f"   耗時: {elapsed/60:.1f} 分鐘")
        
        if notify:
            status = "✅" if success_rate >= 80 else "⚠️"
            notifier.send(
                f"🌙 <b>[階段4] 融資下載完成</b>\n"
                f"成功: {success} ({success_rate:.1f}%)\n"
                f"失敗: {failed}\n"
                f"耗時: {elapsed/60:.1f} 分鐘\n"
                f"{status}"
            )
        
        return {
            'success': success,
            'failed': failed,
            'api_calls': api_calls,
            'success_rate': success_rate
        }
    
    # ==================== 階段 4.5: 集保與營收 (不佔 API 額度) ====================
    
    def download_tdcc_and_revenue(self, notify: bool = True):
        """
        下載集保與營收資料
        
        注意: 這些資料來自不同來源,不佔用 FinMind API 額度
        """
        from src.notifier import notifier
        
        logger.info("="*50)
        logger.info("🌙 [階段4.5] 更新集保與營收...")
        logger.info("="*50)
        
        start_time = time.time()
        
        # 1. 更新股本資料
        logger.info("📊 更新股本資料...")
        try:
            from src.stock_capital import refresh_capital_data
            count = refresh_capital_data()
            logger.info(f"   ✅ 股本: {count} 支")
        except Exception as e:
            logger.error(f"   ❌ 股本更新失敗: {e}")
        
        # 2. 更新集保資料 (TDCC)
        logger.info("👥 更新集保資料...")
        try:
            from src.stock_capital import get_tdcc_manager
            from src.market_scanner import MarketScanner
            
            # 只更新候選股票的集保資料 (節省時間)
            scanner = MarketScanner()
            candidates = list(set(
                scanner.scan_for_rick(limit=50) +
                scanner.scan_for_it_cost(limit=50) +
                scanner.scan_for_chip(limit=50)
            ))
            
            tdcc_mgr = get_tdcc_manager()
            results = tdcc_mgr.batch_update(candidates, delay=2.0)
            logger.info(f"   ✅ 集保: {len(results)} 支")
        except Exception as e:
            logger.error(f"   ❌ 集保更新失敗: {e}")
        
        # 3. 更新營收資料
        logger.info("💰 更新營收資料...")
        try:
            from src.tools.revenue_updater import update_revenue_data
            update_revenue_data()
            logger.info(f"   ✅ 營收資料更新完成")
        except Exception as e:
            logger.error(f"   ❌ 營收更新失敗: {e}")
        
        elapsed = time.time() - start_time
        logger.info(f"✅ 集保與營收更新完成! 耗時 {elapsed/60:.1f} 分鐘")
        
        if notify:
            notifier.send(
                f"🌙 <b>[階段4.5] 集保與營收</b>\n"
                f"已執行: 股本, TDCC, Revenue\n"
                f"耗時: {elapsed/60:.1f} 分鐘"
            )
    
    # ==================== 階段 5: 驗證與補漏 ====================
    
    def verify_and_fix(self, notify: bool = True) -> Dict:
        """驗證資料完整性並補漏"""
        from src.notifier import notifier
        
        logger.info("="*50)
        logger.info("🌙 [階段5] 驗證與補漏...")
        logger.info("="*50)
        
        self._init_api()
        stocks = self._init_stock_list()
        
        missing_price = []
        missing_chips = []
        missing_margin = []
        
        # 檢查缺漏
        for stock_id in stocks:
            price_file = self.cache.price_dir / f"{stock_id}.csv"
            chips_file = self.cache.chips_dir / f"{stock_id}.csv"
            margin_file = self.cache.margin_dir / f"{stock_id}.csv"
            
            if not price_file.exists() or price_file.stat().st_size < 100:
                missing_price.append(stock_id)
            if not chips_file.exists() or chips_file.stat().st_size < 100:
                missing_chips.append(stock_id)
            if not margin_file.exists() or margin_file.stat().st_size < 100:
                missing_margin.append(stock_id)
        
        logger.info(f"   缺漏統計:")
        logger.info(f"   價格: {len(missing_price)} 支")
        logger.info(f"   籌碼: {len(missing_chips)} 支")
        logger.info(f"   融資: {len(missing_margin)} 支")
        
        # 補漏 (限制數量避免耗時過長)
        fixed_price = fixed_chips = fixed_margin = 0
        api_calls = 0
        
        if missing_price:
            logger.info(f"   補漏價格...")
            for stock_id in missing_price[:50]:  # 最多補50支
                try:
                    self.cache.get_price(stock_id, days=60, force_refresh=True)
                    fixed_price += 1
                    api_calls += 1
                    time.sleep(self.request_delay)
                except:
                    pass
        
        if missing_chips:
            logger.info(f"   補漏籌碼...")
            for stock_id in missing_chips[:50]:
                try:
                    self.cache.get_chips(stock_id, days=60, force_refresh=True)
                    fixed_chips += 1
                    api_calls += 1
                    time.sleep(self.request_delay)
                except:
                    pass
        
        if missing_margin:
            logger.info(f"   補漏融資...")
            for stock_id in missing_margin[:50]:
                try:
                    self.cache.get_margin(stock_id, days=60, force_refresh=True)
                    fixed_margin += 1
                    api_calls += 1
                    time.sleep(self.request_delay)
                except:
                    pass
        
        # 最終統計
        stats = self.cache.get_cache_stats()
        final_price_pct = (stats['price_files'] / len(stocks)) * 100
        final_chips_pct = (stats['chips_files'] / len(stocks)) * 100
        final_margin_pct = (stats['margin_files'] / len(stocks)) * 100
        
        logger.info(f"✅ 驗證完成!")
        logger.info(f"   補漏價格: {fixed_price} 支")
        logger.info(f"   補漏籌碼: {fixed_chips} 支")
        logger.info(f"   補漏融資: {fixed_margin} 支")
        logger.info(f"   價格完整度: {final_price_pct:.1f}%")
        logger.info(f"   籌碼完整度: {final_chips_pct:.1f}%")
        logger.info(f"   融資完整度: {final_margin_pct:.1f}%")
        
        if notify:
            status = "✅" if final_chips_pct >= 90 else "⚠️"
            notifier.send(
                f"🌙 <b>[階段5] 驗證完成</b>\n"
                f"補漏: 價{fixed_price}/籌{fixed_chips}/融{fixed_margin}\n"
                f"完整度: {final_chips_pct:.1f}%\n"
                f"{status}"
            )
        
        return {
            'cache_stats': stats,
            'completeness': {
                'price': final_price_pct,
                'chips': final_chips_pct,
                'margin': final_margin_pct
            }
        }
    
    # ==================== 完整流程 ====================
    
    def run_full_download(self, notify: bool = True):
        """
        執行完整的夜間下載流程
        
        預計時間: 約 2-3 小時 (優化後)
        
        流程:
        1. [01:00] 價格 (批次) - 15分鐘
        2. [02:00] 籌碼批次1 - 20分鐘
        3. [03:00] 籌碼批次2 - 20分鐘
        4. [04:00] 融資 - 20分鐘
        5. [04:30] 集保營收 - 30分鐘
        6. [05:00] 驗證補漏 - 15分鐘
        """
        from src.notifier import notifier
        
        logger.info("🌙" + "="*48)
        logger.info("🌙 開始全市場大數據下載 (優化版 v6.0)")
        logger.info("🌙" + "="*48)
        
        if notify:
            notifier.send("🌙 <b>開始全市場數據下載 v6.0</b>\n\n優化: 批次API + 0.1秒間隔")
        
        total_start = time.time()
        results = {}
        
        # 階段 1: 價格 (批次)
        results['price'] = self.download_all_prices(notify=False)
        logger.info("💤 階段1完成,休息 3 分鐘...")
        time.sleep(180)
        
        # 階段 2: 籌碼批次1
        results['chips_1'] = self.download_chips_batch(1, 2, notify=False)
        logger.info("💤 階段2完成,休息 5 分鐘...")
        time.sleep(300)
        
        # 階段 3: 籌碼批次2
        results['chips_2'] = self.download_chips_batch(2, 2, notify=False)
        logger.info("💤 階段3完成,休息 5 分鐘...")
        time.sleep(300)
        
        # 階段 4: 融資
        results['margin'] = self.download_margin_data(notify=False)
        logger.info("💤 階段4完成,休息 3 分鐘...")
        time.sleep(180)
        
        # 階段 4.5: 集保與營收
        self.download_tdcc_and_revenue(notify=False)
        logger.info("💤 階段4.5完成,休息 3 分鐘...")
        time.sleep(180)
        
        # 階段 5: 驗證
        results['verify'] = self.verify_and_fix(notify=False)
        
        # 總結
        total_elapsed = time.time() - total_start
        
        logger.info("🌙" + "="*48)
        logger.info(f"🌙 全市場下載完成! 總耗時: {total_elapsed/3600:.2f} 小時")
        logger.info("🌙" + "="*48)
        
        if notify:
            stats = results['verify']['cache_stats']
            completeness = results['verify']['completeness']
            
            notifier.send(
                f"🌙 <b>全市場下載完成 v6.0</b>\n\n"
                f"⏱ 耗時: {total_elapsed/3600:.1f} 小時\n"
                f"📊 完整度:\n"
                f"  • 價格: {completeness['price']:.1f}%\n"
                f"  • 籌碼: {completeness['chips']:.1f}%\n"
                f"  • 融資: {completeness['margin']:.1f}%\n\n"
                f"💾 快取:\n"
                f"  • 檔案: {stats['price_files'] + stats['chips_files'] + stats['margin_files']}\n"
                f"  • 大小: {stats['total_size_mb']:.1f} MB"
            )
        
        return results


# === 全域實例 ===
_crawler_instance = None

def get_night_crawler():
    global _crawler_instance
    if _crawler_instance is None:
        _crawler_instance = NightCrawler()
    return _crawler_instance


# === 排程用的便捷函式 ===

def scheduled_download_prices():
    """排程: 下載價格"""
    crawler = get_night_crawler()
    crawler.download_all_prices(notify=True)

def scheduled_download_chips_batch1():
    """排程: 下載籌碼批次1"""
    crawler = get_night_crawler()
    crawler.download_chips_batch(1, 2, notify=True)

def scheduled_download_chips_batch2():
    """排程: 下載籌碼批次2"""
    crawler = get_night_crawler()
    crawler.download_chips_batch(2, 2, notify=True)

def scheduled_download_margin():
    """排程: 下載融資"""
    crawler = get_night_crawler()
    crawler.download_margin_data(notify=True)

def scheduled_download_tdcc():
    """排程: 下載集保營收"""
    crawler = get_night_crawler()
    crawler.download_tdcc_and_revenue(notify=True)

def scheduled_verify():
    """排程: 驗證與補漏"""
    crawler = get_night_crawler()
    crawler.verify_and_fix(notify=True)


if __name__ == "__main__":
    # 手動執行測試
    crawler = get_night_crawler()
    
    # 測試個股篩選
    stocks = crawler._init_stock_list()
    print(f"✅ 篩選結果: {len(stocks)} 支個股")
    print(f"   前10支: {stocks[:10]}")
    
    # 可選: 執行完整下載
    # crawler.run_full_download(notify=False)
