"""Le calcul Python doit donner les mêmes montants que le calcul du site (mêmes cas de référence)."""
import json
from pathlib import Path

import pytest

from app.config import REPO_ROOT
from app.quote import QuoteError, compute_quote, load_pricing

CASES = json.loads((REPO_ROOT / "data/contrats/devis-cas.json").read_text(encoding="utf-8"))["cases"]
PRICING = load_pricing(REPO_ROOT / "apps/site/src/data/pricing.json")


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_reference_cases(case):
    s = case["selection"]
    quote = compute_quote(PRICING, s["format"], s["quantity"], s.get("options"), s.get("onQuote"))
    assert quote.total == case["total"]
    assert len(quote.on_quote) == case.get("onQuoteCount", 0)


def test_unknown_values_rejected():
    with pytest.raises(QuoteError):
        compute_quote(PRICING, "inconnu", 1)
    with pytest.raises(QuoteError):
        compute_quote(PRICING, "organique", 1, ["cadeau"])
