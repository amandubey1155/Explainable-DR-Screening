# Problem Statement

## Background
Diabetic Retinopathy (DR) is a leading cause of preventable blindness among working-age adults with diabetes. High blood sugar damages tiny retinal blood vessels, causing microaneurysms, hemorrhages, exudates, and abnormal new vessel growth.

## Challenges in Rural India
1. **Shortage of Ophthalmologists:** Specialists are heavily concentrated in urban hospitals while rural Primary Health Centres (PHCs) rarely have eye specialists on site.
2. **Late Detection:** Patients often seek care only after noticeable vision loss, when treatment is harder and more expensive.
3. **Lack of Trust in Black-Box AI:** Automated models that output only a label without visual reasoning are hard for healthcare staff to interpret or review.

## Scope of This Prototype
- Five-class severity classification (Classes 0–4) trained on public retinal datasets (starting with APTOS 2019).
- Grad-CAM heatmap overlays showing regions that influenced the model's prediction.
- Synthetic/sample patient data only; clear non-diagnostic screening disclaimers throughout.
