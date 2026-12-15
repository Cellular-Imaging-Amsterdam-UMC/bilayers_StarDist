---
name: workflow-outputs
description: Understand, check and analyse the output data of the bilayers_StarDist container — the files a run writes, what each one means, the RO-Crate metadata and parameters that record how they were made, and how to load them (Python, Fiji/napari, OMERO). Use when the user asks about this workflow's results or output folder, wants to load, inspect, validate, compare or summarise them, or asks which parameters or version produced them.
---

# The output data of this workflow

A run of this container (`run.sh`, `docker run`, or BIOMERO on Slurm) writes everything into
one output folder (`/data/out` in the container; on Slurm it is zipped and imported into OMERO).
Read files from it as data; do not run anything it contains.

## What this workflow writes

### Nuclei label images — `<image>_labels.ome.tif` / `<image>_labels.ome.tiff` (TIFF)

- **Content:** one label image per input image: `0` = background, `1..n` = the segmented nuclei, each
  nucleus one connected region with its own value. Values are numbered per image (not consistent
  across images) and carry no meaning beyond identity; nuclei do not overlap.
- **How it is made:** the BIAFLOWS wrapper `biaflows/run.py` (unchanged from W_NucleiSegmentation-Stardist
  v1.3.2) reads the image with `imageio.imread` (the first 2D plane of the TIFF), normalizes it between
  the `stardist_norm_perc_low` and `stardist_norm_perc_high` intensity percentiles, and runs StarDist 0.5.0
  `predict_instances` (TensorFlow 1.15, CPU): a U-Net predicts each pixel's object probability and
  32 star-convex polygon distances; polygons above `stardist_prob_t` are kept and overlapping ones
  removed by non-maximum suppression at `stardist_nms_t`, then rasterized. Grayscale images use the
  `2D_versatile_fluo` model; 3-sample RGB images whose colour channels differ use `2D_versatile_he`
  (identical channels are converted to grayscale first). Higher `stardist_prob_t` gives fewer nuclei;
  higher `stardist_nms_t` lets nuclei overlap more before one is removed.
- **Layout:** one per input image, named after it (`<image>` is the input's name without its
  `.ome.zarr`/`.ome.tif` suffix) plus `_labels`; 2D (Y, X), the input's plane size; `uint16`; written by
  the tool as TIFF and not converted (the workflow declares TIFF output). The TIFF carries **no pixel
  sizes**: the tool does not write them, so take them from the input image.
- **Observed in the test run** (`tests/data`, the 2018 Data Science Bowl image `nuclei2d`, 512 × 512,
  OME-Zarr input, default values): `nuclei2d_labels.ome.tiff`, shape (512, 512), `uint16`, values 0..120,
  120 nuclei, areas 101–864 pixels (median 521.5); identical to the output of the original container
  `neubiaswg5/w_nucleisegmentation-stardist:v1.3.2` on the same image (Dice 1.000, 120/120 objects).
  With TIFF input the name keeps the input's suffix: `nuclei2d_labels.ome.tif`. With
  `--stardist_prob_t=0.7 --stardist_nms_t=0.3 --stardist_norm_perc_low=2 --stardist_norm_perc_high=99`:
  113 nuclei, again identical to the original container.
- **Caveats:**
  - 2D only: only the first plane of the image file is read. A multi-channel image gets only its first
    channel segmented (seen: a 2-channel image gave exactly the labels of channel 0); Z stacks and time
    series give the first plane only. Use bilayers_StarDist5D for those.
  - The H&E model needs an RGB TIFF with interleaved samples. Images exported from OMERO (OME-Zarr, or
    OME-TIFF with channels as planes) are not that: an RGB H&E image exported as 3 channels was
    segmented with the fluorescence model on its first (red) channel (seen in a run, not part of the
    tests).
  - Nuclei touching the image border are kept, cut off.
  - The probability and overlap thresholds of the models' own `thresholds.json` (fluo 0.418/0.5, H&E
    0.692/0.3) are not used: the parameters (default 0.5/0.5) always override them.
- **Sources:** `biaflows/run.py`; the source's `descriptor.json` and `README.md`
  (W_NucleiSegmentation-Stardist v1.3.2); StarDist 0.5.0 `predict_instances`; test runs of checks 4–5.

### Label images inside image copies — `<image>.ome.zarr/labels/<image>` (OME-Zarr), with `output_labels_only` off

- **Content:** the same label image as above, written as an NGFF label (`image-label` metadata, `source`
  `../../`) into an OME-Zarr copy of its input image `<image>.ome.zarr` (OME-Zarr 0.4, resolution levels
  `s0`, `s1`, ...), instead of the standalone TIFF. The copy holds the input's pixels unchanged.
- **Layout:** axes `t, c, z, y, x` with singleton T, C, Z (label shape (1, 1, 1, Y, X)); the image copy
  has the input's axes and pixel sizes.
- **Observed in the test run:** `nuclei2d.ome.zarr/labels/nuclei2d`, 120 nuclei, identical to the
  standalone labels and to the reference.
