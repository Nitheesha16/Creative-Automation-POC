"""
Creative Automation Pipeline for Social Ad Campaigns.

A proof-of-concept system for automated generation of creative assets
using GenAI for social media advertising.
"""

__version__ = "1.0.0"

from .models import CampaignBrief, Product, AspectRatio, PipelineResult
from .pipeline import CreativeAutomationPipeline
from .campaign_loader import load_campaign_brief

__all__ = [
    "CampaignBrief",
    "Product", 
    "AspectRatio",
    "PipelineResult",
    "CreativeAutomationPipeline",
    "load_campaign_brief",
]
