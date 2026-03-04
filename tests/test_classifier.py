"""Tests for DomainClassifier keyword-based domain classification."""

from __future__ import annotations

import pytest

from src.analyzers.classifier import DomainClassifier
from src.storage.models import Domain


@pytest.fixture()
def domain_keywords() -> dict[str, list[str]]:
    """Realistic domain keyword mapping matching config/sources.yaml."""
    return {
        "trading": [
            "trading",
            "market making",
            "HFT",
            "high frequency",
            "execution",
            "order book",
            "algorithmic trading",
            "quant",
            "alpha",
        ],
        "risk": [
            "risk management",
            "VaR",
            "stress test",
            "credit risk",
            "counterparty",
            "exposure",
        ],
        "compliance": [
            "compliance",
            "AML",
            "KYC",
            "regulatory",
            "regtech",
            "audit",
        ],
        "advisory": [
            "advisor",
            "robo-advisor",
            "wealth management",
            "portfolio",
            "financial planning",
        ],
        "insurance": [
            "insurance",
            "insurtech",
            "actuarial",
            "claims",
            "underwriting",
        ],
        "credit": [
            "credit scoring",
            "lending",
            "loan",
            "underwriting",
            "creditworthiness",
        ],
        "defi": [
            "DeFi",
            "decentralized finance",
            "smart contract",
            "yield",
            "DEX",
            "liquidity",
        ],
        "payments": [
            "payment",
            "remittance",
            "CBDC",
            "stablecoin",
            "cross-border",
        ],
        "data": [
            "alternative data",
            "NLP finance",
            "sentiment analysis",
            "financial text",
            "earnings call",
        ],
    }


@pytest.fixture()
def classifier(domain_keywords: dict[str, list[str]]) -> DomainClassifier:
    """Return a DomainClassifier initialised with realistic keywords."""
    return DomainClassifier(domain_keywords)


class TestDomainClassifier:
    """Tests for DomainClassifier.classify()."""

    def test_classify_trading(self, classifier: DomainClassifier) -> None:
        """Title about algorithmic trading with HFT summary -> [TRADING] only."""
        result = classifier.classify(
            title="Autonomous Algorithmic Trading Agent",
            summary="market making and HFT",
        )
        assert Domain.TRADING in result
        assert Domain.RISK not in result

    def test_classify_multi_domain(self, classifier: DomainClassifier) -> None:
        """Title spanning risk, trading, and compliance -> all three domains."""
        result = classifier.classify(
            title="AI Risk Management and AML Trading System",
        )
        assert Domain.TRADING in result
        assert Domain.RISK in result
        assert Domain.COMPLIANCE in result

    def test_classify_no_match_returns_empty(
        self, classifier: DomainClassifier
    ) -> None:
        """Completely unrelated content returns an empty list."""
        result = classifier.classify(
            title="Cooking recipe",
            summary="How to make pasta",
        )
        assert result == []

    def test_classify_case_insensitive(
        self, classifier: DomainClassifier
    ) -> None:
        """Lowercase input matches an uppercase keyword (DeFi)."""
        result = classifier.classify(title="defi protocol analysis")
        assert Domain.DEFI in result
