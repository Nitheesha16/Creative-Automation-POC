"""
Text overlay module - adds campaign messages to images.
"""

import os
import textwrap
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image, ImageDraw, ImageFont
from openai import OpenAI
import logging
from .models import ASPECT_RATIOS, AspectRatio


class TextOverlayError(Exception):
    """Exception raised when text overlay fails."""
    pass


class TextOverlay:
    """
    Adds campaign text overlays to images.
    Handles text wrapping, positioning, and styling.
    """
    
    DEFAULT_BG_COLOR = (0, 0, 0, 180) 
    DEFAULT_TEXT_COLOR = (255, 255, 255)

    LANGUAGE_FONTS = {
        'english': [
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "C:\\Windows\\Fonts\\Arial.ttf",
            "./fonts/NotoSans-Regular.ttf",
        ],
        'hindi': [
            "/usr/share/fonts/opentype/noto/NotoSansDevanagari-Regular.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansDevanagari-Bold.ttf",
            "./fonts/NotoSansDevanagari-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        ],
        'telugu': [
            "/usr/share/fonts/opentype/noto/NotoSansTelugu-Regular.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansTelugu-Bold.ttf",
            "./fonts/NotoSansTelugu-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf",
        ],
        'japanese': [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansJP-Regular.otf",
            "/System/Library/Fonts/Hiragino Sans.ttc",
            "./fonts/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansJP-Regular.ttf",
        ],
        'chinese': [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansSC-Regular.otf",
            "./fonts/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansSC-Regular.ttf",
        ],
    } 

    REGION_LANGUAGE_MAP = {
        'india': 'hindi',
        'hyderabad': 'telugu',
        'japan': 'japanese',
        'china': 'chinese',
        'usa': 'english',
        'us': 'english',
        'uk': 'english', 
    }
    
    def __init__(
        self,
        font_path: Optional[str] = None, 
        supported_fonts: Optional[Tuple[str, ...]] = None
    ):
        self.font_path = font_path
        self.api_key =  os.getenv('OPENAI_API_KEY')
        self.api_base_url = os.getenv('OPENAI_API_BASE_URL')  
        self.model = os.getenv('model') 
        self.logger = logging.getLogger(__name__)  
        self.client = OpenAI(api_key=self.api_key, base_url=self.api_base_url)  

        if supported_fonts is None:
            self.supported_fonts = (
                "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",  # Linux Noto
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",      # Linux fallback
                "/System/Library/Fonts/Supplemental/Arial Unicode.ttf", # macOS Unicode
                "/System/Library/Fonts/Helvetica.ttc",                  # macOS
                "/Library/Fonts/Arial Unicode.ttf",                     # macOS
                "C:\\Windows\\Fonts\\arialuni.ttf",                     # Windows Unicode
                "C:\\Windows\\Fonts\\Arial.ttf",                        # Windows
                "./fonts/NotoSans-Regular.ttf",
                "./fonts/NotoSansArabic-Regular.ttf",
                "./fonts/NotoSansDevanagari-Regular.ttf",
                "./fonts/NotoSansCJK-Regular.ttc",  
            )
        else:
            self.supported_fonts = supported_fonts
    
    def detect_language(self, region: str) -> str:
        """Detect language from region."""
        region_lower = region.lower().strip()
        return self.REGION_LANGUAGE_MAP.get(region_lower, 'english')
    
    def change_text_for_region(self, text: str, region: str,language:str) :     

        prompt = f"""
           Rewrite the campaign message for the {language} audience.

            Rules:
            - Output only the rewritten message.
            - Do not include explanations.
            - Do not include quotes.
            - Do not include labels.
            - Keep the same core meaning.

            Message:
            {text}  
            """
        try: 
            response = self.client.chat.completions.create( 
                model=self.model,   
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8
            )
            self.logger.info("Generated ad copy response: %s", response.choices[0].message.content)   
            return response.choices[0].message.content  
        except Exception as e:
            self.logger.error("Error generating ad copy: %s", e) 
            return "Ad copy generation failed."  

    def get_font_for_language(self, size: int, language: str) -> ImageFont.FreeTypeFont: 
        """Get appropriate font for a specific language."""
        language_lower = language.lower()
        
        if language_lower in self.LANGUAGE_FONTS:
            font_paths = self.LANGUAGE_FONTS[language_lower]
        else:
            font_paths = self.LANGUAGE_FONTS['english']
        
        for font_path in font_paths:
            if Path(font_path).exists():
                try:
                    return ImageFont.truetype(font_path, size)
                except Exception as e:
                    self.logger.error(f"Failed to load font {font_path}: {e}")  
                    continue 
    
    def add_text_to_image(
        self,
        image: Image.Image,
        text: str, 
        language: str,
        aspect_ratio: AspectRatio,
        position: str = "bottom",
        brand_colors: Optional[dict] = None
    ) -> Image.Image:
        """
        Add campaign text to an image.
        
        Args:
            image: PIL Image to modify 
            text: Campaign message text
            aspect_ratio: AspectRatio for font sizing
            position: Position of text (top, middle, bottom)
            brand_colors: Optional brand colors dict
            
        Returns:
            Modified PIL Image
        """

        if image.mode != 'RGBA':
            image = image.convert('RGBA')
        width, height = image.size
        
        config = ASPECT_RATIOS[aspect_ratio]
        base_font_size = min(width, height) // 12
        font_size = int(base_font_size * config.font_size_multiplier)
        
        font = self.get_font_for_language(font_size, language)  
        usable_width = int(width * 1.00)
     
        bbox = ImageDraw.Draw(Image.new('RGB', (1, 1))).textbbox((0, 0), "W", font=font)
        char_width = bbox[2] - bbox[0]
        chars_per_line = max(15, usable_width // max(char_width, 1))
        wrapped_text = textwrap.fill(text, width=chars_per_line)
        
        # Create text overlay layer
        overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Calculate text position
        text_bbox = draw.textbbox((0, 0), wrapped_text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]  
        
        text_x = (width - text_width) // 2
        
        if position == "top":
            text_y = int(height * 0.1)
        elif position == "middle":
            text_y = (height - text_height) // 2
        else:  # bottom
            text_y = int(height * 0.75)
        
        # Draw background rectangle
        bg_color = brand_colors.get('background', self.DEFAULT_BG_COLOR) if brand_colors else self.DEFAULT_BG_COLOR
        padding = 20
        
        bg_bbox = (
            text_x - padding,
            text_y - padding,
            text_x + text_width + padding,
            text_y + text_height + padding
        )
        
        # Semi-transparent background
        bg_overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
        bg_draw = ImageDraw.Draw(bg_overlay)
        bg_draw.rectangle(bg_bbox, fill=bg_color)
        
        # Composite background
        image = Image.alpha_composite(image, bg_overlay)
        
        # Draw text
        text_color = brand_colors.get('text', self.DEFAULT_TEXT_COLOR) if brand_colors else self.DEFAULT_TEXT_COLOR
        draw = ImageDraw.Draw(image)
        draw.text((text_x, text_y), wrapped_text, font=font, fill=text_color)
        
        return image 
 