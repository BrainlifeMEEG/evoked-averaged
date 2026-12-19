<h1 align="center">Compute evoked</h1>

<p align="center">
  Computes evoked responses from epoched MEG/EEG data with MNE-Python Epochs.average, for all epochs, per event type or per named group of events, and outputs an MNE evoked file, joint plots and an HTML report.
</p>

<p align="center">
  <a href="https://github.com/brainlife/abcd-spec"><img src="https://img.shields.io/badge/ABCD_Spec-v1.1-green.svg" alt="ABCD Spec v1.1"></a>
  <a href="https://doi.org/10.25663/brainlife.app.618"><img src="https://img.shields.io/badge/Brainlife-brainlife.app.618-blue.svg" alt="Run on brainlife.io"></a>
  <a href="license.txt"><img src="https://img.shields.io/badge/License-AGPL--3.0-lightgrey.svg" alt="License"></a>
</p>

## At a glance

<!-- brainlife-app:begin (generated from the App manifest; edit the manifest, not this block) -->

> **Computes evoked responses from epoched MEG/EEG data with MNE-Python Epochs.average, for all epochs, per event type or per named group of events, and outputs an MNE evoked file, joint plots and an HTML report.**

Loads MNE epochs and averages them with `mne.Epochs.average` using the chosen channel picks and combination method (mean or median): all together, separately for each event type, or one per named group of pooled events (`conditions`). Produces `ave.fif`, a joint plot (time courses and scalp maps) of each evoked response and an HTML QC report, and writes `product.json` with the run messages and the joint plots. Use it after epoching (and artifact rejection) to obtain ERPs/ERFs for later analyses.

