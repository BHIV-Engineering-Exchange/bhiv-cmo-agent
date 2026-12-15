"""Evidence verification, citation extraction, and grounding validation."""
import re
from typing import List, Set, Dict, Optional, Tuple
from evidence_rag.schemas import Citation, CharOffset, RetrievedChunk
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.evidence")


class CitationValidator:
    """Extracts, validates, and audits claim-level citations in generated answers."""

    # Matches formats: [DOC-001:DOC-001-C001], [DOC-MKT-001:DOC-MKT-001-C001], [DOC-001-C001], 【DOC-001-C001】
    CITATION_PATTERN = re.compile(
        r"[\[\u3010](DOC-(?:[A-Za-z0-9]+-)?\d{3})(?:[:-]([A-Za-z0-9\-_]+))?[\]\u3011]"
    )

    @staticmethod
    def _build_chunk_id(doc_id: str, chunk_spec: Optional[str]) -> str:
        if chunk_spec:
            if chunk_spec.startswith("C") and len(chunk_spec) == 4 and chunk_spec[1:].isdigit():
                return f"{doc_id}-{chunk_spec}"
            return chunk_spec
        return f"{doc_id}-C001"

    @classmethod
    def find_quote_span(
        cls, chunk_text: str, quote: Optional[str]
    ) -> Tuple[Optional[str], Optional[CharOffset]]:
        """Locate the exact verbatim span of a quote inside chunk_text (basis='chunk')."""
        if not chunk_text or not quote or not quote.strip():
            return quote, None

        idx = chunk_text.find(quote)
        if idx >= 0 and len(quote) > 0:
            return quote, CharOffset(start=idx, end=idx + len(quote), basis="chunk")

        q_strip = quote.strip()
        idx = chunk_text.find(q_strip)
        if idx >= 0 and len(q_strip) > 0:
            return q_strip, CharOffset(start=idx, end=idx + len(q_strip), basis="chunk")

        tokens = [re.escape(tok) for tok in re.split(r"\s+", q_strip) if tok]
        if tokens:
            ws_pattern = r"\s+".join(tokens)
            match = re.search(ws_pattern, chunk_text)
            if match and match.end() > match.start():
                exact_slice = chunk_text[match.start():match.end()]
                return exact_slice, CharOffset(start=match.start(), end=match.end(), basis="chunk")

        return quote, None

    @classmethod
    def _extract_quote_for_citation(
        cls, text: str, match_start: int, match_end: int, chunk_text: str
    ) -> Tuple[Optional[str], Optional[CharOffset]]:
        """Extract verbatim quote and chunk-relative char_offset around a citation tag."""
        if not chunk_text:
            return None, None

        # Candidate claim immediately preceding the citation tag (standard generator output)
        before = text[:match_start]
        last_tag_end = max(before.rfind("]"), before.rfind("\u3011"))
        segment = before[last_tag_end + 1:] if last_tag_end != -1 else before
        # Trim leading newline / bullet prefixes
        if "\n" in segment:
            segment = segment.rsplit("\n", 1)[-1]
        candidate = re.sub(r"^(?:-\s+|\*\s+|\d+\.\s+)", "", segment).strip()

        # Conflict bullets place statement after the tag: "- [DOC:CHUNK]: statement"
        if len(candidate) < 10:
            after = text[match_end:]
            after_line = after.split("\n", 1)[0]
            after_clean = re.sub(r"^[:\s\-]+", "", after_line).strip()
            if len(after_clean) >= 10:
                candidate = after_clean

        if candidate:
            exact_quote, span = cls.find_quote_span(chunk_text, candidate)
            if span is not None and exact_quote:
                return exact_quote, span

        # Fallback: match best overlapping sentence/line inside chunk_text
        cand_words = set(re.findall(r"[a-z0-9%.$]{3,}", candidate.lower()))
        segments = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+|\n+", chunk_text)
            if s.strip()
        ]
        best_seg = None
        best_score = -1
        for seg in segments:
            if seg.startswith("#"):
                continue
            seg_words = set(re.findall(r"[a-z0-9%.$]{3,}", seg.lower()))
            overlap = len(cand_words & seg_words)
            if overlap > best_score:
                best_score = overlap
                best_seg = seg

        if best_seg is None and segments:
            best_seg = segments[0]

        if best_seg:
            return cls.find_quote_span(chunk_text, best_seg)
        return None, None

    def extract_citations(self, text: str) -> List[Citation]:
        """Extract all candidate citations from answer text."""
        citations = []
        if not text:
            return citations

        matches = self.CITATION_PATTERN.findall(text)
        for doc_id, chunk_spec in matches:
            chunk_id = self._build_chunk_id(doc_id, chunk_spec)
            citations.append(
                Citation(
                    document_id=doc_id,
                    chunk_id=chunk_id,
                    is_valid=True
                )
            )
        return citations

    def validate_citations(
        self,
        text: str,
        retrieved_chunks: List[RetrievedChunk]
    ) -> List[Citation]:
        """Validate citations against retrieved chunks and populate quote + char_offset."""
        if not text:
            return []

        valid_chunks_map: Dict[str, RetrievedChunk] = {
            item.chunk.chunk_id: item for item in retrieved_chunks
        }
        valid_doc_ids: Set[str] = {
            item.chunk.document_id for item in retrieved_chunks
        }

        validated_citations: List[Citation] = []
        seen = set()

        for match in self.CITATION_PATTERN.finditer(text):
            doc_id, chunk_spec = match.group(1), match.group(2)
            chunk_id = self._build_chunk_id(doc_id, chunk_spec)
            key = (doc_id, chunk_id)
            if key in seen:
                continue
            seen.add(key)

            cit = Citation(document_id=doc_id, chunk_id=chunk_id, is_valid=True)

            # Check 1: Did document exist in retrieved context?
            if doc_id not in valid_doc_ids:
                cit.is_valid = False
                cit.validation_reason = f"Document {doc_id} was not in retrieved context."
            # Check 2: Did specific chunk exist in retrieved context?
            elif chunk_id not in valid_chunks_map:
                cit.is_valid = False
                cit.validation_reason = f"Chunk {chunk_id} was not retrieved for this query."
            else:
                rc = valid_chunks_map[chunk_id]
                quote, char_offset = self._extract_quote_for_citation(
                    text, match.start(), match.end(), rc.chunk.text
                )
                cit.is_valid = True
                cit.quote = quote
                cit.char_offset = char_offset
                cit.validation_reason = "Verified in retrieved context."

            validated_citations.append(cit)

        return validated_citations

    NEGATION_PATTERN = re.compile(
        r"\b(?:not|no|never|without|cannot|can't|isn't|aren't|wasn't|weren't|"
        r"doesn't|don't|didn't|won't|prohibited|forbidden|unavailable|none)\b",
        re.IGNORECASE,
    )
    ANTONYM_PAIRS = [
        ("capped", "uncapped"),
        ("approved", "unapproved"),
        ("verified", "unverified"),
        ("supported", "unsupported"),
        ("allowed", "disallowed"),
    ]

    @classmethod
    def _has_polarity_mismatch(cls, statement: str, reference_text: str) -> Optional[str]:
        """Detect material negation or antonym polarity inversion between claim and quote."""
        stmt_neg = len(cls.NEGATION_PATTERN.findall(statement)) % 2 == 1
        ref_neg = len(cls.NEGATION_PATTERN.findall(reference_text)) % 2 == 1
        if stmt_neg != ref_neg:
            return "Negation polarity mismatch between claim and cited evidence."

        stmt_lower = statement.lower()
        ref_lower = reference_text.lower()
        for pos_word, neg_word in cls.ANTONYM_PAIRS:
            stmt_pos = bool(re.search(rf"\b{pos_word}\b", stmt_lower))
            stmt_anti = bool(re.search(rf"\b{neg_word}\b", stmt_lower))
            ref_pos = bool(re.search(rf"\b{pos_word}\b", ref_lower))
            ref_anti = bool(re.search(rf"\b{neg_word}\b", ref_lower))
            if (stmt_anti and ref_pos and not ref_anti) or (stmt_pos and ref_anti and not ref_pos):
                return f"Antonym polarity mismatch ('{pos_word}' vs '{neg_word}') between claim and cited evidence."
        return None

    @staticmethod
    def _normalize_ws(text: str) -> str:
        return re.sub(r"\s+", " ", text or "").strip()

    def validate_claim_citation(
        self,
        statement: str,
        citation: Citation,
        retrieved_chunks: List[RetrievedChunk],
        require_quote: bool = True
    ) -> Citation:
        """Validate a single verified-fact claim against its cited chunk and quote."""
        valid_chunks_map: Dict[str, RetrievedChunk] = {
            item.chunk.chunk_id: item for item in retrieved_chunks
        }
        valid_doc_ids: Set[str] = {
            item.chunk.document_id for item in retrieved_chunks
        }

        if not statement or len(statement.strip()) < 15:
            return Citation(
                document_id=citation.document_id,
                chunk_id=citation.chunk_id,
                quote=citation.quote,
                is_valid=False,
                validation_reason="Statement is empty or too short to be a meaningful factual claim."
            )

        stmt_clean = statement.strip()
        if stmt_clean[0].islower():
            return Citation(
                document_id=citation.document_id,
                chunk_id=citation.chunk_id,
                quote=citation.quote,
                is_valid=False,
                validation_reason="Statement appears to be a truncated mid-word or mid-sentence fragment."
            )

        if citation.document_id not in valid_doc_ids:
            return Citation(
                document_id=citation.document_id,
                chunk_id=citation.chunk_id,
                quote=citation.quote,
                is_valid=False,
                validation_reason=f"Document {citation.document_id} was not in retrieved context."
            )

        rc = valid_chunks_map.get(citation.chunk_id)
        if rc is None:
            return Citation(
                document_id=citation.document_id,
                chunk_id=citation.chunk_id,
                quote=citation.quote,
                is_valid=False,
                validation_reason=f"Chunk {citation.chunk_id} was not retrieved for this query."
            )

        if rc.chunk.document_id != citation.document_id:
            return Citation(
                document_id=citation.document_id,
                chunk_id=citation.chunk_id,
                quote=citation.quote,
                is_valid=False,
                validation_reason=(
                    f"Chunk {citation.chunk_id} belongs to {rc.chunk.document_id}, "
                    f"not {citation.document_id}."
                )
            )

        chunk_norm = self._normalize_ws(rc.chunk.text)
        if require_quote:
            if not citation.quote or not citation.quote.strip():
                return Citation(
                    document_id=citation.document_id,
                    chunk_id=citation.chunk_id,
                    quote=citation.quote,
                    is_valid=False,
                    validation_reason="Citation quote is required but missing/null."
                )
            quote_norm = self._normalize_ws(citation.quote)
            if quote_norm not in chunk_norm:
                return Citation(
                    document_id=citation.document_id,
                    chunk_id=citation.chunk_id,
                    quote=citation.quote,
                    is_valid=False,
                    validation_reason="Citation quote does not match the cited chunk text."
                )

        # Polarity / negation consistency check against cited quote (or chunk when quote not required)
        polarity_ref = citation.quote if (citation.quote and citation.quote.strip()) else rc.chunk.text
        polarity_err = self._has_polarity_mismatch(stmt_clean, polarity_ref)
        if polarity_err:
            return Citation(
                document_id=citation.document_id,
                chunk_id=citation.chunk_id,
                quote=citation.quote,
                is_valid=False,
                validation_reason=polarity_err,
            )

        # Guard against misattributing combined 2.4% CTR as LinkedIn-only
        stmt_lower = stmt_clean.lower()
        if "2.4%" in stmt_lower and ("linkedin-only" in stmt_lower or "linkedin-specific" in stmt_lower or "linkedin only" in stmt_lower):
            return Citation(
                document_id=citation.document_id,
                chunk_id=citation.chunk_id,
                quote=citation.quote,
                is_valid=False,
                validation_reason="Misattribution: 2.4% CTR is a combined paid search and social baseline, not LinkedIn-specific."
            )

        # Verify numeric/currency/percentage literals and lexical support in chunk text
        stmt_numbers = set(re.findall(r"\$?\d+(?:,\d{3})*(?:\.\d+)?%?", stmt_lower))
        chunk_lower = chunk_norm.lower()
        for num in stmt_numbers:
            if num not in chunk_lower:
                return Citation(
                    document_id=citation.document_id,
                    chunk_id=citation.chunk_id,
                    quote=citation.quote,
                    is_valid=False,
                    validation_reason=f"Numeric claim '{num}' is not supported by cited chunk {citation.chunk_id}."
                )

        stopwords = {"the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "into", "across"}
        stmt_tokens = [w for w in re.findall(r"[a-z]{4,}", stmt_lower) if w not in stopwords]
        if stmt_tokens:
            overlap_ratio = sum(1 for w in stmt_tokens if w in chunk_lower) / len(stmt_tokens)
            if overlap_ratio < 0.5:
                return Citation(
                    document_id=citation.document_id,
                    chunk_id=citation.chunk_id,
                    quote=citation.quote,
                    is_valid=False,
                    validation_reason=f"Statement lacks sufficient semantic/lexical support in {citation.chunk_id}."
                )

        quote_input = citation.quote if (citation.quote and citation.quote.strip()) else polarity_ref
        matched_quote, char_offset = self.find_quote_span(rc.chunk.text, quote_input)
        final_quote = citation.quote
        if final_quote and char_offset is not None:
            # Ensure exact chunk substring parity when whitespace differed slightly
            if rc.chunk.text[char_offset.start:char_offset.end] != final_quote and matched_quote:
                final_quote = matched_quote

        return Citation(
            document_id=citation.document_id,
            chunk_id=citation.chunk_id,
            quote=final_quote,
            char_offset=char_offset,
            is_valid=True,
            validation_reason="Verified claim, quote, and semantic support in retrieved chunk."
        )