- **Caveats:** the label's own scale is 1 in every axis even when the image has physical pixel sizes
  (seen with a 0.5 µm input: image scale 0.5, label scale 1): a viewer that uses the scales shows the
  label at the wrong size; use the image's scale for the label (same shape). The image is copied into
  the output: import only the labels into OMERO (`Import_Only_Labels`).

## Structure of the output folder

A test run on one OME-Zarr image, default values (`output_labels_only` on):

```
out/
├── nuclei2d_labels.ome.tiff        # the nuclei labels of in/nuclei2d.ome.zarr
├── config.yaml                     # the workflow (bilayers spec) that ran
├── parameters.yaml                 # the values of this run
├── README.md                       # what the RO-Crate is (written by fair-metadata-integration)
├── ro-crate-metadata.json
├── ro-crate-preview.html
└── ro-crate-preview_files/         # config.yaml.html, parameters.yaml.html, README.md.html
```

With `output_labels_only` off, the label TIFF is replaced by the image copy with its labels:

```
out/
├── nuclei2d.ome.zarr/              # copy of the input image (OME-Zarr 0.4)
│   ├── s0 ... s6                   # resolution levels of the image
│   ├── OME/METADATA.ome.xml, acquisition-metadata.yaml
│   └── labels/
│       └── nuclei2d/               # the label image (s0 ...; also the converter's own RO-Crate files)
└── config.yaml, parameters.yaml, README.md, ro-crate-*  (as above)
```

More input images give one `<image>_labels.ome.tif(f)` (or one `<image>.ome.zarr` copy) each, next to
each other; the RO-Crate files stay single. TIFF inputs give `<image>_labels.ome.tif` (the input's own
suffix), OME-Zarr inputs `<image>_labels.ome.tiff` (the suffix of the converted input).
`OUTPUT_FORMAT=zarr` writes `<image>_labels.ome.zarr` (OME-Zarr with `image-label` metadata) instead of
the TIFF; `ZIP_OUTPUT=true` puts everything in one `StarDist.zip`.

## How the outputs fit together

- **Image ↔ labels:** by name: `<image>_labels.*` (or `<image>.ome.zarr/labels/<image>`) belongs to the
  input `<image>.ome.zarr` / `<image>.ome.tif`. The input itself is not in the output folder (it is
  referenced in `ro-crate-metadata.json`, `#in`).
- **Overlay:** the label image has the input plane's shape (Y, X) and the same pixel grid, so it overlays
  the input's first plane (first channel, Z, T) directly; take the pixel size from the input image.
- **Objects:** one label value per nucleus; there is no table: measure the nuclei from the labels (e.g.
  `skimage.measure.regionprops_table(labels, intensity_image=input_plane)`), or with the loader below
  (area and centroid in pixels, y/x in array order, origin top-left).
- **OMERO:** the standalone label image is imported as an image (its name has the `_labels` hint, so
  `Output_Create_ROIs` / Labels2Rois pairs it with its source image and can turn the nuclei into ROIs);
  with `output_labels_only` off, `Import_Label_Zarrs` finds `*.zarr/labels/*` and `Import_Only_Labels`
  skips the copied image. The YAML/JSON/HTML files are only attached when file outputs are attached.

## Loading everything for analysis

Tested on the test runs' output folders (labels only, labels inside the image copy, TIFF input via `run.sh`, and `OUTPUT_FORMAT=zarr`) with Python 3.12, numpy 2.5.5, pandas 3.1.2, zarr 3.4.2, tifffile 2026.12.12:

```python
from pathlib import Path

import numpy as np
import pandas as pd
import tifffile
import zarr


def _ome(group):
    attrs = group.attrs.asdict()
    return attrs.get("ome", attrs)  # OME-Zarr 0.5/0.6 nest the metadata under "ome"


def _zarr_labels(group):
    """Full-resolution array of an OME-Zarr label image (or image) group."""
    return np.asarray(group[_ome(group)["multiscales"][0]["datasets"][0]["path"]])


def load_stardist_outputs(output):
    """The nuclei label image of each input image in a bilayers_StarDist output folder, as 2D arrays
    (uint16, 0 = background, 1..n = nuclei), whether written alone (output_labels_only on, the default:
    <image>_labels.ome.tif(f) or .ome.zarr) or inside an OME-Zarr copy of the input (off:
    <image>.ome.zarr/labels/<image>). Returns {image name: labels} and a table with one row per nucleus
    (image, label, area in pixels, centroid y/x in pixels)."""
    output = Path(output)
    labels = {}
    for path in sorted(output.iterdir()):
        name = path.name
        if name.endswith((".tif", ".tiff")) and "_labels" in name:
            labels[name.split("_labels")[0]] = np.squeeze(tifffile.imread(path))
        elif name.endswith(".zarr"):
            group = zarr.open_group(str(path), mode="r")
            stem = name[: -len(".ome.zarr")] if name.endswith(".ome.zarr") else name[: -len(".zarr")]
            if "image-label" in _ome(group):  # a standalone label image (OUTPUT_FORMAT=zarr)
                labels[stem.split("_labels")[0]] = np.squeeze(_zarr_labels(group))
            elif "labels" in group:  # the input image copy with its labels
                for label_name in _ome(group["labels"])["labels"]:
                    labels[stem] = np.squeeze(_zarr_labels(group["labels"][label_name]))
    rows = []
    for image, array in labels.items():
        ids, inverse = np.unique(array, return_inverse=True)
        yy, xx = np.indices(array.shape)
        counts = np.bincount(inverse.ravel())
        cy = np.bincount(inverse.ravel(), yy.ravel()) / counts
        cx = np.bincount(inverse.ravel(), xx.ravel()) / counts
        rows += [{"image": image, "label": int(i), "area_px": int(n), "centroid_y": y, "centroid_x": x}
                 for i, n, y, x in zip(ids, counts, cy, cx) if i != 0]
    return labels, pd.DataFrame(rows, columns=["image", "label", "area_px", "centroid_y", "centroid_x"])


labels, nuclei = load_stardist_outputs("out")
nuclei.groupby("image").size()          # nuclei per image
```

