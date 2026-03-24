"""
Image generation module using stable diffusion for hero images and variations. 
"""

import os
import base64
from pathlib import Path
from typing import Optional
from io import BytesIO
import requests
from PIL import Image, ImageDraw, ImageFont
import requests
from PIL import Image
from io import BytesIO
import logging


class ImageGeneratorError(Exception):
    """Exception raised when image generation fails."""
    pass


class ImageGenerator:
    """
    Generates images using stable diffusion .
    Falls back to PIL-based generation if API is unavailable.
    """
    
    def __init__(self, api_key: Optional[str] = None, image_url: Optional[str] = None):
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.image_url = image_url or os.getenv('IMAGE_URL')
        self.logger = logging.getLogger(__name__)
        self.api_authorization_header = os.getenv('IMAGE_API_AUTHORIZATION_HEADER')
        
        
    
    def generate_image_prompt(
        self,
        product_description: str, 
        target_audience: str,
        target_region: str,
        style_preferences: Optional[dict] = None
    ) -> str:
        """
        Build a detailed prompt for image generation.
        
        Args:
            product_description: Product to feature
            target_audience: Who the ad targets
            target_region: Geographic market
            style_preferences: Optional style hints
            
        Returns:
            Optimized prompt string
        """
        base_prompt = f"""
            Ultra-realistic professional product photography of {product_description}, 
            Style: Minimalist, clean, modern, Shot on iPhone , studio lighting, soft shadows, cinematic depth of field, high-end commercial photography, hyper realistic, photorealistic 8k resolution.
            Composition: Product as hero, centered with all key elements in the middle of the frame so cropping to 9:16 does not cut important parts, premium feel.
            Background: Clean white gradient background, no clutter, no visible logos or text. 
            Lighting: Soft, natural studio lighting with subtle reflections, premium quality.
            No visible text, watermarks, or brand overlays.
            Target audience: {target_audience} in {target_region}. 
            Shot with Sony A7R IV, 85mm lens, shallow depth of field, cinematic bokeh, HDR lighting, ultra sharp, realistic reflections, ultra detailed.
            """ 

        if style_preferences:
            if 'color_scheme' in style_preferences:
                base_prompt += f"\nColor scheme of the image should be: {style_preferences['color_scheme']}."
            if 'mood' in style_preferences:
                base_prompt += f"\nset Mood of the image as: {style_preferences['mood']}."
            if 'setting' in style_preferences:
                base_prompt += f"\nSetting of the image should be: {style_preferences['setting']}."
        
        return base_prompt.strip()
    
    def generate_hero_image(
        self,
        prompt: str, 
        ratio: str , 
        width: int,
        height: int

    ) -> Image.Image:
        """
        Generate hero image using stable diffusion or fallback.
        
        Args:
            prompt: Generation prompt
            width: Target width
            height: Target height
            
        Returns:
            PIL Image
        """
        if self.image_url:
            try:
                self.logger.info(f"Generating image via external API at {self.image_url}...")
                headers = {
                    "Authorization": self.api_authorization_header,
                    "Accept": "application/json",
                }
              
                payload = {
                    "prompt": prompt, 
                    "cfg_scale": 5,
                    "aspect_ratio": ratio,   
                    "seed": 0,
                    "steps": 50,
                    "negative_prompt": "blurry, extra fingers, low resolution, watermark, text artifacts,distortions,low quality,text on image" 
                }

                response = requests.post(self.image_url, headers=headers, json=payload)
                response.raise_for_status()
                response_body = response.json() 
                image_data = base64.b64decode(response_body["image"]) 
                image = Image.open(BytesIO(image_data))
                return image
            except Exception as e:
                self.logger.error(f"External API generation failed: {e}. Using fallback...")
                return self.generate_fallback(width, height)
        else:
            return self.generate_fallback(width, height)
            pass
    
    def generate_fallback(
        self,
        width: int,
        height: int
    ) -> Image.Image:
        """
        Fallback generator using PIL patterns when API unavailable.
        Creates a branded placeholder image.
        
        Args:
            prompt: Original prompt (used for text overlay)
            width: Image width
            height: Image height
            
        Returns:
            PIL Image 
        """
        image = Image.new('RGB', (width, height), color='#1a1a2e')
        draw = ImageDraw.Draw(image)
        
      
        for i in range(height):
            color_val = int(26 + (i / height) * 20)
            draw.line([(0, i), (width, i)], fill=(color_val, color_val, color_val + 20))
        
       
        try:
          
            font = ImageFont.load_default()   
            text = "[Generated Image]"
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_x = (width - text_width) // 2
            text_y = height // 2
            
            draw.text((text_x, text_y), text, fill='white', font=font)
            
        except Exception:
            pass
        
        return image
    
    def save_image(self, image: Image.Image, output_path: Path, quality: int = 95) -> Path:
        """
        Save image to disk in optimized format.
        
        Args:
            image: PIL Image
            output_path: Destination path
            quality: JPEG quality (if applicable)
            
        Returns:
            Path to saved file
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if output_path.suffix.lower() in ['.jpg', '.jpeg'] and image.mode == 'RGBA':
            background = Image.new('RGB', image.size, (255, 255, 255))
            background.paste(image, mask=image.split()[3])
            image = background
        
        image.save(output_path, quality=quality, optimize=True)
        return output_path
    

    def crop_image(self, image: Image.Image, target_w: int, target_h: int) -> Image.Image: 
        """Crop `image` to the target aspect ratio and resize if necessary.

        The crop is performed centrally, preserving as much original resolution as
        possible. When the cropped area is larger than the requested dimensions it
        will be downscaled with a good resample filter; upscaling is avoided by
        starting with a sufficiently large base image.
        """
        self.logger.info(f"Cropping image to {target_w} , {target_h}...")  
        src_w, src_h = image.size 
        tgt_ratio = target_w / target_h
        src_ratio = src_w / src_h
         
        if src_ratio > tgt_ratio:
            # source is wider than target; crop width
            new_w = int(src_h * tgt_ratio)
            left = (src_w - new_w) // 2
            crop_box = (left, 0, left + new_w, src_h)
        else:
            # source is taller (or equal); crop height 
            new_h = int(src_w / tgt_ratio)
            top = (src_h - new_h) // 2
            crop_box = (0, top, src_w, top + new_h)

        cropped = image.crop(crop_box)
        # resize only if dimensions don't match exactly
        if cropped.size != (target_w, target_h):
            cropped = cropped.resize((target_w, target_h), Image.Resampling.LANCZOS) 
        return cropped



    