
from app.skills.research.models import ResearchDocument


class ResearchValidator:
    """
    Validates research evidence, summary claims, source associations,
    and structured extractor output.

    Optionally performs semantic claim assessment through an
    injected ClaimEvidenceValidator.
    """

    EXPECTED_ATTRIBUTES = {
        "price": "prices",
        "date": "dates",
        "statistic": "statistics",
        "comparison": "comparisons",
        "technical_fact": "technical_facts",
    }

    def __init__(self, claim_evidence_validator=None):
        self.claim_evidence_validator = claim_evidence_validator

    def validate(
        self,
        document: ResearchDocument,
        summary: dict,
    ) -> dict:

        if not isinstance(document, ResearchDocument):
            raise ValueError("Validator requires a ResearchDocument.")

        if not isinstance(summary, dict):
            raise ValueError("Summary must be a dictionary.")

        errors = []
        warnings = []

        source_indices = {
            source.index for source in document.sources
        }

        evidence_by_id = {
            evidence_id: evidence
            for evidence_id, evidence in enumerate(
                document.evidence, start=1
            )
        }

        # 1. Validate evidence-to-source associations.
        for evidence_id, evidence in evidence_by_id.items():
            if evidence.source_index not in source_indices:
                errors.append(
                    f"Evidence {evidence_id} references "
                    f"missing source {evidence.source_index}."
                )

            self._validate_extracted_attributes(
                evidence_id,
                evidence.evidence_type,
                evidence.attributes,
                errors,
                warnings,
            )

        # 2. Validate claims and their evidence associations.
        validated_claims = []
        claim_assessments = []
        used_source_indices = set()

        claims = summary.get("claims", [])

        if not isinstance(claims, list):
            errors.append("Summary claims must be a list.")
            claims = []

        for claim_index, claim in enumerate(claims, start=1):

            if not isinstance(claim, dict):
                warnings.append(
                    f"Claim {claim_index} is not a dictionary."
                )
                continue

            claim_text = claim.get("text")
            evidence_records = claim.get("evidence", [])

            if not isinstance(claim_text, str) or not claim_text.strip():
                warnings.append(
                    f"Claim {claim_index} has no valid text."
                )
                continue

            if not isinstance(evidence_records, list):
                warnings.append(
                    f"Claim {claim_index} has invalid evidence."
                )
                continue

            valid_evidence = []
            claim_source_indices = set()

            for record in evidence_records:

                if not isinstance(record, dict):
                    continue

                evidence_id = record.get("evidence_id")

                if (
                    not isinstance(evidence_id, int)
                    or isinstance(evidence_id, bool)
                    or evidence_id not in evidence_by_id
                ):
                    continue

                evidence = evidence_by_id[evidence_id]

                if evidence.source_index not in source_indices:
                    continue

                # Confirm that the claimed source matches the evidence.
                if record.get("source_index") != evidence.source_index:
                    continue

                if evidence_id not in valid_evidence:
                    valid_evidence.append(evidence_id)

                claim_source_indices.add(evidence.source_index)

            if not valid_evidence:
                warnings.append(
                    f"Claim {claim_index} has no valid supporting evidence."
                )
                continue

            valid_sources = [
                {
                    "title": source.title,
                    "url": source.url,
                }
                for source in document.sources
                if source.index in claim_source_indices
            ]

            used_source_indices.update(claim_source_indices)

            # Resolve original evidence records for semantic assessment.
            resolved_claim = {
                "text": claim_text.strip(),
                "evidence": [
                    {
                        "evidence_id": evidence_id,
                        "source_index": evidence_by_id[
                            evidence_id
                        ].source_index,
                        "evidence_type": evidence_by_id[
                            evidence_id
                        ].evidence_type,
                        "content": evidence_by_id[
                            evidence_id
                        ].content,
                    }
                    for evidence_id in valid_evidence
                ],
            }

            # 3. Optional semantic claim assessment.
            if self.claim_evidence_validator is None:

                validated_claims.append({
                    "text": claim_text.strip(),
                    "evidence_ids": valid_evidence,
                    "sources": valid_sources,
                })

                continue

            try:
                assessment = (
                    self.claim_evidence_validator.validate_claim(
                        resolved_claim
                    )
                )

                if not isinstance(assessment, dict):
                    raise ValueError("Invalid assessment response.")

                status = assessment.get("status")
                reason = assessment.get("reason")
                assessed_ids = assessment.get("evidence_ids")

                if status not in {
                    "supported",
                    "unsupported",
                    "uncertain",
                }:
                    raise ValueError("Invalid assessment status.")

                if not isinstance(reason, str) or not reason.strip():
                    raise ValueError("Assessment reason is missing.")

                if (
                    not isinstance(assessed_ids, list)
                    or any(
                        not isinstance(item, int)
                        or isinstance(item, bool)
                        for item in assessed_ids
                    )
                    or not set(assessed_ids).issubset(
                        set(valid_evidence)
                    )
                ):
                    raise ValueError(
                        "Invalid assessment evidence IDs."
                    )

                claim_assessment = {
                    "text": claim_text.strip(),
                    "status": status,
                    "reason": reason.strip(),
                    "evidence_ids": assessed_ids,
                    "sources": valid_sources,
                }

                claim_assessments.append(claim_assessment)

                if status == "supported":

                    validated_claims.append({
                        "text": claim_text.strip(),
                        "evidence_ids": valid_evidence,
                        "sources": valid_sources,
                        "assessment": status,
                    })

                else:
                    warnings.append(
                        f"Claim {claim_index} was assessed as {status}."
                    )

            except Exception as error:

                claim_assessments.append({
                    "text": claim_text.strip(),
                    "status": "unavailable",
                    "reason": str(error),
                    "evidence_ids": valid_evidence,
                    "sources": valid_sources,
                })

                warnings.append(
                    f"Claim {claim_index} could not be semantically assessed."
                )

        # 4. Check summary-level source references.
        summary_sources = summary.get("sources", [])

        if not isinstance(summary_sources, list):
            warnings.append("Summary sources must be a list.")
            summary_sources = []

        for source in summary_sources:

            if not isinstance(source, dict):
                continue

            source_url = source.get("url")

            if not any(
                item.url == source_url
                for item in document.sources
            ):
                warnings.append(
                    f"Summary references an unknown source: {source_url}"
                )

        # 5. Detect conflicting extracted values.
        conflicts = self._detect_conflicts(document)

        if conflicts:
            warnings.append(
                f"Detected {len(conflicts)} potential research conflict(s)."
            )

        return {
            "valid": not errors,
            "errors": errors,
            "warnings": warnings,
            "conflicts": conflicts,
            "validated_claims": validated_claims,
            "claim_assessments": claim_assessments,
            "sources": [
                {
                    "title": source.title,
                    "url": source.url,
                }
                for source in document.sources
                if source.index in used_source_indices
            ],
        }

    def _validate_extracted_attributes(
        self,
        evidence_id,
        evidence_type,
        attributes,
        errors,
        warnings,
    ):

        if not isinstance(attributes, dict):
            errors.append(
                f"Evidence {evidence_id} attributes must be a dictionary."
            )
            return

        attribute_name = self.EXPECTED_ATTRIBUTES.get(evidence_type)

        if attribute_name is None:
            return

        extracted_items = attributes.get(attribute_name)

        if extracted_items is None:
            return

        if not isinstance(extracted_items, list):
            errors.append(
                f"Evidence {evidence_id}: {attribute_name} must be a list."
            )
            return

        for item_index, item in enumerate(extracted_items, start=1):

            if not isinstance(item, dict):
                errors.append(
                    f"Evidence {evidence_id}: extracted item "
                    f"{item_index} must be a dictionary."
                )
                continue

            if evidence_type == "price":

                minimum = item.get("minimum")
                maximum = item.get("maximum")

                if (
                    not isinstance(minimum, (int, float))
                    or isinstance(minimum, bool)
                    or not isinstance(maximum, (int, float))
                    or isinstance(maximum, bool)
                ):
                    errors.append(
                        f"Evidence {evidence_id}: price values must be numeric."
                    )
                    continue

                if minimum < 0 or maximum < minimum:
                    errors.append(
                        f"Evidence {evidence_id}: invalid price range."
                    )

                if not item.get("currency"):
                    warnings.append(
                        f"Evidence {evidence_id}: price has no currency."
                    )

            elif evidence_type == "date":

                if not isinstance(item.get("normalized"), str):
                    errors.append(
                        f"Evidence {evidence_id}: date has no normalized value."
                    )

            elif evidence_type == "statistic":

                value = item.get("value")

                if (
                    not isinstance(value, (int, float))
                    or isinstance(value, bool)
                ):
                    errors.append(
                        f"Evidence {evidence_id}: statistic value must be numeric."
                    )

                if not isinstance(item.get("unit"), str):
                    errors.append(
                        f"Evidence {evidence_id}: statistic has no valid unit."
                    )

            elif evidence_type == "comparison":

                required = (
                    "subject_a",
                    "relationship",
                    "subject_b",
                )

                if not all(
                    isinstance(item.get(key), str) and item[key].strip()
                    for key in required
                ):
                    errors.append(
                        f"Evidence {evidence_id}: incomplete comparison."
                    )

            elif evidence_type == "technical_fact":

                required = (
                    "subject",
                    "relationship",
                    "object",
                )

                if not all(
                    isinstance(item.get(key), str) and item[key].strip()
                    for key in required
                ):
                    errors.append(
                        f"Evidence {evidence_id}: incomplete technical fact."
                    )

    @staticmethod
    def _detect_conflicts(document):
        """
        Detect potentially conflicting extracted values.

        These are candidate conflicts, not proof that sources disagree
        about the same real-world fact.
        """

        conflicts = []
        grouped_prices = {}

        for evidence in document.evidence:

            if evidence.evidence_type != "price":
                continue

            prices = evidence.attributes.get("prices", [])

            if not isinstance(prices, list):
                continue

            for price in prices:

                if not isinstance(price, dict):
                    continue

                key = (
                    price.get("currency"),
                    price.get("storage"),
                    price.get("condition"),
                )

                grouped_prices.setdefault(key, []).append({
                    "source_index": evidence.source_index,
                    "minimum": price.get("minimum"),
                    "maximum": price.get("maximum"),
                })

        for key, values in grouped_prices.items():

            source_indices = {
                item["source_index"] for item in values
            }

            ranges = {
                (item["minimum"], item["maximum"])
                for item in values
            }

            if len(source_indices) > 1 and len(ranges) > 1:

                conflicts.append({
                    "type": "price_difference",
                    "currency": key[0],
                    "storage": key[1],
                    "condition": key[2],
                    "values": values,
                    "message": (
                        "Different sources report different price ranges."
                    ),
                })

        return conflicts
