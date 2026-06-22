import os
import time
from git import Repo

class AutoPatcher:
    def __init__(self, repo_path: str = "."):
        """Initialize with the root path of your Git repository."""
        self.repo_path = os.path.abspath(repo_path)
        try:
            self.repo = Repo(self.repo_path)
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Git repo at {self.repo_path}: {e}")

    def generate_patch(self, test_file_path: str, old_selector: str, new_selector: str, locator_id: str) -> str:
        """
        Replaces the broken selector in the test file and commits it to a new branch.
        """
        # 1. Create a unique branch for this specific fix
        timestamp = int(time.time())
        branch_name = f"healer/patch-{locator_id}-{timestamp}"
        
        print(f"--> [PATCHER] Creating branch: {branch_name}")
        new_branch = self.repo.create_head(branch_name)
        new_branch.checkout()

        # 2. Modify the file (Simple string replacement for the POC)
        # Note: For production, using Python's `ast` module is safer, but string 
        # replacement works perfectly for an MCA research prototype.
        full_file_path = os.path.join(self.repo_path, test_file_path)
        
        with open(full_file_path, 'r', encoding='utf-8') as file:
            script_content = file.read()

        if old_selector not in script_content:
            print(f"[WARN] Could not find exact string '{old_selector}' in {test_file_path}. Manual patch required.")
            self.repo.git.checkout('main') # Revert branch
            return None

        # Swap the old broken selector for the newly healed one
        updated_content = script_content.replace(old_selector, new_selector)

        with open(full_file_path, 'w', encoding='utf-8') as file:
            file.write(updated_content)

        # 3. Stage and Commit the change
        relative_file_path = os.path.relpath(full_file_path, self.repo_path)
        self.repo.index.add([relative_file_path])
        
        commit_message = f"Auto-Heal (DOM Match): Updated locator for '{locator_id}'"
        self.repo.index.commit(commit_message)

        print(f"[SUCCESS] Test script permanently patched and committed to '{branch_name}'.")
        
        # Return to previous active branch (usually main/master) so the test runner isn't disrupted
        self.repo.git.checkout('-')
        
        return branch_name