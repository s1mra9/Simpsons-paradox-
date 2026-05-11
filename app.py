import dash
from dash import dash_table, dcc, html, Input, Output, State
import pandas as pd
import plotly.express as px
import io
import base64

# Initialize Dash app
app = dash.Dash(__name__)

# Layout of the web app
app.layout = html.Div([
    html.H1("Simpson's Paradox Detection & Visualization", style={'textAlign': 'center'}),
    
    # Upload dataset
    dcc.Upload(
        id='upload-data',
        children=html.Button('Upload CSV File'),
        multiple=False,
        style={'margin': '10px'}
    ),
    
    html.Hr(),
    
    # Show uploaded dataset
    html.Div(id='output-datatable'),
    
    html.Hr(),
    
    # Dropdowns for selecting columns dynamically
    html.Label("Select Category Column:"),
    dcc.Dropdown(id='category-column-dropdown', placeholder="Select Category Column"),
    
    html.Label("Select Subgroup Column(s) (Multiple Allowed):"),
    dcc.Dropdown(id='subgroup-column-dropdown', multi=True, placeholder="Select Subgroup Column(s)"),
    
    html.Label("Select Numerical Column:"),
    dcc.Dropdown(id='value-column-dropdown', placeholder="Select Numerical Column"),
    
    html.Button('Generate Graphs', id='generate-button', n_clicks=0, style={'margin': '10px'}),
    
    html.Hr(),
    
    # Display Pre-resolution Graph
    dcc.Graph(id='pre-resolution-graph'),
    
    # Display Post-resolution Graph
    dcc.Graph(id='post-resolution-graph')
])


# Function to reshape data if multiple subgroup columns exist
def reshape_if_needed(data, category_column, subgroup_columns, value_column):
    if len(subgroup_columns) > 1:
        reshaped_data = data.melt(
            id_vars=[category_column], 
            value_vars=subgroup_columns,
            var_name="Subgroup", 
            value_name=value_column
        )
        
        return reshaped_data.dropna(subset=[value_column])
    else:
        return data


# Callback for updating column selection dropdowns after file upload
@app.callback(
    [Output('category-column-dropdown', 'options'),
     Output('subgroup-column-dropdown', 'options'),
     Output('value-column-dropdown', 'options'),
     Output('output-datatable', 'children')],
    Input('upload-data', 'contents'),
    State('upload-data', 'filename')
)
def update_dropdowns(contents, filename):
    if contents is None:
        return [], [], [], html.Div("Upload a dataset to get started.")
    
    content_type, content_string = contents.split(',')
    decoded = io.StringIO(io.BytesIO(base64.b64decode(content_string)).read().decode('utf-8'))
    
    df = pd.read_csv(decoded)
    
    options = [{'label': col, 'value': col} for col in df.columns]
    
    return options, options, options, dash_table.DataTable(
        columns=[{"name": i, "id": i} for i in df.columns],
        data=df.head().to_dict('records'),
        page_size=5
    )


# Callback for generating visualizations
@app.callback(
    [Output('pre-resolution-graph', 'figure'),
     Output('post-resolution-graph', 'figure')],
    Input('generate-button', 'n_clicks'),
    State('category-column-dropdown', 'value'),
    State('subgroup-column-dropdown', 'value'),
    State('value-column-dropdown', 'value'),
    State('upload-data', 'contents')
)
def generate_visualizations(n_clicks, category_column, subgroup_columns, value_column, contents):
    if n_clicks == 0 or contents is None or not category_column or not subgroup_columns or not value_column:
        return dash.no_update, dash.no_update
    
    content_type, content_string = contents.split(',')
    decoded = io.StringIO(io.BytesIO(base64.b64decode(content_string)).read().decode('utf-8'))
    
    df = pd.read_csv(decoded)
    df = reshape_if_needed(df, category_column, subgroup_columns, value_column)

    # Pre-resolution Graph
    pre_res_fig = px.bar(df.groupby('Subgroup')[value_column].mean().reset_index(),
                         x="Subgroup", y=value_column, 
                         title=f"Pre-resolution: {value_column} by {subgroup_columns}",
                         color="Subgroup")

    # Post-resolution Graph
    post_res_fig = px.bar(df, x=category_column, y=value_column, color="Subgroup",
                          title=f"Post-resolution: {value_column} by {category_column} & Subgroup",
                          barmode="group")
    
    return pre_res_fig, post_res_fig


# Run the app
if __name__ == '__main__':
   app.run_server(debug=True)
