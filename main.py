"""
Compute evoked responses from epoched MNE data.

This app loads MNE Epochs data and averages them: all epochs together, one
Evoked per event type, or one Evoked per named group of pooled events. It saves
the evoked data to FIF, draws a joint plot (time courses and scalp maps) of each
Evoked, writes an HTML QC report and Brainlife product metadata.

Inputs:
    - fif: Path to epoched MNE data (.fif)
    - picks: Channel picks for averaging (optional)
    - method: Averaging method for Epochs.average ('mean' or 'median')
    - by_event_type: Whether to compute one evoked per event type
    - conditions: Named groups of events to pool, one evoked per group, written
      "label=event1,event2;label2=event3" (optional; overrides by_event_type)
    - equalize: Comma-separated labels of 'conditions' whose trial counts are
      equalized; adds one '<label>_eq' evoked per label (optional)
    - peaks: Comma-separated times in seconds for the scalp maps (optional)

Outputs:
    - out_dir/ave.fif: Evoked data in MNE format
    - out_figs/evoked*.png: Joint plot(s) of each evoked
    - out_report/report.html: HTML QC report
    - product.json: Brainlife.io product metadata
"""

# Copyright (c) 2026 brainlife.io
#
# Compute evoked responses from epoched MNE data.
#
# Authors:
# - Saeed Zahran (https://github.com/zahransa)
# - Maximilien Chaumon (https://github.com/dnacombo)
#


import os
import re
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'brainlife_utils'))

import matplotlib.pyplot as plt
import mne

from brainlife_utils import (
    load_config,
    setup_matplotlib_backend,
    ensure_output_dirs,
    create_product_json,
    add_image_to_product,
    add_info_to_product,
    require_config_keys,
)

# Set up matplotlib for headless execution
setup_matplotlib_backend()


def fail(message):
    """Report a configuration error in product.json and stop."""
    items = []
    add_info_to_product(items, message, 'error')
    create_product_json(items)
    sys.exit(message)


# Ensure output directories exist
ensure_output_dirs('out_dir', 'out_figs', 'out_report')

# Load configuration
config = load_config()
require_config_keys(config, ['fif'])

# == CHECK PARAMETERS ==
picks = config.get('picks')

method = config.get('method') or 'mean'
if method not in ('mean', 'median'):
    fail(f"'method' must be 'mean' or 'median', got {method!r}.")

by_event_type = config.get('by_event_type')
if by_event_type is None:
    by_event_type = False
elif isinstance(by_event_type, str):
    by_event_type = {'true': True, 'false': False}.get(by_event_type.strip().lower(), by_event_type)
if not isinstance(by_event_type, bool):
    fail(f"'by_event_type' must be true or false, got {by_event_type!r}.")

# "label=event1,event2;label2=event3" -> [(label, [event, ...]), ...]
groups = []
if config.get('conditions') is not None:
    for chunk in str(config['conditions']).split(';'):
        if not chunk.strip():
            continue
        label, _, names = chunk.partition('=')
        label = label.strip()
        names = [name.strip() for name in names.split(',') if name.strip()]
        if not label or not names:
            fail("Each group in 'conditions' must be written label=event1,event2 "
                 f"(groups separated by ';'), got {chunk.strip()!r}.")
        if label in [other for other, _ in groups]:
            fail(f"'conditions' uses the label {label!r} twice.")
        groups.append((label, names))
    if not groups:
        fail("'conditions' contains no group.")

# "label1,label2": groups of 'conditions' whose trial counts are equalized;
# each gets an extra evoked '<label>_eq' averaged after equalization.
equalize = [label.strip() for label in str(config.get('equalize') or '').split(',') if label.strip()]
if equalize:
    if not groups:
        fail("'equalize' names groups of 'conditions', which is empty.")
    unknown = [label for label in equalize if label not in dict(groups)]
    if unknown:
        fail(f"'equalize' names groups that are not in 'conditions': {unknown}.")
    if len(set(equalize)) != len(equalize) or len(equalize) < 2:
        fail(f"'equalize' must name at least two different groups, got {equalize}.")

peaks = config.get('peaks')
if peaks is None:
    times = 'peaks'
else:
    try:
        times = [float(value) for value in str(peaks).split(',')]
    except ValueError:
        fail(f"'peaks' must be comma-separated times in seconds, got {peaks!r}.")

# == LOAD EPOCHS ==
epochs = mne.read_epochs(config['fif'], preload=True)

if times != 'peaks':
    outside = [t for t in times if not epochs.tmin <= t <= epochs.tmax]
    if outside:
        fail(f"'peaks' {outside} fall outside the epochs ({epochs.tmin:g} to {epochs.tmax:g} s).")

