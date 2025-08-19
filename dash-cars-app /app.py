import dash_bootstrap_components as dbc
from dash import Dash, dcc, html
from data_loader import load_data
from dash import no_update
from dash import Input, Output, State, callback, ctx
import plotly.express as px

# load dataframe 
df = load_data()

# init Dash with a Bootstrap theme
app = Dash(__name__, external_stylesheets=[dbc.themes.LUX], suppress_callback_exceptions=True)
server = app.server  # for deployment 

# Build options and slider ranges from data 
company_options = [{"label": c, "value": c} for c in sorted(df["company"].dropna().unique())]

fuel_options = [{"label": "All", "value": "All"}]
if "fuel_type" in df.columns:
    fuel_options += [{"label": f, "value": f} for f in sorted(df["fuel_type"].dropna().unique())]

price_min = int(df["price_usd"].dropna().min()) if "price_usd" in df.columns else 0
price_max = int(df["price_usd"].dropna().max()) if "price_usd" in df.columns else 100000
hp_min    = int(df["horsepower"].dropna().min()) if "horsepower" in df.columns else 50
hp_max    = int(df["horsepower"].dropna().max()) if "horsepower" in df.columns else 1000
seat_min  = int(df["seats"].dropna().min()) if "seats" in df.columns else 2
seat_max  = int(df["seats"].dropna().max()) if "seats" in df.columns else 7

# ===== Intro card =====
intro = dbc.Card(
    dbc.CardBody([
        html.H3("Car Explorer & Buyer’s Helper", className="mb-2"),
        dcc.Markdown("""
Welcome to your **Interactive Car Explorer**—a fast way to narrow thousands of cars down to a shortlist that actually fits your life and budget.

**What you can do**
- Compare across **brands, models, fuel types, power, price**, and **seats**.
- See instant **KPIs** (count, median price, acceleration, best value).
- Explore with **interactive charts**: hover for details, zoom, and pan.

**How to use**
- Pick one or more **Brand(s)** → the **Model** list updates automatically.
- Choose a **Fuel Type** (or keep **All**).
- Slide **Price** and **Horsepower** to your range.
- Set **Minimum Seats** to match your needs.
- Add a **Max Budget** (optional), then hit **Apply**.
- Use **Reset** anytime to start fresh, or **Download CSV** for your filtered list.

**Reading the charts**
- **HP vs Price**: Each dot is a model; the trendline shows the overall trade-off.
- **Top Speed (Top 15)**: Sorted fastest to slowest; legend groups by brand.
- **0–100 km/h by Fuel**: Lower medians = quicker; boxes show spread/outliers.
- **Price Distribution**: Spot clusters and outliers in your filtered set.

**Tips**
- You can **multi-select** brands and models.
- If you see **no results**, widen your sliders or clear the Model filter.
- Double-click a chart to **reset zoom**.
""")

    ]),
    className="shadow-sm"
)

# ===== Top Navbar =====
navbar = dbc.Navbar(
    dbc.Container([
        # Left: brand (logo + title)
        dbc.NavbarBrand(
            html.Span([
                html.Img(src="/assets/logo.png", className="navbar-logo", alt="Car Explorer logo"),
                html.Span("Car Explorer", className="ms-2 fw-bold")
            ]),
            href="#"
        ),

        # Right: collapsible action buttons
        dbc.NavbarToggler(id="navbar-toggler", n_clicks=0),
        dbc.Collapse(
            dbc.Nav([
                dbc.Button("Download CSV", id="download-btn", color="success", className="me-2"),
            ], className="ms-auto", navbar=True),
            id="navbar-collapse",
            is_open=True  # open by default on desktop
        ),
    ], fluid=True),
    color="white",
    dark=False,
    className="shadow-sm"
)

