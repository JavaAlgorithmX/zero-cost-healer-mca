import os
import pytest
from playwright.sync_api import sync_playwright
from db.database_manager import BaselineDB
from core.healer_wrapper import SelfHealingDriver

def test_complex_onboarding_flow():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    html_file_path = f"file://{os.path.join(project_root, 'index.html')}"
    db_path = os.path.join(project_root, "baselines.sqlite")

    with sync_playwright() as p:
        # slow_mo allows us to watch the complex interactions visually
        browser = p.chromium.launch(headless=False, slow_mo=300)
        page = browser.new_page()
        page.goto(html_file_path)
        
        db = BaselineDB(db_path)
        driver = SelfHealingDriver(page, db)
        
        print("\n[STEP 1] Filling Employee Name...")
        page.fill("#emp-name", "Madhav Sharma")
        
        print("[STEP 2] Selecting Department...")
        page.select_option("#emp-dept", "engineering")
        
        print("[STEP 3] Confirming Background Check...")
        page.check("#bg-check")
        
        print("[STEP 4] Submitting Form via Self-Healing Driver...")
        # The Action: This will succeed in V1, and trigger the healer in V2
        driver.click(
            locator_id="onboarding_submit_action", 
            selector="#save-employee-btn", 
            timeout=2000
        )
        
        print("[TEST EXECUTION] Complex suite completed successfully.")
        browser.close()