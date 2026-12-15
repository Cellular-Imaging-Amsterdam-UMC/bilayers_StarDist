"""bilayers container entrypoint.

Resolves the values the Slurm client passes (see config.yaml), converts OME-Zarr/TIFF where the
tool needs it, runs the tool and writes RO-Crate metadata.

The tool is the BIAFLOWS wrapper of W_NucleiSegmentation-Stardist (``/app/biaflows/run.py``, unchanged),
called BIAFLOWS style (``--infolder --outfolder --gtfolder --local -nmc --<id> <value>``).
"""
from pathlib import Path

from bilayers_auto import run
from bilayers_auto.biaflows import biaflows_tool

CONFIG = Path(__file__).with_name("config.yaml")
BIAFLOWS_WRAPPER = ["python", "/app/biaflows/run.py"]


def stardist(ctx):
    """Run the BIAFLOWS wrapper on the (converted) input folder.

    biaflows_tool writes the descriptor BiaflowsJob reads in local mode from config.yaml into the
    work folder (without the reserved output_labels_only) and passes it with --descriptor, and runs
    the wrapper with HOME in the work folder (BIAFLOWS' prepare_data makes $HOME/standalone/tmp).
    run.py loads its models from /models, not from HOME.
    """
    biaflows_tool(BIAFLOWS_WRAPPER)(ctx)


if __name__ == "__main__":
    raise SystemExit(run(spec=CONFIG, tool=stardist))
