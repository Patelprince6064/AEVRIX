"""Query rewriting and multi-query retrieval."""
import logging
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

logger = logging.getLogger("nova.intelligence.query_rewriter")


@dataclass
class RewrittenQuery:
    original: str
    rewritten: str
    query_type: str = "direct"
    confidence: float = 0.8


@dataclass
class MultiQueryResult:
    original_query: str
    queries: List[RewrittenQuery]
    merged_results: List[Dict] = field(default_factory=list)


class QueryRewriter:
    """Rewrites user queries for better retrieval."""

    REWRITE_PATTERNS = [
        (re.compile(r"^(?:what|how|why|when|where|which)\s+(?:is|are|was|were)\s+(.+)$", re.I), r"\1"),
        (re.compile(r"^(?:where|how)\s+(?:is|are|was|were)\s+(?:the\s+)?(.+)\s+(?:implemented|defined|located|stored)$", re.I), r"\1 implementation"),
        (re.compile(r"^(?:what|which)\s+(?:does|do)\s+(.+?)\s+use$", re.I), r"\1 technology stack"),
    ]

    SYNONYM_MAP = {
        "fix": ["debug", "resolve", "repair", "troubleshoot"],
        "create": ["make", "build", "generate", "implement"],
        "delete": ["remove", "destroy", "drop"],
        "update": ["modify", "change", "edit", "revise"],
        "find": ["search", "locate", "discover"],
        "explain": ["describe", "clarify", "elaborate"],
        "project": ["application", "codebase", "repository", "system"],
        "database": ["db", "datastore", "storage"],
    }

    def rewrite(self, query: str) -> RewrittenQuery:
        lower = query.lower().strip()

        for pattern, replacement in self.REWRITE_PATTERNS:
            m = pattern.match(query)
            if m:
                rewritten = m.expand(replacement)
                return RewrittenQuery(
                    original=query,
                    rewritten=rewritten.strip(),
                    query_type="rewritten",
                    confidence=0.85,
                )

        words = lower.split()
        expanded_words = []
        for word in words:
            expanded_words.append(word)
            if word in self.SYNONYM_MAP:
                synonyms = self.SYNONYM_MAP[word]
                expanded_words.append(synonyms[0])

        if len(expanded_words) > len(words):
            return RewrittenQuery(
                original=query,
                rewritten=" ".join(expanded_words),
                query_type="expanded",
                confidence=0.75,
            )

        return RewrittenQuery(
            original=query,
            rewritten=query,
            query_type="direct",
            confidence=0.9,
        )

    def generate_multi_queries(
        self,
        query: str,
        num_queries: int = 3,
    ) -> List[RewrittenQuery]:
        queries = [self.rewrite(query)]

        lower = query.lower()

        if any(w in lower for w in ["compare", "difference", "vs"]):
            parts = re.split(r'\s+(?:and|vs|versus|compared? to)\s+', lower, maxsplit=1)
            if len(parts) == 2:
                queries.append(RewrittenQuery(
                    original=query,
                    rewritten=parts[0].strip(),
                    query_type="decomposed",
                    confidence=0.8,
                ))
                queries.append(RewrittenQuery(
                    original=query,
                    rewritten=parts[1].strip(),
                    query_type="decomposed",
                    confidence=0.8,
                ))

        if " and " in lower and len(queries) < num_queries:
            sub_queries = [q.strip() for q in lower.split(" and ") if len(q.strip()) > 5]
            for sq in sub_queries[:num_queries - len(queries)]:
                queries.append(RewrittenQuery(
                    original=query,
                    rewritten=sq,
                    query_type="decomposed",
                    confidence=0.75,
                ))

        if len(queries) < num_queries:
            keywords = [w for w in lower.split() if len(w) > 3]
            if keywords:
                keyword_query = " ".join(keywords[:5])
                queries.append(RewrittenQuery(
                    original=query,
                    rewritten=keyword_query,
                    query_type="keyword",
                    confidence=0.65,
                ))

        return queries[:num_queries]

    def extract_key_entities(self, query: str) -> List[str]:
        words = query.lower().split()
        stop_words = {"what", "is", "are", "was", "were", "how", "why", "when", "where", "which",
                       "who", "do", "does", "did", "the", "a", "an", "in", "on", "at", "to",
                       "for", "of", "with", "by", "from", "and", "or", "but", "not", "this", "that"}
        return [w for w in words if w not in stop_words and len(w) > 2]
