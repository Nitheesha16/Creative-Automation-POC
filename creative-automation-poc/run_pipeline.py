import argparse
import json
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from creative_automation import load_campaign_brief, CreativeAutomationPipeline
from creative_automation.models import AspectRatio
from dotenv import load_dotenv
load_dotenv()  

def setup_logging():
    """Configure logging.""" 
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Creative Automation Pipeline - Generate social media ad assets'
    )
    parser.add_argument(
        '--brief', '-b',
        required=True,
        help='Path to campaign brief file (YAML or JSON)'
    )
    parser.add_argument(
        '--input', '-i',
        default='input_assets',
        help='Directory for existing assets (default: input_assets)' 
    )
    parser.add_argument(
        '--output', '-o',
        default='output', 
        help='Directory for generated assets (default: output)'
    )
    parser.add_argument(
        '--ratios', '-r',
        choices=['1:1', '9:16', '16:9', 'all'],
        default='all',
        help='Aspect ratios to generate (default: all)'
    ) 
    parser.add_argument(
        '--api-key',
        default=os.getenv('OPENAI_API_KEY'),
        help='OpenAI API key (or set OPENAI_API_KEY env var)'
    )
    parser.add_argument(
        '--image-url',
        default=os.getenv('IMAGE_URL'), 
        help='URL for the image generation API '
    ) 
    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()
    setup_logging()
    logger = logging.getLogger(__name__)
    brief_path = Path(args.brief) 
    if not brief_path.exists():
        logger.error(f"Error: Campaign brief not found: {brief_path}")
        sys.exit(1)

    try:
        brief = load_campaign_brief(brief_path)
    except Exception as e:
        logger.error(f"Error loading brief: {e}") 
        sys.exit(1)
    
    aspect_ratios = list(AspectRatio) if args.ratios == 'all' else [
        AspectRatio(r) for r in args.ratios.split(',')
    ]
    
    for p in brief.products:
        logger.info(f"   - {p.name}: {p.description}")
    logger.info(f"Aspect ratios: {[r.value for r in aspect_ratios]}")
    
    logger.info("Running pipeline...")
    logger.info("─" * 50)
    
    pipeline = CreativeAutomationPipeline(
        input_path=Path(args.input),
        output_path=Path(args.output),
        openai_api_key=args.api_key,
        image_url=args.image_url,
        aspect_ratios=aspect_ratios 
    )
    
    result = pipeline.run(brief)

    if result.success:
        logger.info(f"SUCCESS - Generated {len(result.generated_assets)} assets")
        
        for asset in result.generated_assets:
            logger.info(f"Image {asset.product_name} - {asset.aspect_ratio.value}")
            logger.info(f" file_path:{asset.file_path}")
            if asset.metadata.get('used_existing'):
                logger.info(f" Source: {asset.metadata.get('source', 'existing')}")
            else:
                logger.info(f" Source: Generated via GenAI")
    else:
        logger.error(f" PARTIAL FAILURE")
        logger.error(f"   Generated: {len(result.generated_assets)} assets")

    if result.warnings:
        logger.warning(f"Warnings ({len(result.warnings)}):")
        for w in result.warnings[:5]:  
            logger.info(f"   - {w}")
        if len(result.warnings) > 5:
            logger.info(f"   ... and {len(result.warnings) - 5} more")
    
    if result.errors:
        logger.error(f"Errors ({len(result.errors)}):")
        for e in result.errors[:5]:
            logger.error(f"   - {e}")
        if len(result.errors) > 5:
            logger.info(f"   ... and {len(result.errors) - 5} more")
        logger.info(f"Check logs for details")
    
    
    report_path = Path(args.output) / brief.campaign_name / "pipeline_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    
    report_data = {
        "campaign": result.campaign_name,
        "success": result.success,
        "assets_generated": len(result.generated_assets),
        "warnings": result.warnings,
        "errors": result.errors,
        "generated_files": [
            {
                "product": a.product_name,
                "ratio": a.aspect_ratio.value,
                "path": str(a.file_path)
            }
            for a in result.generated_assets
        ]
    }
    
    with open(report_path, 'w') as f:
        json.dump(report_data, f, indent=2)
    
    logger.info(f"Report saved: {report_path}") 
    
    sys.exit(0 if result.success else 1)
 

if __name__ == "__main__":
    main()