# ===== Filters =====
filters_row = dbc.Card(
    dbc.CardBody([
        html.H4("Filters", className="mb-3"),

        # Row 1 — Brand | Model
        dbc.Row([
            dbc.Col([
                html.Label("Brand", id="lbl-brand", className="filter-label"),
                dcc.Dropdown(
                    options=company_options,
                    id="company-dd",
                    multi=True,
                    placeholder="Select brand(s)"
                )
            ], xs=12, md=6),

            dbc.Col([
                html.Label("Model", id="lbl-model", className="filter-label"),
                dcc.Dropdown(
                    options=[],  # populated by callback
                    id="model-dd",
                    multi=True,
                    placeholder="Select brand(s) first"
                ),
                dbc.Tooltip(
                    "Pick brand(s) first; this list updates automatically.",
                    target="lbl-model", placement="right"
                )
            ], xs=12, md=6),
        ], className="mb-3 g-2"),

        # Row 2 — Fuel Type
        dbc.Row([
            dbc.Col([
                html.Label("Fuel Type", className="filter-label"),
                dcc.RadioItems(
                    options=fuel_options,
                    value="All",
                    id="fuel-radio",
                    labelStyle={"display": "inline-block"},
                    inputStyle={"marginRight": "0px"}
                )
            ], width=12),
        ], className="mb-3"),

        # Row 3 — Price | Horsepower
        dbc.Row([
            dbc.Col([
                html.Label("Price (USD)", className="filter-label"),
                dcc.RangeSlider(
                    price_min, price_max,
                    value=[price_min, price_max],
                    id="price-slider",
                    tooltip={"placement": "bottom"}
                )
            ], xs=12, md=6),

            dbc.Col([
                html.Label("Horsepower", className="filter-label"),
                dcc.RangeSlider(
                    hp_min, hp_max,
                    value=[hp_min, hp_max],
                    id="hp-slider",
                    tooltip={"placement": "bottom"}
                )
            ], xs=12, md=6),
        ], className="mb-3 g-2"),

        # Row 4 — Minimum Seats 
    dbc.Row([
        dbc.Col([
            html.Label("Minimum Seats", className="filter-label"),
            dcc.Slider(min=seat_min, max=seat_max, step=1, value=seat_min, id="seats-slider")
        ], xs=12)   # full-width, no offset -> left aligned
    ], className="mb-3"),


        # Row 5 — Max Budget | Apply | Reset
        dbc.Row([
            dbc.Col([
                html.Label("Max Budget ($)", className="filter-label"),
                dcc.Input(type="number", placeholder="e.g., 45000", id="budget-input", className="w-100")
            ], xs=12, md=6),
            dbc.Col([
                dbc.Button("Apply", id="apply-btn", color="primary", className="w-100")
            ], xs=6, md=3),
            dbc.Col([
                dbc.Button("Reset", id="reset-btn", color="secondary", outline=True, className="w-100")
            ], xs=6, md=3),
        ], className="mb-0 g-2"),
    ]),
    className="shadow-sm"
)

# ===== KPI Row =====
kpi_row = dbc.Row(
    [
        dbc.Col(dbc.Card(dbc.CardBody([
            html.Div([html.Span(className="icon"), html.Span("Cars Shown", className="text-muted")]),
            html.H3(id="kpi-count", className="mb-0"),
        ]), className="kpi neutral")),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.Div([html.Span(className="icon"), html.Span("Median Price", className="text-muted")]),
            html.H3(id="kpi-median", className="mb-0"),
        ]), className="kpi good")),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.Div([html.Span(className="icon"), html.Span("Median 0–100 (s)", className="text-muted")]),
            html.H3(id="kpi-accel", className="mb-0"),
        ]), className="kpi fast")),

        dbc.Col(dbc.Card(dbc.CardBody([
            html.Div([html.Span(className="icon"), html.Span("Best Value (HP per $k)", className="text-muted")]),
            html.H3(id="kpi-value", className="mb-0"),
        ]), className="kpi value")),
    ],
    className="row-cols-2 row-cols-md-4 g-3"
)

# ===== Charts Row 1 =====
charts_row_1 = dbc.Row([
    dbc.Col(dcc.Graph(id="scatter-hp-price", config={"displayModeBar": False}), md=6),
    dbc.Col(dcc.Graph(id="bar-top-speed",   config={"displayModeBar": False}), md=6),
], className="gy-3")

# ===== Charts Row 2 =====
charts_row_2 = dbc.Row([
    dbc.Col(dcc.Graph(id="violin-accel-fuel", config={"displayModeBar": False}), md=6),
    dbc.Col(dcc.Graph(id="hist-price",        config={"displayModeBar": False}), md=6),
], className="gy-3")

# ===== Page layout =====
app.layout = dbc.Container([
    navbar,
    html.Div(className="py-3"),
    dcc.Download(id="download-data"),

    intro,
    html.Div(className="py-2"),

    dbc.Row([dbc.Col(filters_row, width=12)], className="gy-3"),
    html.Div(className="py-1"),

    kpi_row,
    html.Div(className="py-1"),

    charts_row_1,
    charts_row_2,
], fluid=True)


