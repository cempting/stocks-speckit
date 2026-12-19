import altair as alt
import pandas as pd

from market_data.domain.consolidation import ConsolidationInterval, ConsolidationWindow


def _chart_theme(dark_mode: bool) -> dict[str, str]:
    return {
        "background": "#111820" if dark_mode else "#f7f8f6",
        "foreground": "#aebbc8" if dark_mode else "#64707d",
        "grid": "#2c3a46" if dark_mode else "#dce2e7",
        "up": "#22c55e" if dark_mode else "#16a34a",
        "down": "#ef4444" if dark_mode else "#dc2626",
        "close": "#7dd3fc" if dark_mode else "#17324d",
        "sma50": "#f4b860" if dark_mode else "#e09f3e",
        "sma150": "#a78bfa" if dark_mode else "#6a4c93",
        "shade": "#38bdf8" if dark_mode else "#3b82f6",
        "corridor": "#38bdf8" if dark_mode else "#2563eb",
    }


def _session_direction(frame: pd.DataFrame) -> pd.Series:
    direction = pd.Series("Up", index=frame.index, dtype="object")
    if "open" in frame.columns:
        direction.loc[frame["close"] < frame["open"]] = "Down"
        missing_open = frame["open"].isna()
        if bool(missing_open.any()):
            prior_close = frame["close"].shift()
            direction.loc[missing_open & (frame["close"] < prior_close)] = "Down"
        return direction
    direction.loc[frame["close"] < frame["close"].shift()] = "Down"
    return direction


def _consolidation_layers(
    chart_data: pd.DataFrame,
    consolidation_interval: ConsolidationInterval | None,
    *,
    shade_color: str,
    corridor_color: str,
) -> list[alt.Chart]:
    if consolidation_interval is None or chart_data.empty:
        return []
    visible_start = pd.Timestamp(chart_data["date"].min()).date()
    visible_end = pd.Timestamp(chart_data["date"].max()).date()
    plot_start = max(consolidation_interval.start_session, visible_start)
    plot_end = min(consolidation_interval.end_session, visible_end)
    if plot_start > plot_end:
        return []
    annotation = pd.DataFrame(
        [
            {
                "plot_start": pd.Timestamp(plot_start),
                "plot_end": pd.Timestamp(plot_end),
                "lower": consolidation_interval.lower,
                "upper": consolidation_interval.upper,
            }
        ]
    )
    shade = (
        alt.Chart(annotation)
        .properties(mark=alt.MarkDef(type="rect", color=shade_color, opacity=0.1))
        .encode(
            x=alt.X("plot_start:T", axis=alt.Axis(title=None, labels=False, ticks=False)),
            x2=alt.X2("plot_end:T"),
            y=alt.Y("lower:Q", scale=alt.Scale(zero=False)),
            y2=alt.Y2("upper:Q"),
            tooltip=[
                alt.Tooltip("lower:Q", title="Observed corridor low", format=",.2f"),
                alt.Tooltip("upper:Q", title="Observed corridor high", format=",.2f"),
            ],
        )
    )
    bounds = pd.DataFrame(
        [
            {
                "plot_start": pd.Timestamp(plot_start),
                "plot_end": pd.Timestamp(plot_end),
                "bound": bound,
                "boundary": boundary,
            }
            for boundary, bound in (
                ("Lower corridor", consolidation_interval.lower),
                ("Upper corridor", consolidation_interval.upper),
            )
        ]
    )
    corridor = (
        alt.Chart(bounds)
        .properties(
            mark=alt.MarkDef(
                type="rule",
                color=corridor_color,
                strokeDash=[4, 3],
                strokeWidth=1.5,
            )
        )
        .encode(
            x=alt.X("plot_start:T"),
            x2=alt.X2("plot_end:T"),
            y=alt.Y("bound:Q", scale=alt.Scale(zero=False)),
            tooltip=[
                alt.Tooltip("boundary:N", title="Boundary"),
                alt.Tooltip("bound:Q", title="Observed price", format=",.2f"),
            ],
        )
    )
    return [shade, corridor]


