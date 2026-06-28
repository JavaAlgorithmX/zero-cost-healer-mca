# class HeuristicEngine:
#     def __init__(self, baseline: dict):
#         self.baseline = baseline
#         # Tuneable hyperparameters for the research
#         self.W1 = 0.40  # Tag Similarity (Important for standard controls like <button> vs <a>)
#         self.W2 = 0.25  # Parent Depth (Lower weight, as DOM wrappers change frequently)
#         self.W3 = 0.35  # Layout Context (High weight, visual location matters most)
#         self.THRESHOLD = 0.85

#     def evaluate(self, candidates: list) -> dict:
#         """Scores all pruned candidates and returns the best match if above threshold."""
#         best_candidate = None
#         highest_score = 0.0

#         for cand in candidates:
#             # 1. Tag Similarity (Binary: 1.0 for exact match, 0.0 for mismatch)
#             tag_score = 1.0 if cand['tag'] == self.baseline['tag_name'] else 0.0
            
#             # 2. Parent Depth (Inverse proportionality to the absolute depth difference)
#             # If difference is 0, score is 1.0. If diff is 1, score is 0.5, etc.
#             depth_diff = abs(cand['depth'] - self.baseline['parent_depth'])
#             depth_score = 1.0 / (1.0 + depth_diff)
            
#             # 3. Layout Context (Linear decay based on distance)
#             # Distance is already bounded to 500px by our JS pruner.
#             # 0px away = 1.0 score. 500px away = 0.0 score.
#             layout_score = max(0.0, (500.0 - cand['distance']) / 500.0)
            
#             # Calculate final Weighted Attribute Distance
#             S = (self.W1 * tag_score) + (self.W2 * depth_score) + (self.W3 * layout_score)
            
#             # Optional: Bonus text similarity check (could push a borderline score over the edge)
#             if cand['text'] and cand['text'] == self.baseline['inner_text']:
#                 S = min(1.0, S + 0.10)  # 10% bonus for exact text match
                
#             cand['score'] = S
            
#             # Track the leading candidate
#             if S > highest_score:
#                 highest_score = S
#                 best_candidate = cand

#         # Return the candidate only if it exceeds our 85% confidence threshold
#         if highest_score >= self.THRESHOLD:
#             return best_candidate
            
#         return None

# =======================================


# V2 - score 85%


# class HeuristicEngine:
#     def __init__(self, baseline: dict):
#         self.baseline = baseline
#         # Tuned hyperparameters for complex enterprise forms
#         self.W1 = 0.35  # Tag Similarity
#         self.W2 = 0.20  # Parent Depth
#         self.W3 = 0.30  # Layout Context
#         self.W4 = 0.15  # Semantic/Text Match (New Weight)
#         self.THRESHOLD = 0.85

#     def evaluate(self, candidates: list) -> dict:
#         best_candidate = None
#         highest_score = 0.0

#         base_text = str(self.baseline.get('inner_text', '')).strip().lower()

#         for cand in candidates:
#             # 1. Tag Similarity
#             tag_score = 1.0 if cand['tag'] == self.baseline['tag_name'] else 0.0
            
#             # 2. Parent Depth (Inverse proportionality)
#             depth_diff = abs(cand['depth'] - self.baseline['parent_depth'])
#             depth_score = 1.0 / (1.0 + depth_diff)
            
#             # 3. Layout Context (Linear decay bounded to 500px)
#             layout_score = max(0.0, (500.0 - cand['distance']) / 500.0)
            
#             # 4. Semantic Text Matching
#             text_score = 0.0
#             cand_text = str(cand.get('text', '')).strip().lower()
            
#             if cand_text and base_text:
#                 if cand_text == base_text:
#                     text_score = 1.0  # Exact match
#                 elif cand_text in base_text or base_text in cand_text:
#                     text_score = 0.7  # Strong partial match
            
#             # Calculate final Weighted Attribute Distance
#             S = (self.W1 * tag_score) + (self.W2 * depth_score) + (self.W3 * layout_score) + (self.W4 * text_score)
            
#             cand['score'] = S
            
#             # Track the leading candidate
#             if S > highest_score:
#                 highest_score = S
#                 best_candidate = cand

#         if highest_score >= self.THRESHOLD:
#             return best_candidate
            
#         return None


# =======================================================

class HeuristicEngine:
    def __init__(self, baseline: dict):
        self.baseline = baseline
        self.W1 = 0.35  # Tag Similarity
        self.W2 = 0.20  # Parent Depth
        self.W3 = 0.30  # Layout Context
        self.W4 = 0.15  # Semantic/Text Match
        self.THRESHOLD = 0.75  # Calibrated for 4-variable distribution

    def evaluate(self, candidates: list) -> dict:
        best_candidate = None
        highest_score = 0.0
        
        # Sort candidates to find the top scorers easily
        scored_candidates = []

        base_text = str(self.baseline.get('inner_text', '')).strip().lower()

        for cand in candidates:
            # 1. Tag
            tag_score = 1.0 if cand['tag'] == self.baseline['tag_name'] else 0.0
            
            # 2. Depth
            depth_diff = abs(cand['depth'] - self.baseline['parent_depth'])
            depth_score = 1.0 / (1.0 + depth_diff)
            
            # 3. Layout Distance
            layout_score = max(0.0, (500.0 - cand['distance']) / 500.0)
            
            # 4. Text/Semantic
            text_score = 0.0
            cand_text = str(cand.get('text', '')).strip().lower()
            
            if cand_text and base_text:
                if cand_text == base_text:
                    text_score = 1.0
                elif cand_text in base_text or base_text in cand_text:
                    text_score = 0.7
            
            # The Formula
            S = (self.W1 * tag_score) + (self.W2 * depth_score) + (self.W3 * layout_score) + (self.W4 * text_score)
            cand['score'] = S
            scored_candidates.append(cand)

            if S > highest_score:
                highest_score = S
                best_candidate = cand

        # RESEARCH DEBUG OUTPUT: Print the top 2 candidates to prove the math works
        scored_candidates.sort(key=lambda x: x['score'], reverse=True)
        print("\n--> [HEURISTIC MATH] Top 2 Candidates:")
        for i, c in enumerate(scored_candidates[:2]):
            print(f"    {i+1}. Selector: {c['suggested_selector']} | Text: '{c['text']}' | Score: {c['score']:.3f}")

        if highest_score >= self.THRESHOLD:
            return best_candidate
            
        return None