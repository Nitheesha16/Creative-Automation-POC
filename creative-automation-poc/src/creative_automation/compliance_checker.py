"""
Compliance checker - basic brand and legal validation.
"""

import re
from typing import List, Optional

from .models import CampaignBrief, Product, ValidationResult



PROHIBITED_TERMS = {
    "guarantee", "guaranteed", "100%", "risk-free", "no risk",
    "bulletproof", "fail-safe", "never fail", "always works",
    "miracle", "cure", "heal", "treatment", "medical",
    "fda approved", "clinically proven", "doctor recommended",
    "earn money fast", "get rich", "work from home", "make money",
}


class ComplianceCheckerError(Exception):
    """Exception raised when compliance check fails."""
    pass


class ComplianceChecker:
    """
    Validates campaigns for brand compliance and legal issues.
    """
    
    def __init__(
        self,
        prohibited_terms: Optional[List[str]] = None,
    ):
        self.prohibited_terms = prohibited_terms or PROHIBITED_TERMS
    
    def check_legal_content(self, text: str) -> ValidationResult:
        """
        Check text for prohibited legal terms.
        
        Args:
            text: Text to check
            
        Returns:
            ValidationResult with violations
        """
        text_lower = text.lower()
        violations = []
        
        for term in self.prohibited_terms:
            pattern = r'\b' + re.escape(term) + r'\b'
            if re.search(pattern, text_lower, re.IGNORECASE):
                violations.append(f"Prohibited term: '{term}'")
        
        return ValidationResult(
            passed=len(violations) == 0,
            violations=violations,
            suggestions=[
                "Review flagged terms for compliance with advertising standards",
                "Consider softer alternatives like 'helps' instead of guarantees"
            ] if violations else []
        )
    
    def check_brand_compliance(
        self,
        brief: CampaignBrief,
        product: Product
    ) -> ValidationResult:
        """
        Check campaign for brand compliance.
        
        Args:
            brief: Campaign brief
            product: Product being checked
            
        Returns:
            ValidationResult
        """
        violations = []
        suggestions = []
        
        
        if product.brand_guidelines:
            guidelines = product.brand_guidelines
            
            required_colors = guidelines.get('required_colors', [])
            if required_colors:
                color_str = ", ".join(required_colors)
                suggestions.append(f"Verify use of brand colors: {color_str}")
            

        if len(brief.campaign_message) > 200:
            violations.append(
                f"Campaign message is {len(brief.campaign_message)} characters. "
                "Recommended max: 200 chars for add  content."
            )
        
        
        if product.name.lower() not in brief.campaign_message.lower():
            suggestions.append(
                f"Consider including product name '{product.name}' in campaign message"
            )
        
        return ValidationResult(
            passed=len(violations) == 0,
            violations=violations,
            suggestions=suggestions
        )
    
    def check_all(
        self,
        brief: CampaignBrief,
        products: Optional[List[Product]] = None
    ) -> List[ValidationResult]:
        """
        Run all compliance checks.
        
        Args:
            brief: Campaign brief
            products: Optional list of products to check
            
        Returns:
            List of ValidationResults 
        """
        results = [] 
        
       
        legal_result = self.check_legal_content(brief.campaign_message)
        results.append(legal_result)
        
       
        products_to_check = products or brief.products
        for product in products_to_check:
            brand_result = self.check_brand_compliance(brief, product) 
            results.append(brand_result)
        
        return results 
    
    