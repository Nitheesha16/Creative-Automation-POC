# Creative Automation Pipeline

This project is a proof-of-concept (POC) pipeline for automating creative asset generation for social ad campaigns.
It leverages GenAI model(Stable Diffusion) to generate hero images, applies localized text overlays, and handles multiple aspect ratios.

The pipeline is designed to validate inputs, reuse existing assets, and generate new creative content efficiently.


## Overview


 This tool automates the creation of localized social ad campaign assets from campaign briefs. It handles:

 - Asset Management: Reuses existing images if available or generates new ones via GenAI (Stable Diffusion). 

 - Multi-Aspect Ratio Output: Produces images for Instagram Feed (1:1), Stories / Reels (9:16), and Banners / LinkedIn (16:9).

 - Text Overlay: Adds campaign messages with semi-transparent backgrounds and regional fonts.

 - Localization: Supports multiple languages based on region, including English, Hindi, Telugu, Japanese, and Chinese.

 - Local Storage: Saves outputs in organized folders by product and aspect ratio.

 - Fallback Mechanism: Uses PIL-generated placeholder images when API access is unavailable.



## Quick Start

## 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Optional: Set "stable_diffusion image url","Image authorization header" environment variables for  image generation.
Falls back to PIL-generated placeholders if not available.

Text Generetaion : set "OPENAI_API_KEY" , "OPENAI_API_BASE_URL", "model" environment variables for multilanguage text changes

### 2. Run the Pipeline

```bash
python3 run_pipeline.py --brief examples/sample_campaign.yaml 
```
or 

```bash
python3 run_pipeline.py --brief examples/sample_campaign.json
```

### 3. Check Output

Generated assets are organized as:

```
output/
└── summer_refresh_campaign/
    ├── organic_citrus_serum/
    │   ├── 1x1/
    │   │   └── organic_citrus_serum_1x1.png
    │   ├── 9x16/
    │   │   └── organic_citrus_serum_9x16.png
    │   └── 16x9/
    │       └── organic_citrus_serum_16x9.png
    └── herbal_green_tea_mask/
        └── ...
```

## Architecture

### Core Modules

| Module | Purpose |
|--------|---------|
| `models.py` | Pydantic data models for type-safe campaign briefs and aspect ratios|
| `campaign_loader.py` | YAML/JSON parser with validation |
| `asset_manager.py` | Local asset discovery & path management |
| `image_generator.py` | Generates hero images via GenAI or fallback PIL placeholders | 
| `text_overlay.py` | Adds localized text overlays with brand-compliant colors and fonts |
| `compliance_checker.py` | checks for brand colors and prohibited words |
| `pipeline.py` | Main orchestrator: validates input, manages assets, generates images, applies text overlays |
|

### Data Flow

```
Campaign Brief (YAML/JSON) 
    ↓
Loader → Validation
    ↓
Asset Manager (scan existing)
    ↓
For each missing asset:
  → Generate image (STABLE DIFFUSION / Fallback)
  → Change text based on region given
  → Add text overlay
  → Compliance check
  → Logs warnings and errors during generation.
  → Save to output
    ↓
Organized output folder
```

## Campaign Brief Format

```yaml
campaign_name: "Summer Campaign"
target_region: "North America"
target_audience: "Health-conscious millennials"
campaign_message: "Refresh your routine"

products:
  - name: "Product Name"
    description: "Detailed description for image generation"
    brand_guidelines:
      primary_color: "#FF6B35"

style_preferences:
  mood: "bright, energizing"
  color_scheme: "warm oranges, clean whites"
``` 


## Design Decisions 

1. **Pydantic Models**: Strong typing prevents runtime errors, self-documenting
2. **Modular Architecture**: Easy to swap components (swap Stable Diffusion for Dalle, local for cloud) 
3. **Fallback Strategy**: PIL placeholders prevent the pipeline from failing if GenAI API is unavailable.
4. **Aspect Ratios & Cropping**: Central crop ensures main subject is preserved; resized to requested ratio.
5. **Localization & Fonts:**: Region → language mapping with language-specific font selection.
6. **Text Overlay** : Semi-transparent background using RGBA; dynamically calculates font size and wrapping.


## Limitations

- **GenAI Quality**: GenAI quality depends on API key availability. Placeholder images generated via PIL are simple and not photorealistic.
- **No Real-time Preview**: CLI tool only; would need web UI for preview
- **Local Storage**: No cloud sync in POC
- **Compliance Checks** : Basic legal check implementation
 


