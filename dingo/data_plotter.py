"""Open an interactive plot for a numbered Dingo ECVT recording."""

import argparse
import csv
import re
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent
SIGNALS = (
    ("Engine RPM", "#2563eb"),
    ("Motor setpoint", "#b45309"),
    ("Motor position", "#047857"),
)


def read_recording(path):
    columns = [[], [], []]
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        for row in reader:
            if not row or all(not cell.strip() for cell in row):
                continue
            if len(row) != len(columns):
                raise ValueError(f"{path.name}, line {reader.line_num}: expected three columns.")
            try:
                values = [float(cell) for cell in row]
            except ValueError as error:
                raise ValueError(
                    f"{path.name}, line {reader.line_num}: expected numeric values."
                ) from error
            for column, value in zip(columns, values):
                column.append(value)

    if not columns[0]:
        raise ValueError(f"{path.name} contains no samples.")
    return columns


def build_figure(filename, columns):
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    samples = list(range(1, len(columns[0]) + 1))
    figure = make_subplots(rows=len(SIGNALS), cols=1, shared_xaxes=True)
    for panel, ((label, color), values) in enumerate(zip(SIGNALS, columns), start=1):
        figure.add_trace(
            go.Scatter(
                x=samples,
                y=values,
                name=label,
                mode="lines" if len(samples) > 1 else "markers",
                line={"color": color, "dash": "dash" if panel == 3 else "solid"},
                showlegend=panel != 1,
                hovertemplate=f"Sample %{{x:d}}<br>{label}: %{{y}}<extra></extra>",
            ),
            row=panel,
            col=1,
        )
        figure.update_yaxes(title_text=label, row=panel, col=1)

    figure.update_xaxes(title_text="Sample number", row=len(SIGNALS), col=1)

    # Move the setpoint trace onto the position axes to compare both on one scale.
    separate_motor_plots = [
        {"xaxis": "x2", "yaxis": "y2"},
        {
            "xaxis2.visible": True,
            "yaxis.domain": figure.layout.yaxis.domain,
            "yaxis2.visible": True,
            "yaxis3.domain": figure.layout.yaxis3.domain,
            "yaxis3.title.text": SIGNALS[2][0],
            "yaxis3.autorange": True,
            "hovermode": "x",
            "showlegend": False,
        },
        [1],
    ]
    overlay_motor_plots = [
        {"xaxis": "x3", "yaxis": "y3"},
        {
            "xaxis2.visible": False,
            "yaxis.domain": [0.65, 1],
            "yaxis2.visible": False,
            "yaxis3.domain": [0, 0.55],
            "yaxis3.title.text": "Motor setpoint / position",
            "yaxis3.autorange": True,
            "hovermode": "x unified",
            "showlegend": True,
        },
        [1],
    ]
    figure.update_layout(
        title=filename,
        template="plotly_white",
        showlegend=False,
        hovermode="x",
        dragmode="zoom",
        margin={"t": 120},
        legend={"orientation": "h", "x": 1, "xanchor": "right", "y": 1.02, "yanchor": "bottom"},
        updatemenus=[
            {
                "type": "dropdown",
                "x": 0,
                "xanchor": "left",
                "y": 1.02,
                "yanchor": "bottom",
                "buttons": [
                    {"label": "Separate motor plots", "method": "update", "args": separate_motor_plots},
                    {"label": "Overlay motor plots", "method": "update", "args": overlay_motor_plots},
                ],
            }
        ],
    )
    return figure


def main():
    parser = argparse.ArgumentParser(
        description="Plot one Dingo ECVT recording in your browser.",
        allow_abbrev=False,
    )
    recordings = sorted(
        path for path in DATA_DIR.glob("*/data*.csv") if re.fullmatch(r"data\d+", path.stem)
    )
    if not recordings:
        parser.error(f"No dataNNN.csv recordings found in subfolders of {DATA_DIR}.")

    selection = parser.add_mutually_exclusive_group(required=True)
    for path in recordings:
        selection.add_argument(
            f"--{path.stem}",
            dest="recording",
            action="store_const",
            const=path,
            help=f"Plot {path.name}.",
        )

    args = parser.parse_args()
    try:
        columns = read_recording(args.recording)
        figure = build_figure(args.recording.name, columns)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    except ModuleNotFoundError as error:
        if error.name != "plotly":
            raise
        parser.error("Plotly is required. Install it with: py -m pip install plotly")

    figure.show(renderer="browser", config={"scrollZoom": True, "displaylogo": False})


if __name__ == "__main__":
    main()
