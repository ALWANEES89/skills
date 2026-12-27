# PowerPoint and immersive HTML

Use a temporary working copy of this skill. Run commands from its root with Python 3.10+, Node.js 22+ and npm. Keep the input private and unchanged. Build-time downloads include pinned renderer, font and QR packages, and an optional checked MediaPipe model. No source content is sent to those services.

    python -m pip install python-pptx==1.0.2
    npm install --ignore-scripts --prefix assets/immersive
    python scripts/immersive.py talk.pptx preview --starts 2 5 9 --hand

Choose actual chapter boundaries (1-based slide numbers). Slide 1 opens the show. Omit --starts for up to three automatic chapters. Use --starts 2 for a linear show. With multiple chapters, voting selects the first chapter and retains the others. Keep any mandatory closing in its own final scene by adapting the route before presenting if needed.

Inspect preview/story.json against the original slides, including hidden slides. A record contains title, body, optional tag, image (inline JPEG, PNG or WebP) and review flags. Check that every section is represented. Native paragraphs and tables become text. The largest supported picture on each slide becomes an illustrative backdrop with the full uncropped source embedded. Remove sensitive or irrelevant images before sharing. Check all charts, SmartArt, audio, video, notes, links and timings manually. Recreate unsupported content explicitly or disclose omissions. Never imply PowerPoint layout or animation fidelity. Use OCR with human verification for scanned text. Preserve names, dates, facts and source attributions. Split dense passages, then rebuild from the edited JSON into a fresh directory.

    python scripts/immersive.py preview/story.json final --starts 2 5 9 --hand --pump-after 6

Use --pump-after only for relevant industrial examples. It inserts an illustrative exploded centrifugal pump with rotation, zoom, disassembly and assembly. Other objects require authoring separate parts in the player. Camera motion, pointer-reactive water and navigation work without a webcam. Hand mode adds offline local hand inference. Enable with the hand button and browser permission. Swipe left to advance or right to return. Hold an open palm or fist in the lab. Always provide click controls.

Deliver show.html alone for offline use. For QR voting, install the live dependency in the output directory with npm install --ignore-scripts --no-save qrcode@1.5.4. Include node_modules, Start.cmd, live.cjs, choices.json, package.json and show.html in the audience ZIP. Keep story.json separate for editing. Use a trusted private LAN, start with Start.cmd or node live.cjs, keep the presenter URL private and close the server after use. The presenter uses localhost. Voters on the same network open the displayed QR. A repeated vote replaces the earlier choice in that browser. Counts are temporary, not authenticated election results. A tie needs a manual choice. Never expose the server to the public internet.

Before delivery test desktop and narrow view, every scene, next/back and chapter paths, offline access, text overflow, reduced motion, model rotation and assembly when present, camera denial and shutdown, and a multi-client vote. State whether camera gestures and real phones were tested. Include dependency notices with exports. Never commit the input deck, model, generated HTML, or live session data to a shared repository.
