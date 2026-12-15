# Test data

- `in/nuclei2d.ome.zarr`: a 512 × 512 `uint16` fluorescence image of nuclei, `img2d.tif` from StarDist's
  bundled example data (`stardist/data/images`, StarDist 0.9.1, BSD-3-Clause). It comes from the 2018
  Data Science Bowl (Caicedo et al., *Nucleus segmentation across imaging experiments: the 2018 Data
  Science Bowl*, Nature Methods 16, 2019; the Broad Bioimage Benchmark Collection BBBC038, CC0).
  Written as OME-TIFF and converted to OME-Zarr 0.4 with bilayers_auto (biomero-converter), with the
  `omero` rendering block exported images have (the converter's own RO-Crate files removed).
- `expected/nuclei2d.ome.tif`: the labels of the **original container**
  `neubiaswg5/w_nucleisegmentation-stardist:v1.3.2`
  (`sha256:2137281c57db31a9ba057bef6d0d442ffc759f06159db142c86c0db446dbe779`) on the same image as TIFF,
  run in BIAFLOWS local mode with the default values:

  ```
  docker run --rm -v <tiff>:/data/in -v <out>:/data/out -v <gt>:/data/gt \
      neubiaswg5/w_nucleisegmentation-stardist:v1.3.2 --infolder /data/in --outfolder /data/out \
      --gtfolder /data/gt --local -nmc --stardist_prob_t 0.5 --stardist_nms_t 0.5 \
      --stardist_norm_perc_low 1.0 --stardist_norm_perc_high 99.8
  ```

  120 nuclei. (Against the Data Science Bowl's own annotation, `mask2d.tif`, 125 nuclei: foreground
  Dice 0.898.)
