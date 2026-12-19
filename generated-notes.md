# Generated notes

This repository was created with AI assistance (Claude Code, using the `create-bilayers-container`
skill of [bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container), template
tag **v0.2.0**) from the BIAFLOWS workflow
[Neubias-WG5/W_NucleiSegmentation-Stardist](https://github.com/Neubias-WG5/W_NucleiSegmentation-Stardist)
at tag **v1.3.2** (commit `bfd00e2`): a BIAFLOWS `descriptor.json` (cytomine-0.1) and a `BiaflowsJob`
wrapper (`run.py`) around StarDist 0.5.0 with TensorFlow 1.15 and the 2D versatile nuclei models, in a
`python:3.7-stretch` image. It follows the skill's procedure; every file was written from the skill,
its references and the template's own files. Refs NL-BioImaging/biomero-workflows#3.

Updated to template **v0.2.1** (from v0.2.0) on 2026-12-15, also with AI assistance (Claude Code,
following the template's skill and this repository's `update-workflow` skill); see *Template update
v0.2.1* below.

No human review has been recorded yet.

## Tasks performed

| Change | What it does |
|---|---|
| `config.yaml` (new) | Bilayers spec drafted with `bilayers-auto from-biaflows` from the source's `descriptor.json` (re-dumped as JSON first: the drafter parses JSON as YAML and the descriptor is tab-indented). Input `infolder` (`--infolder`, `format: [tiff]`, 2D, grayscale/colour), output `outfolder` (`--outfolder`, `format: [tiff]`, `subtype: [label]`), the four StarDist parameters with the source's ids, defaults and descriptions (`stardist_norm_perc_low` as float 1.0), the reserved `output_labels_only` parameter, citations (StarDist paper, BSD-3-Clause; BIAFLOWS paper, Apache-2.0), `docker_image` `cellularimagingcf/bilayers_stardist:v1.0.0`. |
| `descriptor.json` (not copied) | Left out, so the Slurm client reads `config.yaml`. BiaflowsJob still needs a descriptor in local mode (it types the parameters from it): `biaflows_tool` (template v0.2.1) writes one from `config.yaml` at run time into the work folder. |
| `wrapper.py` | The template's entrypoint with the tool hook `biaflows_tool(["python", "/app/biaflows/run.py"])`. Since template v0.2.1 `biaflows_tool` itself writes the descriptor from `config.yaml` (without the reserved `output_labels_only`) into the work folder, passes it with `--descriptor`, and runs the wrapper with `HOME` in the work folder (BIAFLOWS' `prepare_data` creates `$HOME/standalone/tmp`, Keras/matplotlib their config folders): `python /app/biaflows/run.py --descriptor <file> --infolder --outfolder --gtfolder --local -nmc --<id> <value>`. The models are read from `/models`, not from `HOME`. |
| `biaflows/run.py`, `models/`, `LICENSE` | The source's wrapper, its two pre-trained models (config, thresholds, weights) and its Apache-2.0 licence, unchanged (`models/2D_versatile_*/` as the source's Dockerfile puts them in `/models`). |
| `Dockerfile` | The template's Dockerfile. Base `python:3.7-bullseye` (pinned by digest) instead of the source's `python:3.7-stretch`: bilayers_auto's Python 3.12 environment needs glibc >= 2.28 for its binary wheels (e.g. openslide-bin, numpy 2), stretch has 2.24, so it cannot be built there. Debian packages from the base image's own snapshot (snapshot.debian.org, 2023-09-19), since bullseye's mirrors are past support and were inconsistent (404s). Tool layer: `libgeos-dev`; the Cytomine client v2.7.3 and BIAFLOWS utilities v0.9.2 from their git tags; every other package at the exact version of the original image (`requirements-tool.txt`, its `pip freeze`); StarDist 0.5.0 installed in a second step (a source distribution whose `setup.py` imports numpy, as in the source); `imagecodecs==2020.12.24` added, the only addition, so tifffile 2021.2.26 can decode the LZW-compressed OME-TIFF that OME-Zarr inputs are converted to; the models and `run.py`. The BIAFLOWS utilities' metric binaries are not installed (metrics are not computed, `-nmc`). Bilayers layer: uv 0.9.30 (binary from its official image, pinned by digest; no uv release installs with pip on Python 3.7) makes `/opt/bilayers` (Python 3.12.12) with `bilayers-auto-container@v0.2.1` (v0.2.0 when created); entrypoint `/opt/bilayers/bin/python /app/wrapper.py`. OCI labels with the generated-with notice. `PIP_DEFAULT_TIMEOUT=120` against a PyPI read timeout seen while building. |
| `requirements-tool.txt` (new) | The `pip freeze` of `neubiaswg5/w_nucleisegmentation-stardist:v1.3.2` (Python 3.7.10), without the two git-installed packages. The rebuilt image's freeze equals it (apart from those two being recorded as git URLs, and imagecodecs). |
| `run.sh`, `.gitattributes` | The template's `run.sh` with `--infolder`/`--outfolder`; executable, LF line endings. |
| `tests/test_workflow.py`, `pytest.ini`, `requirements-dev.txt` | Validation (bilayers + the Slurm client's parser), the Slurm client's arguments (`contract.slurm_argv`) and the resulting values, the BIAFLOWS call (arguments, descriptor content and types, `HOME` of the tool's process) with `subprocess.run` mocked, Dockerfile checks (entrypoint, fully qualified `FROM` and `COPY --from` images, no `USER`, one template tag), no descriptor, the test data; `container` tests: the image reproduces the reference run on the OME-Zarr test image within the margins (Dice >= 0.9, object count within 5%), and writes the labels into the image copy with `output_labels_only=false`, with the image's pixel size (a copy of the test image given 0.325 µm). |
| `tests/data/` | Test input (OME-Zarr) and the expected labels from the original container (see Test data). |
| `.github/workflows/ci.yml` | Validate + `pytest -m "not container"` on Python 3.12 (pip cache on `requirements-dev.txt`). |
| `.github/workflows/release.yml`, `.claude/skills/{update,release}-workflow/` | Copied verbatim from the template's `workflow-files/`; `PUBLISH: "true"` (Docker Hub, `cellularimagingcf`). |
| `.claude/skills/workflow-outputs/SKILL.md` | What the outputs hold, the output folder, how they relate, and a loader tested on the test runs' output folders. |
| `notebooks/read-outputs.ipynb` | The template's notebook with this workflow's loader and an analysis (nuclei per image, areas, label images); executed on the test runs' output folders (both `output_labels_only` modes), committed without outputs. |
| `README.md`, `.gitignore`, `.dockerignore` | Description, credit, parameters, *Run it yourself*, Slurm, release and development notes. |

## Test data

From the source tool: the source workflow has no test data, so StarDist's own bundled example image
was used (`img2d.tif`, 2018 Data Science Bowl, CC0; see `tests/data/README.md`), as OME-Zarr in
`tests/data/in`. Expected output: a **reference run of the original container**
`neubiaswg5/w_nucleisegmentation-stardist:v1.3.2` (BIAFLOWS local mode, default values) on the same
image as TIFF, in `tests/data/expected`.

Results are checked within margins (result quality, not identity): label images by foreground Dice
(min 0.9) and object count (within 5%, `--count-rtol` 0.05). Whether a result is also exactly equal to
the reference is noted as information only.

| Check | Input | Values | Result |
|---|---|---|---|
| `pytest -m container` / `bilayers-auto container-test` | OME-Zarr (converted to OME-TIFF) | defaults | Dice 1.000, 120/120 nuclei (margin ± 6); also pixel-identical to the reference |
| same, `output_labels_only=false` | OME-Zarr, pixel size set to 0.325 µm | defaults | labels in `nuclei2d.ome.zarr/labels/nuclei2d` (NGFF `image-label`) with the image's scale (0.325 µm Y/X, template v0.2.1), Dice 1.000, 120/120; also pixel-identical |
| `run.sh` | TIFF (v0.2.0), OME-Zarr (v0.2.1) | defaults | Dice 1.000, 120/120, pixel-identical |
| `run.sh` vs a second reference run | OME-Zarr | `prob_t 0.7, nms_t 0.3, perc 2/99` | Dice 1.000, 113/113, pixel-identical |
| `run.sh --params params.yaml`, `OUTPUT_FORMAT=zarr` | OME-Zarr | README example / defaults | ran; OME-Zarr labels identical to the reference |
| Read-only root, user 12345, `HOME=/nonexistent` (as Singularity) | OME-Zarr | defaults | ran, same outputs |

The first three and the last were run again with template v0.2.1 (the others only with v0.2.0, whose
tool call was the same).

## Template update v0.2.1

| Change | What it does |
|---|---|
| `Dockerfile`, `requirements-dev.txt` | `bilayers-auto-container` pinned to **v0.2.1** (was v0.2.0). The Dockerfile already follows the skill's recipes for old base images (uv binary copied from its image on Python 3.7, a glibc >= 2.28 base: bullseye, apt from the base image's snapshot; the image's pip is recent, so `PIP_NO_CACHE_DIR=1` stays). |
| `wrapper.py` | The workarounds removed: writing the descriptor by hand (`descriptor_from_bilayers` filtered by `RESERVED_PARAMS`), setting `HOME` in the entrypoint's own environment and adding `--descriptor`; plain `biaflows_tool([...])`, which does all of this since v0.2.1 (`HOME` now only for the tool's process). The models are loaded from `/models`, so nothing the image keeps under `HOME` is needed. |
| `tests/test_workflow.py` | The container tests check the results within the margins (`container_test` with `min_dice` 0.9 and `count_rtol` 0.05, `compare_images` for the labels inside the image copy) instead of pixel-identical asserts; the image-copy test gives a copy of the test image a 0.325 µm pixel size and checks that the labels get it; the BIAFLOWS-call test reads the descriptor from `biaflows-descriptor.json` and `HOME` from the tool's environment. |
| `.claude/skills/update-workflow/` | Copied verbatim from the template's v0.2.1 `workflow-files/` (results within margins); `release.yml` and the `release-workflow` skill were unchanged (`PUBLISH: "true"` kept). |
| `.claude/skills/workflow-outputs/`, `README.md` | Labels inside the image copy now have the image's pixel size; template links to v0.2.1. |

Output: unchanged for the standalone labels (pixel-identical to the v0.2.0 image and the reference);
with `output_labels_only=false` the labels now carry the image's pixel size and origin instead of
scale 1.

## Verified

- `bilayers-auto validate config.yaml --slurm`; `bilayers-auto command` (bilayers-style command; the
  BIAFLOWS-style call that actually runs is checked by `test_biaflows_call` and seen in the container logs).
- `pytest -m "not container"` (10 tests) and `pytest -m container` (2 tests) pass (template v0.2.1).
- The container on OME-Zarr and TIFF input, laid out like a Slurm job with the Slurm client's own
  arguments, reproduces the original container (default and non-default values; exactly, in fact), in
  both `output_labels_only` modes; RO-Crate written (config, parameters, input referenced, output listed);
  no input copy in the output by default.
- Runs with a read-only image as an arbitrary user without a usable `HOME`.
- The rebuilt tool environment equals the original image's (`pip freeze`), plus imagecodecs.
- The `workflow-outputs` loader and the notebook on the kept output folders (re-run with v0.2.1 on both
  `output_labels_only` modes).

## Still to verify

- On a real Slurm cluster with Singularity/Apptainer and with BIOMERO's import (only emulated here).
- Images exported from OMERO in practice (axes, multi-channel): only the first plane is segmented
  (seen with a 2-channel test image); an RGB H&E image exported as channel planes gets the fluorescence
  model on its first channel (seen in one run), so the H&E model is effectively only used for
  interleaved-RGB TIFF input.
- GPU: not used (TensorFlow 1.15 CPU, as the source).
- The image has not been published yet (needs the Docker Hub secrets, then the Release workflow).

## Known limitations (template v0.2.1)

- The standalone label TIFF has no pixel size (the tool writes none); labels written inside the image
  copy (`output_labels_only` off) get the image's pixel size (fixed in template v0.2.1).

## Template update v0.3.0 (2026-12-19)

[v0.3.0](https://github.com/NL-BioImaging/bilayers-auto-container/releases/tag/v0.3.0) lets `--params` take an
earlier run's `parameters.yaml` or output folder, to run again with its values (command line arguments still
win; the output folder is the new run's), refuses a params file's unknown keys or invalid options with every
problem listed, and takes bilayers' `secret` parameters only from the environment (this workflow has none).
The tool layer and its results are unchanged.

| What | Change |
|---|---|
| `Dockerfile`, `requirements-dev.txt` | `bilayers-auto-container` pinned to **v0.3.0** (was v0.2.1). |
| `run.sh` | `--params` also takes an earlier run's output folder, mounted read-only for the container. |
| `README.md` | The README's *Run it yourself* says how to run again with an earlier run's values; the container contract link points to v0.3.0. |

Verified: `bilayers-auto validate config.yaml --slurm` and `pytest -m "not container"` pass with v0.3.0. Not
run locally: `pytest -m container` and `run.sh` (Docker was not running); the Release workflow runs the
container test on the rebuilt image before it publishes it.
