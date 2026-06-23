import csv
import os
import time

class MetricsLogger:
    def __init__(self, log_path: str = "healing_metrics.csv"):
        self.log_path = log_path
        self._initialize_file()

    def _initialize_file(self):
        """Creates the CSV file with headers if it doesn't exist."""
        if not os.path.exists(self.log_path):
            with open(self.log_path, mode='w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow([
                    "Timestamp", 
                    "Locator_ID", 
                    "Original_Selector", 
                    "Healed_Selector", 
                    "Heuristic_Score", 
                    "Execution_Time_ms"
                ])

    def log_event(self, locator_id: str, old_selector: str, new_selector: str, score: float, exec_time_ms: float):
        """Appends a new healing record to the telemetry file."""
        with open(self.log_path, mode='a', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow([
                time.strftime("%Y-%m-%d %H:%M:%S"),
                locator_id,
                old_selector,
                new_selector,
                round(score, 4),
                round(exec_time_ms, 2)
            ])