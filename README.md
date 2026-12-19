# bilayers_StarDist

> 🧩 **Standalone tool, also integrated in <img src="https://raw.githubusercontent.com/NL-BioImaging/OMERO.biomero/refs/tags/v1.2.1/webapp/src/img/biomero-logo.svg" alt="BIOMERO" height="16" style="height:16px; width:auto; vertical-align:middle;"> BIOMERO 2.0** — Use it on its own (see below), or as part of a complete FAIR infrastructure: see the [**NL-BIOMERO Documentation**](https://nl-bioimaging.github.io/NL-BIOMERO/) 📖

> This bilayers workflow container was generated with AI assistance (Claude Code, using the
> `create-bilayers-container` skill) using
> [bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container) from
> [W_NucleiSegmentation-Stardist](https://github.com/Neubias-WG5/W_NucleiSegmentation-Stardist) (v1.3.2). It runs on Slurm,
> is described by a [bilayers](https://github.com/bilayer-containers/bilayers) spec
> (`config.yaml`), and adds OME-Zarr conversion and RO-Crate metadata. See
> [generated-notes.md](generated-notes.md) for how it was made.

Nuclei segmentation of 2D images with [StarDist](https://github.com/stardist/stardist) 0.5.0
(TensorFlow 1.15, CPU) and its pre-trained `2D_versatile_fluo` (fluorescence) and `2D_versatile_he`
(H&E) models, as in the BIAFLOWS workflow
[W_NucleiSegmentation-Stardist](https://github.com/Neubias-WG5/W_NucleiSegmentation-Stardist) v1.3.2,
whose wrapper (`biaflows/run.py`) runs unchanged. Each image is normalized between two intensity
percentiles and segmented into star-convex nuclei; the result is one label image per input image.
Grayscale images use the fluorescence model; RGB images whose colour channels differ, the H&E model.

For Z stacks, time series and multi-channel images, see
[bilayers_StarDist5D](https://github.com/Cellular-Imaging-Amsterdam-UMC/bilayers_StarDist5D).

## Credit

- **StarDist**: Uwe Schmidt, Martin Weigert, Coleman Broaddus and Gene Myers, *Cell Detection with
  Star-convex Polygons*, MICCAI 2018, [doi:10.1007/978-3-030-00934-2_30](https://doi.org/10.1007/978-3-030-00934-2_30).
  BSD-3-Clause. The pre-trained models are those shipped with the BIAFLOWS workflow (`models/`).
- **BIAFLOWS workflow** W_NucleiSegmentation-Stardist (NEUBIAS WG5), Apache-2.0; BIAFLOWS: Ulysse Rubens
  et al., *BIAFLOWS: A Collaborative Framework to Reproducibly Deploy and Benchmark Bioimage Analysis
  Workflows*, Patterns 2020, [doi:10.1016/j.patter.2020.100040](https://doi.org/10.1016/j.patter.2020.100040).
- This repository is Apache-2.0 ([LICENSE](LICENSE), from the BIAFLOWS workflow). Test data: see
  [tests/data/README.md](tests/data/README.md).

## Inputs, parameters and outputs

- **Input**: a folder of 2D images, one image per file or OME-Zarr store: OME-Zarr or TIFF, as the Slurm
  client delivers them. The tool reads TIFF, so OME-Zarr is converted to OME-TIFF for it. Only the first
  plane is read: a multi-channel image gets its first channel segmented, a Z stack or time series its
  first plane.
- **Output**: one `uint16` label image per input image, `<image>_labels.ome.tif(f)` (0 = background,
  1..n = nuclei), plus the RO-Crate metadata (below). With `output_labels_only` off, the labels are
  written into an OME-Zarr copy of the input image instead (`<image>.ome.zarr/labels/<image>`).
  The `workflow-outputs` skill (`.claude/skills/workflow-outputs/SKILL.md`) and
  `notebooks/read-outputs.ipynb` describe and load the outputs.

## Run it yourself

### Get the image

```
docker pull cellularimagingcf/bilayers_stardist:v1.0.0
```

(published by the Release workflow, see below), or build it:

```
docker build -t cellularimagingcf/bilayers_stardist:v1.0.0 .
```

(`run.sh` runs the image named in `config.yaml`, `docker_image`.)

### With the script

```
./run.sh <input folder> <output folder> [--<param>=<value> ...]
./run.sh images/ results/ --stardist_prob_t=0.6
```

`RUNTIME=podman|apptainer|singularity` picks another engine, `IMAGE=...` another image (or a `.sif`
file with Apptainer). On Windows, run it from Git Bash. `./run.sh --help` lists these.

### Without the script

```
docker run --rm -v <in>:/data/in -v <out>:/data/out cellularimagingcf/bilayers_stardist:v1.0.0 \
    --infolder=/data/in --outfolder=/data/out --stardist_prob_t=0.6
apptainer run --bind <in>:/data/in,<out>:/data/out docker://cellularimagingcf/bilayers_stardist:v1.0.0 \
    --infolder=/data/in --outfolder=/data/out --stardist_prob_t=0.6
```

Podman takes the same arguments as Docker (add `:Z` to the volumes on SELinux hosts).

### Parameters

| Flag | Type | Default | Meaning |
|---|---|---|---|
| `--stardist_prob_t` | float | 0.5 | Object probability threshold in [0, 1]: higher gives fewer nuclei, but fewer false positives |
| `--stardist_nms_t` | float | 0.5 | Overlap threshold of the non-maximum suppression in [0, 1]: higher lets nuclei overlap more |
| `--stardist_norm_perc_low` | float | 1.0 | Lower intensity percentile mapped to 0 before prediction |
| `--stardist_norm_perc_high` | float | 99.8 | Upper intensity percentile mapped to 1 before prediction |
| `--output_labels_only` | checkbox | True | Write only the label images (True), or each inside an OME-Zarr copy of its input image (False) |

Parameters left out take their defaults. Or put them all in a file, `--params params.yaml`:

```yaml
stardist_prob_t: 0.6
stardist_nms_t: 0.4
stardist_norm_perc_low: 1.0
stardist_norm_perc_high: 99.8
output_labels_only: true
```

To run again with an earlier run's values, give its `parameters.yaml` (every output folder has one):
`./run.sh images/ more-results/ --params results/parameters.yaml`. Arguments on the command line still
win, e.g. to change one value, and the output folder is the new run's. With `docker run`, mount the
earlier output folder and give it as `--params` (template v0.3.0).

(`./run.sh images/ results/ --params params.yaml`).

### Inputs and outputs

The input folder holds one image per file (`.tif`, `.ome.tif`) or OME-Zarr store (`.zarr`,
`.ome.zarr`). The output folder gets:

- `<image>_labels.ome.tif(f)`: the nuclei labels of each input image, as the tool writes them (TIFF; not
  converted); or, with `--output_labels_only=False`, `<image>.ome.zarr` with the labels in `labels/`;
- the RO-Crate: `ro-crate-metadata.json` (the run, the workflow, the image and its version, the input
  and every output), `config.yaml` (this workflow), `parameters.yaml` (the values used), `README.md`
  and `ro-crate-preview.html`.

The input images are referenced in the RO-Crate, not copied.

### Settings

Environment overrides (see the template's
[container contract](https://github.com/NL-BioImaging/bilayers-auto-container/blob/v0.3.0/.claude/skills/create-bilayers-container/references/container-contract.md)):
`OUTPUT_FORMAT` (`auto`, default: labels stay TIFF; `zarr`: OME-Zarr labels), `ZIP_OUTPUT=true` (one
uncompressed `StarDist.zip`), `RO_CRATE=false`, `RO_CRATE_INPUT=copy`, `CONVERT_INPUTS`,
`OMEZARR_VERSION`. Set them for `run.sh` (`ZIP_OUTPUT=true ./run.sh ...`), or pass them with
`-e NAME=value` (Docker/Podman) or `--env NAME=value` (Apptainer).

## On Slurm (BIOMERO)

BIOMERO reads `config.yaml` at a release tag and runs the image (converted to Singularity) with
`--infolder=<job>/data/in --outfolder=<job>/data/out` and the parameters. It runs on CPU; a 512 × 512
image takes a few seconds after TensorFlow has started.

## Releasing

Run the **Release** workflow (Actions > Release, or `gh workflow run release.yml -f version=vX.Y.Z`);
it sets `docker_image.tag`, tests, builds and publishes `cellularimagingcf/bilayers_stardist:vX.Y.Z`
to Docker Hub (needs the repository secrets `DOCKERHUB_USERNAME`/`DOCKERHUB_TOKEN` or
`REGISTRY_USERNAME`/`REGISTRY_TOKEN`), then tags and creates the GitHub release. See the
`release-workflow` skill (`.claude/skills/release-workflow/SKILL.md`).

## Development

```
pip install -r requirements-dev.txt
bilayers-auto validate config.yaml --slurm
pytest -m "not container"      # config, Slurm arguments, BIAFLOWS call, Dockerfile
pytest -m container            # builds the image and runs it on tests/data (needs Docker)
```

See the `update-workflow` skill (`.claude/skills/update-workflow/SKILL.md`) and
[generated-notes.md](generated-notes.md).
