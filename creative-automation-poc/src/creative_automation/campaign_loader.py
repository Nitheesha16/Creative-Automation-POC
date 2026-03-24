"""
Campaign brief loader - parses YAML/JSON campaign briefs.
"""

import json
import yaml
from pathlib import Path
from typing import Union

from .models import CampaignBrief


class CampaignLoaderError(Exception):
    """Exception raised when campaign loading fails."""
    pass


def load_campaign_brief(file_path: Union[str, Path]) -> CampaignBrief:
    """
    Load a campaign brief from YAML or JSON file.
    
    Args:
        file_path: Path to the campaign brief file
        
    Returns:
        CampaignBrief: Parsed campaign brief model
        
    Raises:
        CampaignLoaderError: If file cannot be loaded or parsed
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        raise CampaignLoaderError(f"Campaign brief not found: {file_path}")
    
    try:
        content = file_path.read_text(encoding='utf-8')
        
        if file_path.suffix.lower() in ['.yaml', '.yml']:
            data = yaml.safe_load(content)
        elif file_path.suffix.lower() == '.json':
            data = json.loads(content)
        else:
            raise CampaignLoaderError(
                f"Unsupported file format: {file_path.suffix}. "
                "Supported: .yaml, .yml, .json"
            )
        
        if 'products' in data and isinstance(data['products'], list):
            products = []
            for prod in data['products']:
                if isinstance(prod, str):
                    products.append({
                        'name': prod,
                        'description': f'Product: {prod}'
                    })

                else:
                    products.append(prod)
            data['products'] = products
        
        return CampaignBrief(**data)
        
    except yaml.YAMLError as e:
        raise CampaignLoaderError(f"Failed to parse YAML: {e}")
    except json.JSONDecodeError as e:
        raise CampaignLoaderError(f"Failed to parse JSON: {e}")
    except Exception as e:
        raise CampaignLoaderError(f"Failed to load campaign brief: {e}")


def validate_campaign_brief(brief: CampaignBrief) -> list[str]:
    """
    Validate a campaign brief for completeness.
    
    Args:
        brief: CampaignBrief to validate
        
    Returns:
        list: List of validation warnings
    """
    warnings = []
    
    if len(brief.products) < 1:
        warnings.append(
            f"Campaign has only {len(brief.products)} product(s). "
            "Typical campaigns have 2+ products."
        )
    
    for product in brief.products:
        if not product.brand_guidelines:
            warnings.append(
                f"Product '{product.name}' has no brand guidelines. " 
                "Using default settings."
            )
    
    if len(brief.campaign_message) > 100:
        warnings.append(
            f"Campaign message is {len(brief.campaign_message)} chars. "
            "Consider shorter text for social media."
        )
     
    return warnings