# call back: Brand → Model
@callback(
    Output("model-dd", "options"),
    Output("model-dd", "value"),
    Input("company-dd", "value")
)
def update_models(selected_companies):
    if not selected_companies:
        return [], None
    subset = df[df["company"].isin(selected_companies)]
    models = sorted(subset["model"].dropna().unique().tolist())
    options = [{"label": m, "value": m} for m in models]
    return options, None

@callback(
    # KPI outputs
    Output("kpi-count", "children"),
    Output("kpi-median", "children"),
    Output("kpi-accel", "children"),
    Output("kpi-value", "children"),

    # Figure outputs
    Output("scatter-hp-price", "figure"),
    Output("bar-top-speed", "figure"),
    Output("violin-accel-fuel", "figure"),
    Output("hist-price", "figure"),

    # Triggers
    Input("apply-btn", "n_clicks"),
    Input("reset-btn", "n_clicks"),

    # States 
    State("company-dd", "value"),
    State("model-dd", "value"),
    State("fuel-radio", "value"),
    State("price-slider", "value"),
    State("hp-slider", "value"),
    State("seats-slider", "value"),
    State("budget-input", "value"),
)
def update_all(apply_clicks, reset_clicks, brands, models, fuel, price_range, hp_range, min_seats, budget):
    # If the reset button triggered this callback, ignore current States and use defaults
    trigger = ctx.triggered_id
    if trigger == "reset-btn":
        brands = None
        models = None
        fuel = "All"
        price_range = [price_min, price_max]
        hp_range = [hp_min, hp_max]
        min_seats = seat_min
        budget = None

    
    dff = df.copy()

    if brands:
        dff = dff[dff["company"].isin(brands)]
    if models:
        dff = dff[dff["model"].isin(models)]
    if fuel and fuel != "All" and "fuel_type" in dff.columns:
        dff = dff[dff["fuel_type"] == fuel]
    if price_range and "price_usd" in dff.columns:
        lo, hi = price_range
        dff = dff[(dff["price_usd"] >= lo) & (dff["price_usd"] <= hi)]
    if hp_range and "horsepower" in dff.columns:
        lo, hi = hp_range
        dff = dff[(dff["horsepower"] >= lo) & (dff["horsepower"] <= hi)]
    if (min_seats is not None) and ("seats" in dff.columns):
        dff = dff[dff["seats"] >= min_seats]
    if (budget is not None) and ("price_usd" in dff.columns):
        dff = dff[dff["price_usd"] <= budget]

    if len(dff) == 0:
        empty = px.scatter(title="No data for current filters")
        return "0", "—", "—", "—", empty, empty, empty, empty

    # KPIs
    kpi_count = f"{len(dff):,}"
    kpi_median = "${:,.0f}".format(dff["price_usd"].median()) if "price_usd" in dff.columns and dff["price_usd"].notna().any() else "—"
    kpi_accel = "{:.2f}s".format(dff["zero_to_100_kmh_s"].median()) if "zero_to_100_kmh_s" in dff.columns and dff["zero_to_100_kmh_s"].notna().any() else "—"
    if "hp_per_$k" in dff.columns and dff["hp_per_$k"].notna().any():
        idx = dff["hp_per_$k"].idxmax()
        row = dff.loc[idx]
        kpi_value = f"{row.get('company','?')} {row.get('model','?')} ({row['hp_per_$k']:.2f})"
    else:
        kpi_value = "—"

    # Charts
    scat_data = dff.dropna(subset=["price_usd", "horsepower"])
    trend = "ols" if len(scat_data) >= 3 else None
    fig1 = px.scatter(
        scat_data, x="price_usd", y="horsepower",
        color="fuel_type" if "fuel_type" in dff.columns else None,
        hover_data=[c for c in ["company", "model"] if c in dff.columns],
        trendline=trend, title="Horsepower vs Price"
    )
    fig1.update_layout(xaxis_title="Price (USD)", yaxis_title="Horsepower (HP)")

    if "top_speed_kmh" in dff.columns:
        speed_data = dff.dropna(subset=["top_speed_kmh"]).sort_values("top_speed_kmh", ascending=False).head(15)
        if len(speed_data) > 0:
            fig2 = px.bar(
                speed_data, x="model", y="top_speed_kmh",
                color="company" if "company" in dff.columns else None,
                hover_data=["speed_mph"] if "speed_mph" in dff.columns else None,
                title="Top 15 Models by Top Speed (km/h)"
            )
            fig2.update_layout(xaxis_title="Model", yaxis_title="Top Speed (km/h)")
        else:
            fig2 = px.bar(title="Top 15 Models by Top Speed (km/h) — no data")
    else:
        fig2 = px.bar(title="Top 15 Models by Top Speed (km/h)")

    if ("zero_to_100_kmh_s" in dff.columns) and ("fuel_type" in dff.columns):
        accel_data = dff.dropna(subset=["zero_to_100_kmh_s", "fuel_type"])
        if len(accel_data) > 0:
            fig3 = px.violin(
                accel_data, x="fuel_type", y="zero_to_100_kmh_s",
                box=True, points="suspectedoutliers",
                title="0–100 km/h Acceleration by Fuel Type"
            )
            fig3.update_layout(xaxis_title="Fuel Type", yaxis_title="0–100 km/h (seconds)")
        else:
            fig3 = px.violin(title="0–100 km/h by Fuel Type — no data")
    else:
        fig3 = px.violin(title="0–100 km/h by Fuel Type")

    if "price_usd" in dff.columns:
        price_data = dff.dropna(subset=["price_usd"])
        if len(price_data) > 0:
            fig4 = px.histogram(price_data, x="price_usd", nbins=30, title="Price Distribution")
            fig4.update_layout(xaxis_title="Price (USD)", yaxis_title="Count")
        else:
            fig4 = px.histogram(title="Price Distribution — no data")
    else:
        fig4 = px.histogram(title="Price Distribution")

    return kpi_count, kpi_median, kpi_accel, kpi_value, fig1, fig2, fig3, fig4

