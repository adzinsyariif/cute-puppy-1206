# Strategy — Draw the Cutest Puppy

The judge compares two puppy images and picks the cuter one at first glance,
then weighs craft, originality, and theme fit. So the drawing optimizes for
instant "aww" before anything else:

1. **Cuteness first.** Classic kawaii proportions: an oversized round head on a
   small chubby body, huge glossy eyes with double highlights, a tiny nose and
   mouth, pink blush cheeks, and floppy ears. The puppy faces the viewer
   directly so the charm lands in one glance.
2. **Craft.** A pastel gradient backdrop with a mint halo circle frames the
   puppy like a portrait, a soft ground shadow grounds it, and a caramel eye
   patch, forehead tuft, toe beans, and a curled tail add finished detail.
   Flat vector-style shapes with layered shading keep every edge clean at
   1024×1024.
3. **Originality.** Two small story props: a coral collar with a gold heart
   tag, and a lavender butterfly that just landed on the puppy's nose — a
   distinctive, memorable moment instead of a generic puppy clip-art.
4. **Fit.** One puppy, drawn entirely with code (scanline shapes, no photos,
   no assets), written as a single PNG to `/output/entry.png` within the
   gate caps (1024×1024, under 1 MiB).

Implementation: pure Python 3 standard library only (the sandbox image has no
PIL), so the program rasterizes ellipses, polygons, and thick strokes into an
RGB framebuffer and encodes the PNG itself with `zlib`/`struct`. Deterministic
output, no network, no files read.
