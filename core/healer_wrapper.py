import time
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError
from db.database_manager import BaselineDB
import inspect
from core.git_patcher import AutoPatcher
from core.telemetry import MetricsLogger

class SelfHealingDriver:
    def __init__(self, page: Page, db: BaselineDB):
        self.page = page
        self.db = db
        self.logger = MetricsLogger()  # Initialize the logger

    def _extract_dom_metadata(self, selector: str) -> dict:
        """Executes lightweight JS to grab AST data for the baseline."""
        js_script = """(selector) => {
            const el = document.querySelector(selector);
            if (!el) return null;
            const rect = el.getBoundingClientRect();
            
            // Calculate AST depth (distance to document root)
            let depth = 0;
            let curr = el;
            while (curr.parentNode) { 
                depth++; 
                curr = curr.parentNode; 
            }
            
            return {
                tag: el.tagName.toLowerCase(),
                text: (el.innerText || el.textContent).trim().substring(0, 100),
                x: rect.x,
                y: rect.y,
                width: rect.width,
                height: rect.height,
                depth: depth
            };
        }"""
        return self.page.evaluate(js_script, selector)

    def click(self, locator_id: str, selector: str, timeout: int = 3000, **kwargs):
        """Wrapped click method handling baseline generation and fault interception."""
        try:
            # Attempt the standard Playwright click
            start_time = time.perf_counter()
            self.page.locator(selector).click(timeout=timeout, **kwargs)
            
            # STEP 1: If successful, extract and save baseline metadata
            metadata = self._extract_dom_metadata(selector)
            if metadata:
                self.db.save_baseline(locator_id, self.page.url, metadata)
                
            print(f"[SUCCESS] Interacted with '{locator_id}'. Baseline updated.")

        except PlaywrightTimeoutError:
            # STEP 2: Interception Phase
            print(f"[WARN] Timeout intercepted for '{locator_id}'. Triggering Self-Healing Pipeline...")
            
            # Fetch baseline data to prepare for Step 3 & 4
            baseline_data = self.db.get_baseline(locator_id)
            if not baseline_data:
                raise Exception(f"Cannot heal '{locator_id}': No baseline metadata exists.")
            
            self._initiate_healing_process(locator_id, selector, baseline_data, **kwargs)

    # def _initiate_healing_process(self, locator_id: str, old_selector: str, baseline_data: dict, **kwargs):
    #     """Placeholder for Phase 3 (Sub-Tree Pruning) and Phase 4 (Heuristic Engine)."""
    #     print(f"--> [HEALER] Target Last Known Location: X:{baseline_data['pos_x']}, Y:{baseline_data['pos_y']}")
    #     print("--> [HEALER] Transitioning to Sub-Tree Pruning Phase...")
    #     # TODO: Implement 500px radius pruning and AST matching here

    def _initiate_healing_process(self, locator_id: str, old_selector: str, baseline_data: dict, **kwargs):
        print(f"--> [HEALER] Target Last Known Location: X:{baseline_data['pos_x']}, Y:{baseline_data['pos_y']}")
        print("--> [HEALER] Transitioning to Sub-Tree Pruning Phase...")

        # START THE CLOCK
        start_time = time.perf_counter()
        
        # JS injected directly into the browser to prune via layout engine
        pruning_script = """(baseline) => {
            const candidates = [];
            const elements = document.querySelectorAll('*');
            const MAX_RADIUS = 500;
            
            elements.forEach(el => {
                const rect = el.getBoundingClientRect();
                
                // Skip hidden elements (width/height is 0)
                if (rect.width === 0 || rect.height === 0) return;
                
                // Calculate Euclidean distance from baseline
                const dx = rect.x - baseline.pos_x;
                const dy = rect.y - baseline.pos_y;
                const distance = Math.sqrt(dx*dx + dy*dy);
                
                if (distance <= MAX_RADIUS) {
                    let depth = 0;
                    let curr = el;
                    while (curr.parentNode) { depth++; curr = curr.parentNode; }
                    
                    // Generate a temporary unique CSS selector for auto-patching later
                    const tempSelector = el.id ? `#${el.id}` : 
                                         (el.className ? `.${el.className.split(' ').join('.')}` : el.tagName.toLowerCase());
                    
                    candidates.push({
                        tag: el.tagName.toLowerCase(),
                        text: (el.innerText || el.textContent).trim().substring(0, 100),
                        x: rect.x,
                        y: rect.y,
                        depth: depth,
                        distance: distance,
                        suggested_selector: tempSelector
                    });
                }
            });
            return candidates;
        }"""
        
        # Execute pruning in browser (< 50ms execution time expected)
        candidates = self.page.evaluate(pruning_script, baseline_data)
        print(f"--> [HEALER] Pruned DOM down to {len(candidates)} candidates within a 500px radius.")
        
        # Phase 4: Pass to Heuristic Engine
        from core.ast_parser import HeuristicEngine
        engine = HeuristicEngine(baseline_data)
        best_match = engine.evaluate(candidates)


        # STOP THE CLOCK
        end_time = time.perf_counter()
        execution_time_ms = (end_time - start_time) * 1000
        
        # if best_match:
        #     print(f"[HEALED] Match found! Score: {best_match['score']:.2f}. New Selector: {best_match['suggested_selector']}")
        #     # Execute the original action on the new healed element
        #     self.page.locator(best_match['suggested_selector']).first.click(timeout=3000, **kwargs)
        # else:
        #     raise Exception(f"Self-Healing Failed. No candidate scored > 85% for '{locator_id}'.")
        if best_match:
            print(f"[HEALED] Match found! Score: {best_match['score']:.2f}. New Selector: {best_match['suggested_selector']}. Time: {execution_time_ms:.2f}ms")
            
            # Log the telemetry data for your research
            self.logger.log_event(
                locator_id=locator_id,
                old_selector=old_selector,
                new_selector=best_match['suggested_selector'],
                score=best_match['score'],
                exec_time_ms=execution_time_ms
            )
            
            # Execute the action to keep the test moving
            self.page.locator(best_match['suggested_selector']).first.click(timeout=3000, **kwargs)
            
            # STEP 5: Trigger the Auto-Patcher
            try:
                # Use inspect to find the test file that initiated the click
                caller_frame = inspect.stack()[2] 
                test_file_path = caller_frame.filename
                
                patcher = AutoPatcher()
                patcher.generate_patch(
                    test_file_path=test_file_path,
                    old_selector=old_selector,
                    new_selector=best_match['suggested_selector'],
                    locator_id=locator_id
                )
            except Exception as e:
                print(f"[ERROR] Auto-Patching failed: {e}")
                
        else:
            raise Exception(f"Self-Healing Failed. No candidate scored > 85% for '{locator_id}'.")