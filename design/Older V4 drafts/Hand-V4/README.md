# Gundam Hand V4

Open [the engineering review](index.html) or [the offline calculator](Hand-calculator.html) in Chrome or Edge with WebGL 2. Neither file needs a server. The calculator is self-contained. Extract the entire ZIP to keep the review links together.

Use [Thumb-index-fit.step](cad/Thumb-index-fit.step) for the first assembly check. [Hand-layout.step](cad/Hand-layout.step) is a packaging study that includes scaled middle and little fingers. The STEP exports are static solids in mm. Each adjacent CSV identifies the bodies by export order, centroid and volume. Carrier.step and the distal parts use component axes. Import the assembly for their installed transforms.

## Repeat the study

Run in this directory on a working copy. Rebuilding replaces the generated outputs. The tested environment was Windows, Python 3.10.11 and Node 26.13.1. See requirements.txt and web/package.json. The included inputs retain the prior V3 meshes, one-finger solver, wrist, palm, index stock and archived load definitions. legacy.py overrides the actuator pivots and closed length for Layout B. The two CAD source directories in ../../cad must remain in place. No SolidWorks session is necessary.

~~~powershell
python -m pip install -r requirements.txt
npm install --prefix web
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python geometry.py
python palm.py
python plates.py
python little.py
python flats.py
python validate.py
python contact.py
python stepcheck.py
python assembly.py
python solidcheck.py
python solidcheck.py --layout
python fea.py inputs/palm.step 1.75 v3_refined
python fea.py cad/Palm.step 1.75 v4_refined
python fea.py inputs/palm.step 2.3 v3_fine
python fea.py cad/Palm.step 2.3 v4_fine
python fea.py cad/Palm.step 3.6 v4_coarse
python fea.py cad/Palm.step 1.4 v4_detail
python fea.py cad/Carrier.step 1.55 carrier
python pack.py
node web/test.cjs
~~~

The browser test uses Chrome at the default Windows location. Existing NODE_PATH settings override web/node_modules in pack.py. Meshing can vary between runs and STEP metadata may change hashes. Re-run the simulations after changing geometry. The calculator embeds results and meshes at build time. The review is a snapshot of the delivered runs.

## Reading the evidence

- search.py, optimise.py, aperture.py, can.py and the search CSVs document preliminary screening with simplified or rounded pads. V4Tip.step is the unfinished thumb blank. Use ThumbPad.step and IndexPad.step for the paired flats.
- validate.py uses the finished meshes. checks.json records minimum distances in mm plus the limiting parts and sample. Empty names mean no pair came within the search bound. path.log includes intentional mating surfaces. Adjacent fingers are checked through the sampled closures. Internal four-bar joints, wiring and detailed retention are outside that sweep.
- contact.py projects the convex outlines of the two flats. Its contact.json advances a single finger from each preset while the others hold position. This can produce a smaller gap than the preset. stepcheck.py uses CAD distances at the index pose and selected carrier angles. solidcheck.py checks the exported assemblies at the index pose, rejecting disjoint bounding boxes before computing boolean common volumes. It reports positive volumes above 0.000001 cubic mm. Inspect both overlap and failure lists.
- fea.py uses first order tetrahedra and a linear static solve. reactions.py defines the carrier and servo loads. See the JSON results for the exact file hashes, mesh counts, peak stress locations and iterative residuals. Limitations and assumptions are in index.html.
- The original hardware and the engineering log have not been changed. The STEP exports do not contain mates, motor internals, complete fasteners, wiring or additive manufacturing allowances.