# MNE silently ignores a name that matches nothing when others in the same
# selection do match, so check them one by one
warnings = []
selections = []
for label, names in groups:
    found = [name for name in names
             if mne.event.match_event_names(epochs.event_id, name, on_missing='ignore')]
    if not found:
        fail(f"Group {label!r}: no event matches {', '.join(names)}. "
             f"Events in this file: {', '.join(epochs.event_id)}.")
    missing = [name for name in names if name not in found]
    if missing:
        warnings.append(f"Group {label!r}: no event matches {', '.join(map(repr, missing))}; "
                        "averaged without.")
    selected = epochs[found]
    if len(selected) == 0:
        fail(f"Group {label!r} has no epochs left.")
    selections.append((label, selected))

if equalize:
    # Full event names of each group (MNE equalizes lists of full names only)
    full_names = {
        label: sorted({event for name in names
                       for event in mne.event.match_event_names(epochs.event_id, name, on_missing='ignore')})
        for label, names in groups if label in equalize
    }
    shared = set.intersection(*(set(full_names[label]) for label in equalize))
    if shared:
        fail(f"Groups in 'equalize' share events ({sorted(shared)}); they must be disjoint.")
    epochs_eq, dropped = epochs.copy().equalize_event_counts([full_names[label] for label in equalize])

# == COMPUTE EVOKED ==
try:
    if groups:
        evoked = []
        for label, selected in selections:
            average = selected.average(picks=picks, method=method)
            average.comment = label
            evoked.append(average)
        for label in equalize:
            average = epochs_eq[full_names[label]].average(picks=picks, method=method)
            average.comment = f'{label}_eq'
            evoked.append(average)
    else:
        evoked = epochs.average(picks=picks, method=method, by_event_type=by_event_type)
except ValueError as error:
    fail(f"Could not average the epochs with picks={picks!r}: {error}")

evoked_list = evoked if isinstance(evoked, list) else [evoked]

# == PLOT EVOKED ==
# One joint plot per evoked. plot_joint returns a list of figures, one per
# channel type, when the data has several.
images = []    # (name shown on brainlife.io, path of the full-resolution PNG)
for index, average in enumerate(evoked_list, start=1):
    comment = average.comment
    try:
        figures = average.plot_joint(times=times, show=False)
    except Exception as error:  # e.g. no channel positions: no scalp maps
        plt.close('all')
        try:
            figures = average.plot(spatial_colors=False, show=False)
        except Exception as second_error:
            warnings.append(f'No figure for {comment!r}: {second_error}')
            plt.close('all')
            continue
        warnings.append(f'Time courses only for {comment!r}, no scalp maps: {error}')
    figures = figures if isinstance(figures, list) else [figures]

    stem = 'evoked'
    if len(evoked_list) > 1:
        stem += f"_{index:02d}_" + re.sub(r'[^A-Za-z0-9.-]+', '_', comment).strip('_')[:60]
    for part, figure in enumerate(figures, start=1):
        suffix = f'_{part}' if len(figures) > 1 else ''
        figure.text(0.01, 0.99, comment, horizontalalignment='left', verticalalignment='top')
        name = f'Evoked response: {comment}' + (f' ({part}/{len(figures)})' if suffix else '')
        figure_path = os.path.join('out_figs', f'{stem}{suffix}.png')
        figure.savefig(figure_path, dpi=150, bbox_inches='tight')
        images.append((name, figure_path))
    plt.close('all')

# == CREATE REPORT ==
titles = [ev.comment for ev in evoked_list] if isinstance(evoked, list) else evoked.comment
report = mne.Report(title='Evoked Averaging Report')
report.add_evokeds(evokeds=evoked, titles=titles)
report.save(os.path.join('out_report', 'report.html'), overwrite=True, verbose=False, open_browser=False)

# == SAVE DATA ==
mne.write_evokeds(os.path.join('out_dir', 'ave.fif'), evoked, overwrite=True)

# == CREATE PRODUCT JSON ==
product_items = []
add_info_to_product(product_items, 'Evoked averaging completed successfully.', msg_type='success')
add_info_to_product(product_items, f'Input epochs: {config["fif"]}')
add_info_to_product(product_items, f'Averaging method: {method}')
add_info_to_product(product_items, f'Conditions in output: {len(evoked_list)}')
add_info_to_product(
    product_items,
    'Epochs averaged: ' + ', '.join(f'{ev.comment!r}: {ev.nave}' for ev in evoked_list),
)
if equalize:
    add_info_to_product(product_items, f"Equalized trial counts of {', '.join(equalize)}: "
                        f"{len(dropped)} epochs left out of the '_eq' averages.")
if groups and by_event_type:
    add_info_to_product(product_items, "'conditions' is set, so 'by_event_type' was ignored.")
for message in warnings:
    add_info_to_product(product_items, message, msg_type='warning')
for name, figure_path in images:
    add_image_to_product(product_items, name, filepath=figure_path)
create_product_json(product_items)
