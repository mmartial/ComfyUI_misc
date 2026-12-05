<h1>ComfyUI "Combined Workflow"</h1>

# Workflows

## "combined"

This is the primary image generator that has supports for multiple image models for sampling (with about 500 custom nodes)
The workflow include an optional model resampler, VOSR2 upscalers, and Face and Eyes detailers.
See the embedded `READ ME FIRST` for usage details.

FYSA: list (and count) of used custom nodes:

```bash
❯ fgrep cnr_id gkr_9.8_combined.json | tr '[:upper:]' '[:lower:]' | tr -s " " | sort | cut -d ":" -f 2 | uniq -c
   1  "bkwildcards",
   1  "cg-image-filter",
 338  "comfy-core",
  22  "comfy-image-saver",
   4  "comfy-mtb",
  51  "comfyliterals",
   1  "comfyui_controlnet_aux",
   9  "comfyui_essentials",
   6  "comfyui_lc_maskmaker_nodes",
 110  "comfyui_lc123_nodes",
   2  "comfyui_ultimatesdupscale",
   1  "comfyui-ai-prompt-editor",
  46  "comfyui-crystools",
   9  "comfyui-custom-scripts",
  26  "comfyui-easy-use",
   7  "comfyui-fbcnn",
  13  "comfyui-image-saver",
   1  "comfyui-impact-pack",
  49  "comfyui-kjnodes",
  76  "comfyui-lora-manager",
   2  "comfyui-qwenvl",
   2  "comfyui-rmbg",
  12  "kikotools",
   8  "openai-api",
  32  "rgthree-comfy",
   1  "sd-comfyui-style-organizer",
```

## "ModelTools"

Designed to be used with the original generation model, this workflow provide acces to 2x Model resamplers, an Inpainting detailers, SAM detailers with small/large distinction and a final VOSR2 upscaler (about 250 custom nodes).
See the embedded `READ ME FIRST` for usage details.

FYSA: list (and count) of used custom nodes:

```bash
❯ fgrep cnr_id gkr_9.8_ModelTools.json | tr '[:upper:]' '[:lower:]' | tr -s " " | sort | cut -d ":" -f 2 | uniq -c
   1  "cg-image-filter",
  62  "comfy-core",
   4  "comfy-image-saver",
   3  "comfy-mtb",
   5  "comfyliterals",
   1  "comfyui_essentials",
   1  "comfyui_lc_maskmaker_nodes",
  32  "comfyui_lc123_nodes",
   2  "comfyui_ultimatesdupscale",
   4  "comfyui-crystools",
   8  "comfyui-custom-scripts",
   1  "comfyui-detail-daemon",
  43  "comfyui-easy-use",
   3  "comfyui-fbcnn",
   8  "comfyui-image-saver",
  15  "comfyui-impact-pack",
  12  "comfyui-kjnodes",
   9  "comfyui-lora-manager",
   1  "comfyui-rmbg",
   1  "kikotools",
  18  "rgthree-comfy",
```

## "AltModelResampler"

Designed to be used with any image, this workflow will allow resampling of the intput image usign Flux1.D or Krea2 with some LoRAs and can create very different results from the source image (about 200 custom nodes).
See the embedded `READ ME FIRST` for usage details.

```bash
❯ fgrep cnr_id gkr_9.8_AltModelResampler.json | tr '[:upper:]' '[:lower:]' | tr -s " " | sort | cut -d ":" -f 2 | uniq -c
  52  "comfy-core",
   1  "comfy-mtb",
  12  "comfyliterals",
   1  "comfyui_controlnet_aux",
   1  "comfyui_essentials",
   1  "comfyui_lc_maskmaker_nodes",
  23  "comfyui_lc123_nodes",
   6  "comfyui-crystools",
   6  "comfyui-custom-scripts",
   1  "comfyui-detail-daemon",
   6  "comfyui-easy-use",
   2  "comfyui-fbcnn",
   7  "comfyui-image-saver",
   4  "comfyui-impact-pack",
  17  "comfyui-kjnodes",
  13  "comfyui-lora-manager",
   2  "contextanchoredtilerefine",
   5  "rgthree-comfy",
```
