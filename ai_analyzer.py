"""AI-powered analysis using Claude API for natural language insights."""
import json
from anthropic import Anthropic
from config import ANTHROPIC_API_KEY


def get_client() -> Anthropic | None:
    """Get Anthropic client if API key is available."""
    if not ANTHROPIC_API_KEY:
        return None
    return Anthropic(api_key=ANTHROPIC_API_KEY)


def generate_ai_analysis(analysis: dict) -> str:
    """Use Claude to generate a natural language analysis report."""
    client = get_client()
    if client is None:
        return _generate_fallback_analysis(analysis)

    # Prepare a clean dict (remove DataFrame)
    clean = {k: v for k, v in analysis.items() if k != "technical_data"}
    prompt = f"""You are an expert Indian stock market analyst. Analyze this stock data and provide a concise report.

Stock Data:
{json.dumps(clean, indent=2, default=str)}

Provide:
1. **Overall Assessment** (2-3 sentences)
2. **Strengths** (bullet points)
3. **Risks** (bullet points)
4. **Key Metrics Summary** (table format)
5. **Recommendation** (Buy/Hold/Sell with reasoning)

Important: This is for educational/informational purposes only, not financial advice. Focus on Indian market context (compare PE with Nifty average ~22, mention sector trends in India)."""

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text


def _generate_fallback_analysis(analysis: dict) -> str:
    """Generate analysis without AI when no API key is available."""
    signal = analysis["technical_signal"]["signal"]
    overall_score = analysis["fundamental_scores"]["overall"]
    reasons = analysis["technical_signal"]["reasons"]

    report = f"""## {analysis['name']} ({analysis['symbol']}) — Analysis Report

### Overall Assessment
- **Technical Signal:** {signal}
- **Fundamental Score:** {overall_score:.0f}/100
- **Sector:** {analysis['sector']}
- **Current Price:** ₹{analysis['current_price']:,.2f}

### Key Metrics
| Metric | Value |
|--------|-------|
| Market Cap | ₹{analysis['market_cap_cr']:,.0f} Cr |
| P/E Ratio | {analysis['pe_ratio']:.1f} |
| ROE | {analysis['roe_pct']:.1f}% |
| Debt/Equity | {analysis['debt_to_equity']:.2f} |
| 52W Position | {analysis['52w_position_pct']:.1f}% |

### Technical Signals
"""
    for r in reasons:
        report += f"- {r}\n"

    report += f"""
### Fundamental Scores
- P/E Score: {analysis['fundamental_scores']['pe_score']}/100
- ROE Score: {analysis['fundamental_scores']['roe_score']}/100
- Debt Score: {analysis['fundamental_scores']['debt_score']}/100
- Margin Score: {analysis['fundamental_scores']['margin_score']}/100
- Promoter Score: {analysis['fundamental_scores']['promoter_score']}/100

### Recommendation
Based on technical ({signal}) and fundamental ({overall_score:.0f}/100) analysis:
"""
    if signal == "BUY" and overall_score >= 65:
        report += "**Strong Buy** — Both technicals and fundamentals are favorable.\n"
    elif signal == "BUY" or overall_score >= 65:
        report += "**Moderate Buy** — Mixed signals, consider with caution.\n"
    elif signal == "SELL" and overall_score < 50:
        report += "**Sell/Avoid** — Both technicals and fundamentals are weak.\n"
    else:
        report += "**Hold** — Wait for clearer signals.\n"

    report += "\n*Disclaimer: This is for educational purposes only, not financial advice.*"
    return report