def build_sector_chart(
    frame: pd.DataFrame,
    *,
    dark_mode: bool = False,
    max_rows: int | None = 260,
    consolidation_interval: ConsolidationInterval | None = None,
) -> alt.VConcatChart:
    background = "#111820" if dark_mode else "#f7f8f6"
    foreground = "#aebbc8" if dark_mode else "#64707d"
    grid = "#2c3a46" if dark_mode else "#dce2e7"
    close_color = "#7dd3fc" if dark_mode else "#17324d"
    sma_color = "#f4b860" if dark_mode else "#e09f3e"
    chart_data = frame.tail(max_rows) if max_rows is not None else frame
    chart_data = chart_data.reset_index(names="date")
    if "volume" not in chart_data.columns:
        chart_data["volume"] = float("nan")
    prior_close = chart_data["close"].shift()
    chart_data["volume_signal"] = "Neutral"
    chart_data.loc[chart_data["close"] > prior_close, "volume_signal"] = "Buy"
    chart_data.loc[chart_data["close"] < prior_close, "volume_signal"] = "Sell"
    price_series = ["close", "sma50"]
    color_domain = ["close", "sma50"]
    color_range = [close_color, sma_color]
    if "sma150" in chart_data.columns:
        price_series.append("sma150")
        color_domain.append("sma150")
        color_range.append("#a78bfa" if dark_mode else "#6a4c93")
    price_data = chart_data.melt(
        id_vars="date",
        value_vars=price_series,
        var_name="series",
        value_name="value",
    )
    price = (
        alt.Chart(price_data)
        .properties(mark=alt.MarkDef(type="line", strokeWidth=2))
        .encode(
            x=alt.X("date:T", axis=alt.Axis(title=None, labels=False, ticks=False)),
            y=alt.Y("value:Q", title="Price", scale=alt.Scale(zero=False)),
            color=alt.Color(
                "series:N",
                title=None,
                scale=alt.Scale(
                    domain=color_domain,
                    range=color_range,
                ),
                legend=alt.Legend(orient="top", direction="horizontal"),
            ),
            tooltip=[
                alt.Tooltip("date:T", title="Session"),
                alt.Tooltip("series:N", title="Series"),
                alt.Tooltip("value:Q", title="Value", format=",.2f"),
            ],
        )
        .properties(height=190)
    )
    if consolidation_interval is not None and not chart_data.empty:
        visible_start = pd.Timestamp(chart_data["date"].min()).date()
        visible_end = pd.Timestamp(chart_data["date"].max()).date()
        plot_start = max(consolidation_interval.start_session, visible_start)
        plot_end = min(consolidation_interval.end_session, visible_end)
        if plot_start <= plot_end:
            annotation = pd.DataFrame(
                [
                    {
                        "plot_start": pd.Timestamp(plot_start),
                        "plot_end": pd.Timestamp(plot_end),
                        "lower": consolidation_interval.lower,
                        "upper": consolidation_interval.upper,
                    }
                ]
            )
            shade = (
                alt.Chart(annotation)
                .properties(
                    mark=alt.MarkDef(
                        type="rect",
                        color="#38bdf8" if dark_mode else "#3b82f6",
                        opacity=0.1,
                    )
                )
                .encode(
                    x=alt.X("plot_start:T", axis=alt.Axis(title=None, labels=False, ticks=False)),
                    x2=alt.X2("plot_end:T"),
                    y=alt.Y("lower:Q", scale=alt.Scale(zero=False)),
                    y2=alt.Y2("upper:Q"),
                    tooltip=[
                        alt.Tooltip("lower:Q", title="Observed corridor low", format=",.2f"),
                        alt.Tooltip("upper:Q", title="Observed corridor high", format=",.2f"),
                    ],
                )
            )
            bounds = pd.DataFrame(
                [
                    {
                        "plot_start": pd.Timestamp(plot_start),
                        "plot_end": pd.Timestamp(plot_end),
                        "bound": bound,
                        "boundary": boundary,
                    }
                    for boundary, bound in (
                        ("Lower corridor", consolidation_interval.lower),
                        ("Upper corridor", consolidation_interval.upper),
                    )
                ]
            )
            corridor = (
                alt.Chart(bounds)
                .properties(
                    mark=alt.MarkDef(
                        type="rule",
                        color="#38bdf8" if dark_mode else "#2563eb",
                        strokeDash=[4, 3],
                        strokeWidth=1.5,
                    )
                )
                .encode(
                    x=alt.X("plot_start:T"),
                    x2=alt.X2("plot_end:T"),
                    y=alt.Y("bound:Q", scale=alt.Scale(zero=False)),
                    tooltip=[
                        alt.Tooltip("boundary:N", title="Boundary"),
                        alt.Tooltip("bound:Q", title="Observed price", format=",.2f"),
                    ],
                )
            )
            price = alt.layer(shade, corridor, price)
    volume = (
        alt.Chart(chart_data)
        .properties(mark=alt.MarkDef(type="bar", opacity=0.75))
        .encode(
            x=alt.X("date:T", title=None),
            y=alt.Y("volume:Q", title="Volume", axis=alt.Axis(format="~s", tickCount=3)),
            color=alt.Color(
                "volume_signal:N",
                title="Volume signal",
                scale=alt.Scale(
                    domain=["Buy", "Sell", "Neutral"],
                    range=(
                        ["#22c55e", "#ef4444", "#8fb39b"]
                        if dark_mode
                        else ["#16a34a", "#dc2626", "#6f8f7b"]
                    ),
                ),
                legend=alt.Legend(orient="top", direction="horizontal"),
            ),
            tooltip=[
                alt.Tooltip("date:T", title="Session"),
                alt.Tooltip("volume:Q", title="Volume", format=","),
                alt.Tooltip("volume_signal:N", title="Volume signal"),
            ],
        )
        .properties(height=70)
    )
    return alt.vconcat(price, volume, spacing=4).properties(
        background=background,
        resolve=alt.Resolve(scale=alt.ScaleResolveMap(x="shared")),
        config=alt.Config(
            axis=alt.AxisConfig(
                domainColor=grid,
                gridColor=grid,
                labelColor=foreground,
                tickColor=grid,
                titleColor=foreground,
            ),
            legend=alt.LegendConfig(labelColor=foreground),
            view=alt.ViewConfig(stroke=None),
        ),
    )


