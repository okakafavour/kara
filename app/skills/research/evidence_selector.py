import re


class ResearchEvidenceSelector:
    """
    Selects the most relevant evidence records
    for research summarization.
    """

    STOP_WORDS = {
        "a", "an", "the", "is", "are", "was", "were",
        "be", "been", "being", "how", "what", "when",
        "where", "why", "which", "who", "does", "do",
        "did", "can", "could", "would", "should",
        "and", "or", "but", "if", "to", "of", "in",
        "on", "at", "by", "for", "with", "from",
        "about", "into", "through", "using",
    }

    WORD_VARIANTS = {
        "concurrency": {"concurrency", "concurrent"},
        "concurrent": {"concurrent", "concurrency"},
        "transaction": {"transaction", "transactions"},
        "transactions": {"transaction", "transactions"},
    }

    def extract_keywords(self, query: str) -> set[str]:
        """
        Extract meaningful keywords from a research query.
        """

        if not isinstance(query, str):
            return set()

        words = re.findall(r"\b[a-zA-Z0-9_]+\b", query.lower())

        return {
            word
            for word in words
            if len(word) > 1 and word not in self.STOP_WORDS
        }

    def score_evidence(
        self,
        evidence,
        keywords: set[str],
    ) -> int:
        """
        Score evidence according to keyword relevance
        and evidence type.
        """

        content_words = set(
            re.findall(r"\b[a-zA-Z0-9_]+\b", evidence.content.lower())
        )

        normalized_content = {
            self.normalize_word(word)
            for word in content_words
        }

        normalized_keywords = {
            self.normalize_word(keyword)
            for keyword in keywords
        }

        
        matched_keywords = set()

        for keyword in normalized_keywords:
            variants = self.WORD_VARIANTS.get(
                keyword,
                {keyword},
            )

            if variants & normalized_content:
                matched_keywords.add(keyword)

        score = len(matched_keywords) * 2

        # Give a small bonus to specialized evidence.
        if evidence.evidence_type == "technical_fact":
            score += 2

        elif evidence.evidence_type == "comparison":
            score += 2

        elif evidence.evidence_type == "statistics":
            score += 1

        return score

    
    def select(
        self,
        evidence_records: list,
        keywords: set[str],
        max_records: int = 20,
        max_per_source: int = 3,
    ) -> list:
        """
        Rank evidence and select relevant records
        while maintaining source diversity.
        """

        if not isinstance(evidence_records, list):
            raise ValueError("Evidence records must be a list.")

        if max_records < 1:
            raise ValueError("Maximum records must be at least 1.")

        if max_per_source < 1:
            raise ValueError("Maximum per source must be at least 1.")

        scored_records = []

        for original_index, evidence in enumerate(
            evidence_records, start=1
        ):
            score = self.score_evidence(evidence, keywords)

            scored_records.append({
                "original_id": original_index,
                "score": score,
                "evidence": evidence,
            })

        scored_records.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        selected = []
        source_counts = {}

        for item in scored_records:

            # Ignore evidence that has no relevance to the query.
            if item["score"] <= 0:
                continue

            source_index = item["evidence"].source_index

            # Enforce the maximum number of records per source.
            if source_counts.get(source_index, 0) >= max_per_source:
                continue

            selected.append(item)

            source_counts[source_index] = (
                source_counts.get(source_index, 0) + 1
            )

            if len(selected) >= max_records:
                break

        return selected

    @staticmethod
    def normalize_word(word: str) -> str:
        """
        Normalize common English word variations.
        """

        if len(word) > 5 and word.endswith("ies"):
            return word[:-3] + "y"

        if len(word) > 5 and word.endswith("ing"):
            base = word[:-3]

            # running -> run, handling -> handl
            if len(base) > 2 and base[-1] == base[-2]:
                base = base[:-1]

            return base

        if len(word) > 4 and word.endswith("ed"):
            return word[:-2]

        if len(word) > 4 and word.endswith("es"):
            return word[:-2]

        if len(word) > 3 and word.endswith("s"):
            return word[:-1]

        return word