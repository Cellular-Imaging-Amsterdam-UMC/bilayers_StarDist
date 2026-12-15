"""Checks for this workflow: the config, the arguments the Slurm client sends, the BIAFLOWS call of the
tool, the Dockerfile and (marked ``container``) the image on the test data in ``tests/data``."""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
import tifffile
import yaml

from bilayers_auto import BilayersSpec, RunContext
from bilayers_auto.container_test import container_test
from bilayers_auto.cli import main as bilayers_auto_cli
from bilayers_auto.compare import compare_images
from bilayers_auto.contract import slurm_argv
from bilayers_auto.labels import RESERVED_PARAMS

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config.yaml"
DATA = Path(__file__).parent / "data"
# the parameters of the source's descriptor.json (W_NucleiSegmentation-Stardist v1.3.2), as run.py reads them
SOURCE_PARAMETERS = ["stardist_prob_t", "stardist_nms_t", "stardist_norm_perc_low", "stardist_norm_perc_high"]

sys.path.insert(0, str(ROOT))
import wrapper  # noqa: E402


def test_config_is_valid_for_bilayers_and_slurm():
    assert bilayers_auto_cli(["validate", str(CONFIG), "--slurm"]) == 0


def test_slurm_arguments_resolve(tmp_path):
    """The arguments the Slurm client generates (defaults) give the input and output folders and the values."""
    spec = BilayersSpec(CONFIG)
    values = spec.parse_args(slurm_argv(CONFIG, tmp_path))
    assert values.inputs["infolder"] == tmp_path / "data" / "in"
    assert values.outputs["outfolder"] == tmp_path / "data" / "out"
    assert values.params == {"stardist_prob_t": 0.5, "stardist_nms_t": 0.5, "stardist_norm_perc_low": 1.0,
                             "stardist_norm_perc_high": 99.8, "output_labels_only": True}
    command = spec.command(values)
    assert command[:2] == ["python", "/app/biaflows/run.py"]
    assert "--stardist_prob_t" in command


def _context(tmp_path, **params):
    spec = BilayersSpec(CONFIG)
    values = spec.parse_args(slurm_argv(CONFIG, tmp_path, **params))
    # as bilayers_auto.run gives it to the tool: without the parameters it handles itself
    values.params = {name: value for name, value in values.params.items() if name not in RESERVED_PARAMS}
    work = tmp_path / "work"
    work.mkdir()
    return RunContext(spec=spec, values=values, inputs={"infolder": tmp_path / "data" / "in"},
                      outputs={"outfolder": tmp_path / "staging"}, workdir=work)


def test_biaflows_call(tmp_path, monkeypatch):
    """wrapper.py calls the unchanged BIAFLOWS wrapper BIAFLOWS style (bilayers_auto's biaflows_tool), with a
    descriptor written from the config and HOME in the work folder."""
    calls = []
    monkeypatch.setattr("subprocess.run", lambda argv, check, env=None: calls.append((argv, env)))
    ctx = _context(tmp_path, stardist_prob_t=0.6)
    wrapper.stardist(ctx)
    [(argv, env)] = calls
    descriptor_file = ctx.workdir / "biaflows-descriptor.json"
    assert argv[:4] == ["python", "/app/biaflows/run.py", "--descriptor", str(descriptor_file)]
    assert argv[argv.index("--infolder") + 1] == str(tmp_path / "data" / "in")
    assert argv[argv.index("--outfolder") + 1] == str(tmp_path / "staging")
    assert "--local" in argv and "-nmc" in argv
    assert argv[argv.index("--stardist_prob_t") + 1] == "0.6"
    assert "--output_labels_only" not in argv
    # BiaflowsJob types the values from the descriptor: every parameter run.py reads, as numbers
    descriptor = json.loads(descriptor_file.read_text())
    assert [param["id"] for param in descriptor["inputs"]] == SOURCE_PARAMETERS
    assert {param["type"] for param in descriptor["inputs"]} == {"Number"}
    assert env["HOME"] == str(ctx.workdir / "home")


def _instructions(keyword):
    lines = (ROOT / "Dockerfile").read_text().splitlines()
    return [line.split(None, 1)[1] for line in lines if line.upper().startswith(keyword + " ")]


def test_dockerfile_uses_wrapper_entrypoint():
    assert "wrapper.py" in _instructions("ENTRYPOINT")[-1]


def test_base_images_are_fully_qualified():
    for base in _instructions("FROM"):
        assert "." in base.split()[0].split("/")[0], base


def test_copied_images_are_fully_qualified():
    for copy in _instructions("COPY"):
        if copy.startswith("--from="):
            assert "." in copy.split()[0][len("--from="):].split("/")[0], copy


