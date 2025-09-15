"""Opportunity scoring system."""

from typing import Dict, Any, Tuple
import logging
from .schemas import ExtractedData

logger = logging.getLogger(__name__)


def score_opportunity(extracted_data: ExtractedData, weights: Dict[str, int], article_text: str = "") -> Tuple[int, str]:
    """
    Score an opportunity based on extracted data and weights.
    
    Args:
        extracted_data: Extracted information from LLM
        weights: Scoring weights from config
        article_text: Original article text for additional checks
        
    Returns:
        Tuple of (score, breakdown_string)
    """
    score = 0
    breakdown = []
    
    # Budget present
    if extracted_data.BudgetUSD not in (None, 0):
        score += weights.get("budget_present", 0)
        breakdown.append("budget")
        logger.debug(f"Budget found: ${extracted_data.BudgetUSD}")
    
    # Company verified (either integrator or end customer)
    if any([extracted_data.IntegratorCompany, extracted_data.EndCustomerCompany]):
        score += weights.get("company_verified", 0)
        breakdown.append("company")
        companies = [c for c in [extracted_data.IntegratorCompany, extracted_data.EndCustomerCompany] if c]
        logger.debug(f"Companies found: {', '.join(companies)}")
    
    # Contact present
    if any([extracted_data.ContactName, extracted_data.ContactEmail, extracted_data.ContactPhone]):
        score += weights.get("contact_present", 0)
        breakdown.append("contact")
        contacts = [c for c in [extracted_data.ContactName, extracted_data.ContactEmail, extracted_data.ContactPhone] if c]
        logger.debug(f"Contact info found: {', '.join(contacts)}")
    
    # Automation explicit (industry or text contains automation keywords)
    automation_explicit = False
    if extracted_data.Industry in ["retail", "manufacturing", "cold chain", "3PL"]:
        automation_explicit = True
    elif article_text and any(keyword in article_text.lower() for keyword in 
                            ["automation", "robotics", "warehouse management", "conveyor", "sortation"]):
        automation_explicit = True
    
    if automation_explicit:
        score += weights.get("automation_explicit", 0)
        breakdown.append("automation")
        logger.debug(f"Automation explicit: Industry={extracted_data.Industry}")
    
    # Bid open or partnering
    if extracted_data.CooperationOpen == "Yes":
        score += weights.get("bid_open_or_partnering", 0)
        breakdown.append("bid_open")
        logger.debug("Cooperation open: Yes")
    
    # Shuttle keywords hit
    if extracted_data.ShuttleKeywordsHit:
        score += weights.get("shuttle_keywords", 0)
        breakdown.append("shuttle")
        logger.debug("Shuttle keywords detected")
    
    breakdown_str = ",".join(breakdown) if breakdown else "none"
    
    logger.info(f"Opportunity scored: {score} points ({breakdown_str})")
    
    return score, breakdown_str


def calculate_gate_completion(extracted_data: ExtractedData) -> Dict[str, bool]:
    """
    Calculate completion status for the four gates:
    1. Company found
    2. Budget found  
    3. Decision maker found
    4. Bid-open confirmed
    
    Args:
        extracted_data: Extracted information
        
    Returns:
        Dict with gate completion status
    """
    gates = {
        "company_found": bool(extracted_data.IntegratorCompany or extracted_data.EndCustomerCompany),
        "budget_found": bool(extracted_data.BudgetUSD and extracted_data.BudgetUSD > 0),
        "decision_maker_found": bool(extracted_data.ContactName and 
                                   extracted_data.ContactTitle and
                                   any(title_keyword in (extracted_data.ContactTitle or "").lower() 
                                       for title_keyword in ["director", "manager", "vp", "president", "ceo", "cfo", "head"])),
        "bid_open_confirmed": extracted_data.CooperationOpen == "Yes"
    }
    
    return gates


def get_opportunity_priority(score: int, gates: Dict[str, bool]) -> str:
    """
    Determine opportunity priority based on score and gate completion.
    
    Args:
        score: Opportunity score
        gates: Gate completion status
        
    Returns:
        Priority level: "HIGH", "MEDIUM", "LOW"
    """
    gates_completed = sum(gates.values())
    
    # HIGH priority: High score AND multiple gates completed
    if score >= 60 and gates_completed >= 3:
        return "HIGH"
    elif score >= 40 and gates_completed >= 2:
        return "HIGH"
    
    # MEDIUM priority: Moderate score OR some gates completed
    elif score >= 30 or gates_completed >= 2:
        return "MEDIUM"
    
    # LOW priority: Low score and few gates
    else:
        return "LOW"


def generate_score_summary(score: int, breakdown: str, gates: Dict[str, bool]) -> str:
    """
    Generate a human-readable score summary.
    
    Args:
        score: Opportunity score
        breakdown: Score breakdown string
        gates: Gate completion status
        
    Returns:
        Summary string
    """
    priority = get_opportunity_priority(score, gates)
    gates_completed = sum(gates.values())
    
    summary = f"Score: {score}/100 | Priority: {priority} | Gates: {gates_completed}/4"
    
    if breakdown != "none":
        summary += f" | Factors: {breakdown}"
    
    return summary 