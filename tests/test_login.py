import os
import pytest
from playwright.sync_api import sync_playwright
from db.database_manager import BaselineDB
from core.healer_wrapper import SelfHealingDriver

def test_self_healing_login_button():
    """
    Executes a UI test against the local index.html to validate 
    baseline generation (Phase 1) and self-healing heuristics (Phase 2).
    """
    # Dynamically resolve the absolute path to index.html in the project root
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    html_file_path = f"file://{os.path.join(project_root, 'index.html')}"
    db_path = os.path.join(project_root, "baselines.sqlite")

    with sync_playwright() as p:
        # Launch browser. Tip: Set headless=False to visually watch the healing happen!
        # browser = p.chromium.launch(headless=True)
        browser = p.chromium.launch(headless=False, slow_mo=500)
        page = browser.new_page()
        
        # Navigate to the local mock application
        page.goto(html_file_path)
        
        # Initialize the Zero-Cost Self-Healing Framework
        db = BaselineDB(db_path)
        driver = SelfHealingDriver(page, db)
        
        print("\n[TEST EXECUTION] Attempting to interact with the login system...")
        
        # The Action: This will succeed in V1, and trigger the healer in V2
        # driver.click(
        #     locator_id="login_submit_button", 
        #     selector="#login-btn", 
        #     timeout=2000
        # )
        driver.click(
            locator_id="login_submit_button", 
            selector="#login-btn", 
            timeout=2000
        )
        
        print("[TEST EXECUTION] Suite completed successfully. Tearing down browser.")
        browser.close()