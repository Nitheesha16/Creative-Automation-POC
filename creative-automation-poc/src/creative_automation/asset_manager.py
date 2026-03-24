"""
Asset manager - handles existing assets and determines what needs generation.
"""

import logging
from pathlib import Path
from typing import Optional, Dict
from dataclasses import dataclass
from .models import Product, AspectRatio



@dataclass
class AssetStatus:
    """Status of an asset for a specific product and aspect ratio."""
    product: Product
    aspect_ratio: AspectRatio
    exists: bool
    file_path: Optional[Path] = None
    source: Optional[str] = None


class AssetManager:
    """
    Manages existing assets and tracks what needs to be generated.
    Supports local storage with placeholder for cloud storage (Azure, AWS, Dropbox).
    """
    
    def __init__(
        self,
        base_input_path: Path,
        base_output_path: Path,
        supported_formats: tuple = ('.png', '.jpg', '.jpeg', '.webp')
    ):
        self.base_input_path = Path(base_input_path)
        self.base_output_path = Path(base_output_path)
        self.supported_formats = supported_formats
        self.logger = logging.getLogger(__name__)
        
        # Ensure directories exist
        self.base_input_path.mkdir(parents=True, exist_ok=True)
        self.base_output_path.mkdir(parents=True, exist_ok=True)
    
    def scan_existing_assets(self, product_name: str) -> Optional[Path]:
        """
        Scan for existing assets for a product.
        
        Args:
            product_name: Sanitized product name
            
        Returns:
            Dictionary mapping aspect ratio strings to file paths
        """
        product_input_path = self.base_input_path / product_name

        
        if not product_input_path.exists():
            return None
     

        for fmt in self.supported_formats:
            for file_path in product_input_path.glob(f"*{fmt}"):
                return file_path 

        return None 
    
    def get_asset_status(
        self,
        product: Product,
        aspect_ratio: AspectRatio
    ) -> AssetStatus:
        """
        Check if an asset exists for a product and aspect ratio.
        
        Args:
            product: Product model
            aspect_ratio: AspectRatio enum
            
        Returns:
            AssetStatus with details
        """

        if product.reference_image: 
            ref_path = Path(product.reference_image)
            self.logger.info(f"Checking reference image for {product.name}: {ref_path}") 
            if ref_path.exists():
                return AssetStatus(
                    product=product,
                    aspect_ratio=aspect_ratio,
                    exists=True,
                    file_path=ref_path,
                    source=f"reference_image: {ref_path}"
                )
        

        existing = self.scan_existing_assets(product.name) 
        if existing: 
            return AssetStatus(
                product=product,
                aspect_ratio=aspect_ratio,
                exists=True,
                file_path=existing, 
                source="existing_asset"
            )
        
        return AssetStatus(
            product=product,
            aspect_ratio=aspect_ratio,
            exists=False,
            source=None
        )
    
  
    
    def get_output_path( 
        self,
        campaign_name: str,
        product_name: str,
        aspect_ratio: AspectRatio,
    ) -> Path: 
    
        """
        Generate output path for a creative asset.
        
        Args:
            campaign_name: Campaign name
            product_name: Product name
            aspect_ratio: AspectRatio enum
            
        Returns:
            Path for output file
        """
 
        ratio_folder = aspect_ratio.value.replace(':', 'x')
        
        output_dir = (
            self.base_output_path / 
            campaign_name / 
            product_name / 
            ratio_folder
        )
        output_dir.mkdir(parents=True, exist_ok=True) 
        filename = f"{product_name}_{ratio_folder}" 
        filename += ".png" 
        
        return output_dir / filename
    
    def list_all_assets_needed(
        self,
        products: list[Product],
        aspect_ratios: list[AspectRatio]
    ) -> list[AssetStatus]:
        """
        List all assets needed for a campaign.
        
        Args:
            products: List of products
            aspect_ratios: List of aspect ratios to generate
            
        Returns:
            List of AssetStatus for all combinations
        """
        statuses = []
        for product in products:
            for ratio in aspect_ratios:
                status = self.get_asset_status(product, ratio)
                statuses.append(status)
        
        return statuses
