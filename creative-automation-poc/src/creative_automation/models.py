"""
Data models for the creative automation pipeline.
Uses Pydantic for validation and type safety.
"""

from enum import Enum
from pathlib import Path
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator


class AspectRatio(str, Enum):
    """Supported aspect ratios for social media."""
    SQUARE = "1:1"      # Instagram feed, Facebook
    VERTICAL = "9:16"   # Instagram Stories, TikTok, Reels
    HORIZONTAL = "16:9" # YouTube, LinkedIn, Twitter


class ImageDimensions(BaseModel):
    """Dimensions for a specific aspect ratio."""
    width: int
    height: int
    
    @property
    def aspect_ratio(self) -> str:
        """Return aspect ratio as string."""
        from math import gcd
        g = gcd(self.width, self.height)
        return f"{self.width // g}:{self.height // g}"


class Product(BaseModel): 
    """Product information for campaign."""
    name: str
    description: str
    brand_guidelines: Optional[Dict[str, Any]] = None
    reference_image: Optional[str] = None   
    
    @validator('name')
    def sanitize_name(cls, v: str) -> str:
        """Sanitize product name for file paths."""
        return v.lower().replace(' ', '_').replace('-', '_')


class CampaignBrief(BaseModel):
    """Campaign brief model - the main input."""
    campaign_name: str
    products: List[Product] = Field(..., min_items=1)
    target_region: str
    target_audience: str
    campaign_message: str
    generate_multiple_images: bool = False     
    
    # Optional fields for scaling
    style_preferences: Optional[Dict[str, Any]] = Field(default_factory=dict)
    language: Optional[str] = "en"
    
    @validator('campaign_name')
    def sanitize_campaign_name(cls, v: str) -> str:
        """Sanitize campaign name for file paths."""
        return v.lower().replace(' ', '_').replace('-', '_')
    
    class Config:
        # Allow population by field name
        populate_by_name = True


class AspectRatioConfig(BaseModel):
    """Configuration for aspect ratio processing."""
    ratio: AspectRatio
    dimensions: ImageDimensions
    font_size_multiplier: float = 1.0
    

# Standard dimensions for each aspect ratio
ASPECT_RATIOS = {
    AspectRatio.SQUARE: AspectRatioConfig(
        ratio=AspectRatio.SQUARE,
        dimensions=ImageDimensions(width=1024, height=1024)
    ),
    AspectRatio.VERTICAL: AspectRatioConfig(
        ratio=AspectRatio.VERTICAL,
        dimensions=ImageDimensions(width=768, height=1344),
        font_size_multiplier=1.2
    ),
    AspectRatio.HORIZONTAL: AspectRatioConfig(
        ratio=AspectRatio.HORIZONTAL,
        dimensions=ImageDimensions(width=1344, height=768),
        font_size_multiplier=0.9
    ),
}


class GeneratedAsset(BaseModel):
    """Model for generated creative assets."""
    product_name: str
    aspect_ratio: AspectRatio
    file_path: Path
    metadata: Dict[str, Any]
    
    
class PipelineResult(BaseModel): 
    """Result of running the creative automation pipeline."""
    campaign_name: str
    generated_assets: List[GeneratedAsset]
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    
    @property
    def success(self) -> bool:
        """Check if pipeline completed without errors."""
        return len(self.errors) == 0 and len(self.generated_assets) > 0


class ValidationResult(BaseModel):
    """Result of content validation."""
    passed: bool
    violations: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
