"""
Main pipeline orchestrator for creative automation.
Ties together all modules and executes the full workflow.
"""

import logging
import os
from pathlib import Path
from typing import List, Optional
from PIL import Image 

from .models import (
    CampaignBrief,
    AspectRatio,
    GeneratedAsset,
    PipelineResult,
    ASPECT_RATIOS
)
from .campaign_loader import validate_campaign_brief
from .asset_manager import AssetManager, AssetStatus
from .image_generator import ImageGenerator
from .text_overlay import TextOverlay
from .compliance_checker import ComplianceChecker


class CreativeAutomationPipeline:
    """
    Main pipeline for creative automation.
    Orchestrates asset discovery, generation, and output.
    """
    
    def __init__(
        self,
        input_path: Path,
        output_path: Path,
        openai_api_key: Optional[str] = None,
        image_url: Optional[str] = None,
        aspect_ratios: Optional[List[AspectRatio]] = None
    ):
        self.asset_manager = AssetManager(input_path, output_path)
        self.image_generator = ImageGenerator(api_key=openai_api_key, image_url=image_url)
        self.text_overlay = TextOverlay()
        self.compliance_checker = ComplianceChecker()
        self.aspect_ratios = aspect_ratios or list(AspectRatio)
        self.base_images = {}
        self.logger = logging.getLogger(__name__)
    
    def run(self, brief: CampaignBrief) -> PipelineResult:
        """
        Execute the full pipeline.
        
        Args:
            brief: Validated CampaignBrief
            
        Returns:
            PipelineResult with generated assets and status
        """
        self.logger.info(f"Starting pipeline for campaign: {brief.campaign_name}")
        
        generated_assets = []
        errors = []
        warnings = []
        
       
        try:
            validation_warnings = validate_campaign_brief(brief)
            warnings.extend(validation_warnings)
        except Exception as e:
            errors.append(f"Validation failed: {e}")
            return PipelineResult(
                campaign_name=brief.campaign_name,
                generated_assets=[],
                errors=errors,
                warnings=warnings 
            )
        
       
        self.logger.info("Running compliance checks...")
        compliance_results = self.compliance_checker.check_all(brief)
        for result in compliance_results:
            if not result.passed:
                errors.extend([f"Compliance: {v}" for v in result.violations])
            warnings.extend(result.suggestions) 
        language = self.text_overlay.detect_language(brief.target_region)   
        if brief.target_region.lower()!="usa":    
            brief.campaign_message = self.text_overlay.change_text_for_region(brief.campaign_message, brief.target_region, language)   
       
        asset_statuses = self.asset_manager.list_all_assets_needed( 
            brief.products,
            self.aspect_ratios
        ) 
        self.logger.info(f"Processing {len(asset_statuses)} assets...")
        
      
        for status in asset_statuses:
            try:
                asset = self.process_asset(
                    status,
                    brief, 
                    language 
                )
                if asset:
                    generated_assets.append(asset)
                    self.logger.info(f"Generated: {asset.file_path}")
            except Exception as e:
                error_msg = f"Failed to process {status.product.name} ({status.aspect_ratio.value}): {e}"
                self.logger.error(error_msg)
                errors.append(error_msg)
        
        return PipelineResult(
            campaign_name=brief.campaign_name,
            generated_assets=generated_assets,
            errors=errors,
            warnings=warnings
        )
    
    def process_asset(  
        self,
        status: AssetStatus,
        brief: CampaignBrief,
        language: str
    ) -> Optional[GeneratedAsset]:
        """
        Process a single asset.
        Either copies existing or generates new.
        
        Args:
            status: Asset status from manager
            brief: Campaign brief
            output_dir: Output directory name
            
        Returns:
            GeneratedAsset or None if failed
        """
      
        output_path = self.asset_manager.get_output_path(
            brief.campaign_name,
            status.product.name,
            status.aspect_ratio
        )

        prompt = f"""
            Extend the background naturally for an advertising campaign.
            Maintain lighting, style and product consistency.
            Product: {brief.products[0].name}  
            Background should be cinematic, premium brand photography.
            """ 
        
       
        target_dimensions = ASPECT_RATIOS[status.aspect_ratio].dimensions 
        product_key = status.product.name
      
        if status.exists and status.file_path:
            self.logger.info(f"Using existing asset: {status.file_path}")
            image = Image.open(status.file_path)
           
        else:
            base_dimensions = ASPECT_RATIOS[AspectRatio.SQUARE].dimensions
            prompt = self.image_generator.generate_image_prompt(
                product_description=status.product.description, 
                target_audience=brief.target_audience,
                target_region=brief.target_region, 
                style_preferences=brief.style_preferences | {
                    'aspect': 'square'  
                }
            )
            if not brief.generate_multiple_images and product_key in self.base_images:
                image = self.base_images[product_key]

            else:
                aspect = status.aspect_ratio.value if brief.generate_multiple_images else "1:1" 
                image = self.image_generator.generate_hero_image(
                    prompt, 
                    aspect, 
                    base_dimensions.width,
                    base_dimensions.height 
                )
               
                if not brief.generate_multiple_images:
                    self.base_images[product_key] = image
        
        if not brief.generate_multiple_images:
            image = self.image_generator.crop_image(
                image, 
                target_dimensions.width,
                target_dimensions.height
            )
         
       
        brand_colors = None 
        if status.product.brand_guidelines:
           
            def hex_to_rgb(hex_color, alpha=None):
                if isinstance(hex_color, str) and hex_color.startswith('#'):
                    hex_color = hex_color.lstrip('#')
                    rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
                    if alpha is not None:
                        return rgb + (alpha,)
                    return rgb
                return hex_color
            
            brand_colors = {
                'background': status.product.brand_guidelines.get('text_bg_color') or (0, 0, 0, 180),
                'text': status.product.brand_guidelines.get('text_color') or (255, 255, 255)
            }
          
            for key in brand_colors:
                if isinstance(brand_colors[key], list): 
                    brand_colors[key] = tuple(brand_colors[key]) 
           
            if isinstance(brand_colors['background'], str):
                brand_colors['background'] = hex_to_rgb(brand_colors['background'], alpha=200)
            if isinstance(brand_colors['text'], str):
                brand_colors['text'] = hex_to_rgb(brand_colors['text'])

        final_image = self.text_overlay.add_text_to_image(
            image,
            brief.campaign_message,  
            language ,      
            status.aspect_ratio,
            position="bottom",
            brand_colors=brand_colors
        )
        
        saved_path = self.image_generator.save_image(final_image, output_path)
         
        return GeneratedAsset(
            product_name=status.product.name,
            aspect_ratio=status.aspect_ratio,
            file_path=saved_path,
            metadata={
                'campaign_name': brief.campaign_name,
                'target_region': brief.target_region,
                'used_existing': status.exists,
                'source': str(status.file_path) if status.exists else 'generated'
            }
        )
