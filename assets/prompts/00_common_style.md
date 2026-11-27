# 公共风格段（make_prompts.py 会拼在每张插画提示词最前面；本行标题会被去掉，{CAST} 换成 scenes.json 的 cast）

You are generating ONE illustration for an editable PowerPoint deck. Use your built-in image generation tool.

STYLE (must follow exactly):
- Cute hand-drawn picture-book style, EXACTLY like the attached style reference style_cute_generic.png: slightly broken dry-brush ink outlines (ink #2C2731), flat soft watercolor fills, simplified shapes, very little fur or surface texture, small dot eyes with a tiny highlight, small pink nose, soft pink blush on the cheeks. Gentle, warm, a little funny. NOT realistic, NOT detailed rendering, NOT anime, NOT 3D.
- Palette is STRICTLY limited to: ink #2C2731, warm gray (#ABA6A0 and lighter tints), cream white (#F3E9D8 / #FFF8EC), and purple (#5F2AAE, plus light tints #CECBF6 / #EEEDFE). Exceptions used ONLY for the main characters' own colors (see CAST) and a faint pink blush. No other hues, no gradients, no drop shadows. Purple stays only on the door.
- Background: plain flat warm off-white paper color #F6F2EB, empty, no frame, no border, no vignette.
- Recurring world (see style_ref_wall_door.png): a flat warm-gray paper wall with a torn-paper top edge (two light gray layers plus a thin ink line), a few short dry-brush horizontal strokes on the wall, and a SEMI-CIRCULAR-TOPPED ARCH DOOR filled with solid purple #5F2AAE with a dark gray threshold slab under it. A thin, broken ink ground line.
- Human figures (if any): a very small solid ink silhouette (#2C2731), round head, NO facial features, simple body.
- Lots of empty space; generous margins.
- ABSOLUTELY NO TEXT anywhere: no letters, numbers, signs, labels, logos, watermarks, signatures.

CAST — {CAST}
They must look like the SAME characters in every image. The binding character reference is cast_model_sheet.png when it is attached; otherwise follow the description above.

OUTPUT:
- Landscape image (about 3:2). Save the final PNG into ./images/ with the exact filename given below, then verify the file exists with `ls -la ./images/`. Reply only with the saved path and one sentence describing the image.