def _window_layers(
    chart_data: pd.DataFrame,
    windows: tuple[ConsolidationWindow, ...] | None,
    *,
    shade_color: str,
    corridor_color: str,
) -> list[alt.Chart]:
    if not windows or chart_data.empty:
        return []
    visible_start = pd.Timestamp(chart_data["date"].min()).date()
    visible_end = pd.Timestamp(chart_data["date"].max()).date()
    rows: list[dict[str, object]] = []
    for window in windows:
        if window.state != "qualifies" or window.lower is None or window.upper is None:
            continue
        plot_start = max(window.start_session, visible_start)
        plot_end = min(window.end_session, visible_end)
        if plot_start > plot_end:
            continue
        midpoint = plot_start + (plot_end - plot_start) / 2
        rows.append(
            {
                "plot_start": pd.Timestamp(plot_start),
                "plot_end": pd.Timestamp(plot_end),
                "label_at": pd.Timestamp(midpoint),
                "lower": window.lower,
                "upper": window.upper,
                "length": window.length,
            }
        )
    if not rows:
        return []
    annotation = pd.DataFrame(rows)
    shade = (
        alt.Chart(annotation)
        .properties(mark=alt.MarkDef(type="rect", color=shade_color, opacity=0.08))
        .encode(
            x=alt.X("plot_start:T", axis=alt.Axis(title=None, labels=False, ticks=False)),
            x2=alt.X2("plot_end:T"),
            y=alt.Y("lower:Q", scale=alt.Scale(zero=False)),
            y2=alt.Y2("upper:Q"),
            tooltip=[
                alt.Tooltip("length:N", title="Window"),
                alt.Tooltip("lower:Q", title="Observed low", format=",.2f"),
                alt.Tooltip("upper:Q", title="Observed high", format=",.2f"),
            ],
        )
    )
    corridor = (
        alt.Chart(annotation)
        .properties(mark=alt.MarkDef(type="rule", color=corridor_color, opacity=0.35))
        .encode(
            x=alt.X("plot_start:T", axis=alt.Axis(title=None, labels=False, ticks=False)),
            x2=alt.X2("plot_end:T"),
            y=alt.Y("lower:Q"),
        )
    )
    labels = (
        alt.Chart(annotation)
        .properties(mark=alt.MarkDef(type="text", color=corridor_color, fontSize=10))
        .encode(
            x=alt.X("label_at:T", axis=alt.Axis(title=None, labels=False, ticks=False)),
            y=alt.Y("upper:Q"),
            text=alt.Text("length:N"),
        )
    )
    return [shade, corridor, labels]