| | |
|---|---|
| **Inputs** | `neuro/meeg/mne/epochs` |
| **Outputs** | `neuro/meeg/mne/evoked` · `generic/image/png` · `report/html` |
| **Container** | `brainlifemeeg/mne:1.12.1` |
| **Resources** | 1 CPU · 8 GB memory · 0.5 h walltime (30 min) |
| **Run it** | [doi.org/10.25663/brainlife.app.618](https://doi.org/10.25663/brainlife.app.618) |

#### Inputs

| Input | Datatype | Required | Description |
|---|---|---|---|
| `fif` | `neuro/meeg/mne/epochs` | yes | Epoched MEG/EEG data (MNE `-epo.fif`). |

#### Outputs

| Output | Datatype | Description |
|---|---|---|
| `out_dir` | `neuro/meeg/mne/evoked` | Evoked response(s) in MNE format (`ave.fif`): one `Evoked` per group of `conditions` (plus one `<label>_eq` per group in `equalize`), per event type, or a single one. |
| `out_figs` | `generic/image/png` | Joint plot of each evoked response, one per channel type (`evoked.png`, or `evoked_<n>_<label>.png` for several responses; a trailing `_<k>` numbers the channel types). |
| `out_report` | `report/html` | HTML QC report (`report.html`) with the evoked response visualisations. |

<details>
<summary><b>Parameters</b> (6)</summary>

| Parameter | Type | Default | Description |
|---|---|---|---|
| `picks` | string | none | Channels to average: a channel type (e.g. `eeg`, `meg`), channel names, `all` or `data`. Blank averages all data channels. |
| `method` | string | `"mean"` | How to combine epochs: `"mean"` or `"median"` (passed to `Epochs.average`). Blank means `"mean"`. |
| `by_event_type` | boolean | `false` | If true, one Evoked object is computed per event type; if false, all epochs are averaged together. Ignored when `conditions` is set. |
| `conditions` | string | none | Named groups of events to pool, one Evoked per group: `"label=event1,event2; label2=event3"`. |
| `equalize` | string | none | Comma-separated labels of `conditions` groups whose trial counts are equalized; each adds a `<label>_eq` Evoked. |
| `peaks` | string | none | Comma-separated times (s) of the scalp maps in the joint plots. Blank picks the peaks automatically. |

</details>

<!-- brainlife-app:end -->

## Running the App

### On brainlife.io

Open the App at [doi.org/10.25663/brainlife.app.618](https://doi.org/10.25663/brainlife.app.618), choose your epoched data (`neuro/meeg/mne/epochs`) as the `fif` input, set the parameters and press **Execute**. The evoked data are saved to your project as `neuro/meeg/mne/evoked` and the HTML report as `report/html`; the joint plots are shown on the task page through `product.json`.

### Locally

You need [Singularity/Apptainer](https://apptainer.org/) (the App runs in `brainlifemeeg/mne:1.12.1`).

1. Clone this repository with its submodule:

   ```bash
   git clone --recurse-submodules --branch v1.0 https://github.com/BrainlifeMEEG/evoked-averaged.git
   cd evoked-averaged
   ```

2. Create `config.json` with the path to your input and the parameters:

   ```json
   {
       "fif": "/path/to/sub-01_task-example_epo.fif",
       "picks": "",
       "method": "mean",
       "by_event_type": true,
       "conditions": "",
       "equalize": "",
       "peaks": ""
   }
   ```

3. Run `./main`.

## Configuration Parameters

| key | type | default | description |
|---|---|---|---|
| `fif` | string | required | Path to the epoched MNE data (`-epo.fif`) to average. |
| `picks` | string | none | Channels to average, passed to `mne.Epochs.average()`: a channel *type* (e.g. `"eeg"`, `"meg"`), specific channel names, `"all"`, or `"data"`. If blank, all data channels are used. |
| `method` | string | `"mean"` | How to combine the data across epochs: `"mean"` or `"median"`. Blank means `"mean"`. |
| `by_event_type` | boolean | `false` | When `true`, epochs are grouped by event type and a separate `Evoked` object is returned for each one. When `false`, all epochs are averaged together into a single `Evoked` object. Ignored when `conditions` is set. |
| `conditions` | string | none | Named groups of events to pool, each giving one `Evoked` whose comment is the group's label. Groups are separated by `;` and written `label=event1,event2`, e.g. `"A=event/a1,event/a2; B=event/b"`. Event names are matched as MNE does in `epochs[...]`, so `event` selects every `event/...`. A name that matches no event is reported as a warning and left out; a group that matches none stops the App. Epochs are pooled, so each one has the same weight. |
| `equalize` | string | none | Comma-separated labels of groups defined in `conditions` (at least two, sharing no event) whose trial counts are equalized with `mne.Epochs.equalize_event_counts` (default `mintime` method: the epochs kept are those closest in time across groups). For each label an extra `Evoked` named `<label>_eq` is added, averaged over the equalized epochs; the plain averages stay. A label not in `conditions` stops the App. |
| `peaks` | string | none | Comma-separated times in seconds, within the epoch window, for the scalp maps of the joint plots (e.g. `"0.1,0.2,0.3"`). Blank lets MNE pick the peaks. |

## Local Testing

In a Python environment with MNE-Python installed and the `brainlife_utils` submodule checked out:

```bash
# Update config.json with your data path
# Then run:
python main.py
```

## Technical Details

- Built with MNE-Python
- Headless plotting via the matplotlib Agg backend
- Joint plots are drawn with `Evoked.plot_joint`; without channel positions only the time courses are drawn
- `product.json` embeds screen-resolution copies of the figures (shrunk further if needed to stay under its 1 MB limit, and as a last resort with the largest ones left out, with a warning); all of them are written to `out_figs/` at full resolution
- For MEG data with many conditions, building the HTML report takes most of the run time
- Compatible with downstream Brainlife.io MNE apps

## Citing

If you use this App, please cite it, the software it builds on and brainlife.io:

- Compute evoked. brainlife.io App. [doi:10.25663/brainlife.app.618](https://doi.org/10.25663/brainlife.app.618)
- Gramfort A, et al. MEG and EEG data analysis with MNE-Python. Front Neurosci 7(267):1-13 (2013). [doi:10.3389/fnins.2013.00267](https://doi.org/10.3389/fnins.2013.00267)
- Hayashi S, Caron BA, Heinsfeld AS, et al. brainlife.io: a decentralized and open-source cloud platform to support neuroscience research. *Nature Methods* 21:809–813 (2024). [doi:10.1038/s41592-024-02237-2](https://doi.org/10.1038/s41592-024-02237-2)
- Avesani P, McPherson B, Hayashi S, et al. The open diffusion data derivatives, brain data upcycling via integrated publishing of derivatives and reproducible open cloud services. *Scientific Data* 6:69 (2019). [doi:10.1038/s41597-019-0073-y](https://doi.org/10.1038/s41597-019-0073-y)

## Authors

- Saeed Zahran (https://github.com/zahransa)
- Maximilien Chaumon (https://github.com/dnacombo)

## Funding

[![Wellcome-226486/Z/22/Z](https://img.shields.io/badge/Wellcome-226486%2FZ%2F22%2FZ-purple.svg)](https://wellcome.org/)
[![NIH-NINDS-U24NS140384](https://img.shields.io/badge/NIH_NINDS-U24NS140384-green.svg)](https://reporter.nih.gov/project-details/11261037)
[![NIH-NINDS-UM1NS132207](https://img.shields.io/badge/NIH_NINDS-UM1NS132207-green.svg)](https://reporter.nih.gov/project-details/11411328)
[![NIH-NIBIB-R01EB029272](https://img.shields.io/badge/NIH_NIBIB-R01EB029272-green.svg)](https://reporter.nih.gov/project-details/10262925)
[![NIH-NIBIB-R01EB030896](https://img.shields.io/badge/NIH_NIBIB-R01EB030896-green.svg)](https://reporter.nih.gov/project-details/10428625)
[![NIH-NIMH-R01MH126699](https://img.shields.io/badge/NIH_NIMH-R01MH126699-green.svg)](https://reporter.nih.gov/project-details/10460628)
[![NIH-NIDCD-R01DC020088](https://img.shields.io/badge/NIH_NIDCD-R01DC020088-green.svg)](https://reporter.nih.gov/project-details/11140284)
[![NSF-BCS-1734853](https://img.shields.io/badge/NSF_BCS-1734853-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1734853)
[![NSF-BCS-2203524](https://img.shields.io/badge/NSF_BCS-2203524-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2203524)
[![NSF-IIS-1636893](https://img.shields.io/badge/NSF_IIS-1636893-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1636893)
[![NSF-OAC-2148729](https://img.shields.io/badge/NSF_OAC-2148729-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2148729)
[![NSF-IIS-1912270](https://img.shields.io/badge/NSF_IIS-1912270-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1912270)
[![NSF-IIS-2148700](https://img.shields.io/badge/NSF_IIS-2148700-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2148700)
[![NSF-OAC-1916518](https://img.shields.io/badge/NSF_OAC-1916518-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1916518)
[![ANR-20-NEUC-0004](https://img.shields.io/badge/ANR-20--NEUC--0004-orange.svg)](https://anr.fr/Project-ANR-20-NEUC-0004/)

<sub>brainlife.io, which runs this App, is publicly funded by Wellcome, the U.S. National Institutes of Health and the U.S. National Science Foundation; acknowledging that support helps keep it running. These Apps were also supported by the French Agence Nationale de la Recherche (ANR-20-NEUC-0004).</sub>

## License

Copyright (c) 2026 MEEG Brainlife team. Licensed under AGPL-3.0, see [license.txt](license.txt).