def test_no_user_switch():
    assert _instructions("USER") == []


def test_template_pinned_to_one_tag():
    tags = {line.split("bilayers-auto-container.git@")[1].split('"')[0].split()[0]
            for path in ("Dockerfile", "requirements-dev.txt")
            for line in (ROOT / path).read_text().splitlines() if "bilayers-auto-container.git@" in line}
    assert len(tags) == 1, tags


def test_no_descriptor_shadows_config():
    """The Slurm client reads descriptor.json/descriptor.yaml before config.yaml."""
    assert not [name for name in ("descriptor.json", "descriptor.yaml") if (ROOT / name).exists()]


def test_test_data_present():
    assert sorted(path.name for path in (DATA / "in").iterdir()) == ["nuclei2d.ome.zarr"]
    labels = tifffile.imread(DATA / "expected" / "nuclei2d.ome.tif")
    assert labels.dtype == np.uint16 and len(np.unique(labels)) - 1 == 120


# The container tests check the results within margins (result quality), not identity: label images by
# foreground Dice (min 0.9) and object count (within 5%), as bilayers_auto.compare does.
MIN_DICE, COUNT_RTOL = 0.9, 0.05


@pytest.mark.container
def test_container_reproduces_reference_run(tmp_path):
    """The image on the OME-Zarr test image, run like the Slurm client runs it, gives the labels of the
    original container (neubiaswg5/w_nucleisegmentation-stardist:v1.3.2) on the same image, within the
    margins (container_test compares them with tests/data/expected and fails outside them)."""
    outputs = container_test(CONFIG, sample=DATA / "in", expected=DATA / "expected", keep=tmp_path / "job",
                             min_dice=MIN_DICE, count_rtol=COUNT_RTOL)
    names = sorted(path.name for path in outputs)
    assert "nuclei2d_labels.ome.tiff" in names and "ro-crate-metadata.json" in names


PIXEL_SIZE = 0.325  # a pixel size (micrometres) given to a copy of the test image, which its labels must get


def _with_pixel_size(source, dest):
    """A copy of the OME-Zarr images in ``source`` with Y/X pixel size PIXEL_SIZE (the test images have 1)."""
    shutil.copytree(source, dest)
    for attrs_file in dest.glob("*.zarr/.zattrs"):
        attrs = json.loads(attrs_file.read_text())
        for dataset in attrs["multiscales"][0]["datasets"]:
            for transform in dataset["coordinateTransformations"]:
                if transform["type"] == "scale":
                    transform["scale"][-2:] = [value * PIXEL_SIZE for value in transform["scale"][-2:]]
        attrs_file.write_text(json.dumps(attrs, indent=2))
    return dest


def _level0_scale(group):
    """The pixel size per axis of an OME-Zarr image's full-resolution level."""
    multiscale = group.attrs["multiscales"][0]
    axes = [axis["name"] if isinstance(axis, dict) else axis for axis in multiscale["axes"]]
    [scale] = [transform["scale"] for transform in multiscale["datasets"][0]["coordinateTransformations"]
               if transform["type"] == "scale"]
    return dict(zip(axes, scale))


@pytest.mark.container
def test_container_labels_inside_image_copy(tmp_path):
    """output_labels_only=false: the labels are written into an OME-Zarr copy of the input image, with the
    image's pixel sizes."""
    import zarr

    container_test(CONFIG, sample=_with_pixel_size(DATA / "in", tmp_path / "in"),
                   params={"output_labels_only": False}, build=False, keep=tmp_path / "job")
    out = tmp_path / "job" / "data" / "out"
    assert not (out / "nuclei2d_labels.ome.tiff").exists()
    image = zarr.open_group(str(out / "nuclei2d.ome.zarr"), mode="r")
    assert image["labels"].attrs["labels"] == ["nuclei2d"]
    label_group = image["labels"]["nuclei2d"]
    assert "image-label" in label_group.attrs
    image_scale, label_scale = _level0_scale(image), _level0_scale(label_group)
    assert image_scale["x"] == pytest.approx(PIXEL_SIZE)
    assert {axis: label_scale[axis] for axis in "yx"} == pytest.approx({axis: image_scale[axis] for axis in "yx"})
    path = label_group.attrs["multiscales"][0]["datasets"][0]["path"]
    labels = np.squeeze(np.asarray(label_group[path]))
    ok, detail = compare_images(labels, tifffile.imread(DATA / "expected" / "nuclei2d.ome.tif"),
                                min_dice=MIN_DICE, mode="labels", count_rtol=COUNT_RTOL)
    assert ok, detail
    assert yaml.safe_load((out / "parameters.yaml").read_text())["output"]["output_labels_only"] is False