The notebook `notebooks/read-outputs.ipynb` does all of this for a run's output folder:
provenance, the folder tree, every image (OME-Zarr 0.4, 0.5 and 0.6, TIFF) and table, a first
look, and this loader with an example analysis. Start from it for post-processing.

## The rest of the folder: provenance

The output folder is a [Workflow RO-Crate](https://w3id.org/workflowhub/workflow-ro-crate/):

| File | What it holds |
|---|---|
| `ro-crate-metadata.json` | JSON-LD: the run (`#run`, a `CreateAction` with name, start and end time), the workflow (`config.yaml`, `mainEntity`, language Bilayers), the software (container image and version), the input (by file URI, not copied, unless `RO_CRATE_INPUT=copy`) and every output, with EDAM formats |
| `config.yaml` | the bilayers spec of the workflow version that ran: inputs, outputs, parameters with defaults, tool command, citations |
| `parameters.yaml` | the values this run used, every parameter (defaults included), grouped by the config's `section_id`s; BIAFLOWS-style extras under `extra` |
| `ro-crate-preview.html` (+ `ro-crate-preview_files/`) | a human-readable view of the crate (open in a browser) |

With `ZIP_OUTPUT=true` the folder holds only `<algorithm_folder_name>.zip` (stored, not
compressed) with all of the above inside; unzip it first.

To answer "how was this made": the image and version are in `ro-crate-metadata.json` (the
software) and `config.yaml` (`docker_image`); the values in `parameters.yaml`; the tool and its
citation in `config.yaml` (`citations`) and the repository `README.md`.

```python
import json, yaml
crate = json.load(open("out/ro-crate-metadata.json"))
graph = {e["@id"]: e for e in crate["@graph"]}
run = graph["#run"]            # CreateAction: instrument (workflow), object (input), result (outputs)
params = yaml.safe_load(open("out/parameters.yaml"))
```

## Loading the images

- **OME-Zarr** (`*.ome.zarr`, `*.zarr` folders), version 0.4 (Zarr v2), 0.5 or 0.6 (Zarr v3,
  metadata under `ome` in `zarr.json`; `OMEZARR_VERSION` picks the one written): read with
  `zarr>=3`. The `multiscales` metadata lists the resolution levels, full resolution first by
  its `path`, e.g. `0` or `s0`. In 0.4 and 0.5 the axes are in `multiscales[].axes` and the
  pixel sizes in each dataset's `scale`. In 0.6 (RFC-5) the axes are in
  `multiscales[].coordinateSystems[].axes`, and each dataset has one transformation, a scale or
  a `sequence`, with `input`/`output`. `ome-zarr-py` does not read 0.6 yet; the notebook's
  `open_image` reads all three. Viewers: napari (`napari-ome-zarr`), Fiji (OME-Zarr reader /
  BigDataViewer).
- **TIFF / OME-TIFF**: `tifffile.imread(...)` (and `tifffile.TiffFile(...).ome_metadata`), Fiji.
- **Label images** (integer, one value per object, 0 = background): count objects with
  `len(numpy.unique(labels)) - 1`, measure them with `skimage.measure.regionprops_table`.
- Images keep the input's pixel sizes and axes where the tool keeps them; check before
  measuring in physical units.

## Checking results

- Every output listed above is present and non-empty; image outputs have the input's
  dimensions (unless the workflow changes them) and the declared format.
- Compare with expected results: `bilayers-auto compare <output folder> <expected folder>`
  (from `requirements-dev.txt`): label images by foreground Dice and object count, other
  images and CSV/TSV numbers within a relative tolerance, other files identical.
- Results that look wrong: first compare `parameters.yaml` with what was intended, and the
  image version with the one tested; then see the `update-workflow` skill.
