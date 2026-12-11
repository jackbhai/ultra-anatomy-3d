# Kaggle Ultra Cinematic 3D Anatomy — ready pipeline

## Style preset (taiyar)
- 1080x1920 vertical, 30fps, Cycles GPU (OptiX/CUDA auto), OIDN denoise
- AgX Punchy, motion blur, DOF f/2.8 heart par focus
- Cinematic 3-point lighting: warm key, blue rim, cool fill + top light
- Volumetric haze, glare, reflective dark floor, cyan glow disc
- Anatomy materials: SSS skin/muscle/heart/lungs, bone, glowing artery/vein, x-ray glass shell
- Scene: ribcage + spine + lungs (breathing) + beating heart + aorta/coronary vessels
- Camera: -32deg se +32deg slow orbit + smooth push-in

## Kaggle par chalana
1. Kaggle login + phone verify (GPU ke liye zaroori)
2. New Notebook -> Settings -> Accelerator: GPU T4 x2, Internet ON
3. `kaggle_ultra3d.ipynb` upload/import karo, Run All
4. Pehle preview frames (3 stills) check -> phir full render
5. Output zip download

## Sachai / limits
- Ye stylized cinematic anatomy hai, medical-accurate model nahi. Asli organ-accurate
  chahiye to free anatomical model (e.g. BodyParts3D / Z-Anatomy) import karna padega —
  pipeline wahi rahegi, sirf mesh badlega.
- T4 par 128 samples, 180 frames (6 sec) ka andaza: preview ke baad hi pakka time milega.
- Kaggle quota ~30 GPU ghante/week, session max 12 ghante.