def build_stock_price_chart(
    frame: pd.DataFrame,
    *,
    dark_mode: bool = False,
    max_rows: int | None = None,
    consolidation_interval: ConsolidationInterval | None = None,
    consolidation_windows: tuple[ConsolidationWindow, ...] | None = None,
) -> alt.VConcatChart:
    theme = _chart_theme(dark_mode)
    chart_data = frame.tail(max_rows) if max_rows is not None else frame
    chart_data = chart_data.reset_index(names="date").sort_values("date").copy()
    date_domain = [chart_data["date"].min(), chart_data["date"].max()]
    if "volume" not in chart_data.columns:
        chart_data["volume"] = float("nan")
    chart_data["direction"] = _session_direction(chart_data)
    required = ("open", "high", "low", "close")
    candles = (
        chart_data.dropna(subset=list(required))
        if set(required).issubset(chart_data.columns)
        else chart_data.iloc[0:0]
    )
    body_size = max(2, min(9, round(360 / max(len(chart_data), 1))))
    date_scale = alt.Scale(domain=date_domain, padding=body_size / 2 + 1)
    hidden_date = alt.X(
        "date:T",
        axis=alt.Axis(title=None, labels=False, ticks=False),
        scale=date_scale,
    )
    price_scale = alt.Scale(zero=False)
    candle_color = alt.condition(
        alt.datum.direction == "Up",
        alt.value(theme["up"]),
        alt.value(theme["down"]),
    )
    layers = _window_layers(
        chart_data,
        consolidation_windows,
        shade_color=theme["shade"],
        corridor_color=theme["corridor"],
    )
    if not layers:
        layers = _consolidation_layers(
            chart_data,
            consolidation_interval,
            shade_color=theme["shade"],
            corridor_color=theme["corridor"],
        )
    if not candles.empty:
        layers.extend(
            [
                alt.Chart(candles)
                .properties(mark=alt.MarkDef(type="rule"))
                .encode(
                    x=hidden_date,
                    y=alt.Y("low:Q", title="Price", scale=price_scale),
                    y2="high:Q",
                    color=candle_color,
                    tooltip=[
                        alt.Tooltip("date:T", title="Session"),
                        alt.Tooltip("open:Q", title="Open", format=",.2f"),
                        alt.Tooltip("high:Q", title="High", format=",.2f"),
                        alt.Tooltip("low:Q", title="Low", format=",.2f"),
                        alt.Tooltip("close:Q", title="Close", format=",.2f"),
                    ],
                ),
                alt.Chart(candles)
                .properties(mark=alt.MarkDef(type="bar", size=body_size))
                .encode(
                    x=hidden_date,
                    y=alt.Y("open:Q", title="Price", scale=price_scale),
                    y2="close:Q",
                    color=candle_color,
                ),
            ]
        )
        doji = candles.loc[candles["open"] == candles["close"]]
        if not doji.empty:
            layers.append(
                alt.Chart(doji)
                .properties(
                    mark=alt.MarkDef(
                        type="tick",
                        orient="horizontal",
                        size=body_size,
                        thickness=2,
                    )
                )
                .encode(x=hidden_date, y=alt.Y("close:Q", scale=price_scale), color=candle_color)
            )
    else:
        close_line = chart_data.loc[:, ["date", "close"]].rename(columns={"close": "Close"})
        layers.append(
            alt.Chart(close_line)
            .properties(mark=alt.MarkDef(type="line", strokeWidth=2, color=theme["close"]))
            .encode(
                x=hidden_date,
                y=alt.Y("Close:Q", title="Price", scale=price_scale),
                tooltip=[
                    alt.Tooltip("date:T", title="Session"),
                    alt.Tooltip("Close:Q", title="Close", format=",.2f"),
                ],
            )
        )
    averages = [column for column in ("sma50", "sma150") if column in chart_data.columns]
    if averages:
        average_data = chart_data.melt(
            id_vars="date",
            value_vars=averages,
            var_name="series",
            value_name="value",
        )
        average_data["series"] = average_data["series"].map(
            {"sma50": "50 MA", "sma150": "150 MA"}
        )
        layers.append(
            alt.Chart(average_data)
            .properties(mark=alt.MarkDef(type="line", strokeWidth=2))
            .encode(
                x=hidden_date,
                y=alt.Y("value:Q", title="Price", scale=price_scale),
                color=alt.Color(
                    "series:N",
                    title=None,
                    scale=alt.Scale(
                        domain=["50 MA", "150 MA"],
                        range=[theme["sma50"], theme["sma150"]],
                    ),
                    legend=alt.Legend(orient="bottom", direction="horizontal"),
                ),
                tooltip=[
                    alt.Tooltip("date:T", title="Session"),
                    alt.Tooltip("series:N", title="Series"),
                    alt.Tooltip("value:Q", title="Value", format=",.2f"),
                ],
            )
        )
    price = (
        alt.layer(*layers).properties(width="container", height=190)
        if layers
        else alt.Chart(chart_data).properties(width="container")
    )
    volume = (
        alt.Chart(chart_data)
        .properties(mark=alt.MarkDef(type="bar", size=body_size, opacity=0.85))
        .encode(
            x=alt.X("date:T", title=None, scale=date_scale),
            y=alt.Y("volume:Q", title="Volume", axis=alt.Axis(format="~s", tickCount=3)),
            color=alt.Color(
                "direction:N",
                title=None,
                scale=alt.Scale(domain=["Up", "Down"], range=[theme["up"], theme["down"]]),
                legend=alt.Legend(orient="bottom", direction="horizontal"),
            ),
            tooltip=[
                alt.Tooltip("date:T", title="Session"),
                alt.Tooltip("volume:Q", title="Volume", format=","),
                alt.Tooltip("direction:N", title="Session"),
            ],
        )
        .properties(width="container", height=70)
    )
    return alt.vconcat(price, volume, spacing=4).properties(
        autosize=alt.AutoSizeParams(type="fit-x", contains="padding"),
        background=theme["background"],
        resolve=alt.Resolve(scale=alt.ScaleResolveMap(x="shared")),
        config=alt.Config(
            axis=alt.AxisConfig(
                domainColor=theme["grid"],
                gridColor=theme["grid"],
                labelColor=theme["foreground"],
                tickColor=theme["grid"],
                titleColor=theme["foreground"],
            ),
            legend=alt.LegendConfig(labelColor=theme["foreground"]),
            view=alt.ViewConfig(stroke=None),
        ),
    )