# Reset filters 
@callback(
    Output("company-dd", "value"),
    Output("fuel-radio", "value"),
    Output("price-slider", "value"),
    Output("hp-slider", "value"),
    Output("seats-slider", "value"),
    Output("budget-input", "value"),
    Input("reset-btn", "n_clicks"),
    prevent_initial_call=True
)
def reset_filters(n_clicks):
    return (
        None,                      # company-dd
        "All",                     # fuel-radio
        [price_min, price_max],    # price-slider
        [hp_min, hp_max],          # hp-slider
        seat_min,                  # seats-slider
        None                       # budget-input
    )

# ===== Navbar toggler =====
@callback(
    Output("navbar-collapse", "is_open"),
    Input("navbar-toggler", "n_clicks"),
    State("navbar-collapse", "is_open"),
    prevent_initial_call=True
)
def toggle_navbar(n_clicks, is_open):
    return not is_open

# ===== Download filtered CSV =====
@callback(
    Output("download-data", "data"),
    Input("download-btn", "n_clicks"),
    State("company-dd", "value"),
    State("model-dd", "value"),
    State("fuel-radio", "value"),
    State("price-slider", "value"),
    State("hp-slider", "value"),
    State("seats-slider", "value"),
    State("budget-input", "value"),
    prevent_initial_call=True
)

def download_filtered(n_clicks, brands, models, fuel, price_range, hp_range, min_seats, budget):
    dff = df.copy()
    if brands:
        dff = dff[dff["company"].isin(brands)]
    if models:
        dff = dff[dff["model"].isin(models)]
    if fuel and fuel != "All" and "fuel_type" in dff.columns:
        dff = dff[dff["fuel_type"] == fuel]
    if price_range and "price_usd" in dff.columns:
        lo, hi = price_range
        dff = dff[(dff["price_usd"] >= lo) & (dff["price_usd"] <= hi)]
    if hp_range and "horsepower" in dff.columns:
        lo, hi = hp_range
        dff = dff[(dff["horsepower"] >= lo) & (dff["horsepower"] <= hi)]
    if (min_seats is not None) and ("seats" in dff.columns):
        dff = dff[dff["seats"] >= min_seats]
    if (budget is not None) and ("price_usd" in dff.columns):
        dff = dff[dff["price_usd"] <= budget]
    if len(dff) == 0:
        return no_update
    return dcc.send_data_frame(dff.to_csv, "filtered_cars.csv", index=False)

# run the dev server
if __name__ == "__main__":
    app.run_server(debug=True, port=8050)
